import csv
import io
from collections import defaultdict
from decimal import Decimal
from statistics import median

from sqlalchemy import select

from app.catalogue.models import PriceObservation
from app.catalogue.normalize import CATEGORY_DETAILS, as_utc, key

from .contracts import AffordabilityGap, ComparablePrices, ObservedPrice, RetailerAssortment


def budget_medians(budgets):
    by_currency = defaultdict(list)
    bands = ("free", "low", "medium", "high")
    for row in budgets:
        by_currency[row.currency].append(row)
    result = []
    for rows in by_currency.values():
        middle = (sum(row.requests for row in rows) + 1) // 2
        for row in sorted(rows, key=lambda item: bands.index(item.band)):
            middle -= row.requests
            if middle <= 0:
                result.append(row)
                break
    return result


def retailer_assortment(supply):
    groups = defaultdict(list)
    for row in supply:
        if row.kind == "listing" and row.retailer:
            groups[row.retailer].append(row)
    return sorted((RetailerAssortment(
        retailer=name, listings=len(rows),
        products=len({r.product_id for r in rows}) if all(r.product_id for r in rows) else None,
        categories=sorted({r.category for r in rows if r.category}),
    ) for name, rows in groups.items()), key=lambda item: (-item.listings, item.retailer.casefold()))


def affordability_gaps(cells, supply):
    prices = defaultdict(list)
    for row in supply:
        if (row.kind == "listing" and row.region and row.price_status == "current"
            and row.price is not None and row.currency and row.pack_quantity
            and row.category in CATEGORY_DETAILS and row.unit_kind == CATEGORY_DETAILS[row.category][1]):
            prices[(row.region.id, row.category, row.currency)].append(row.price)
    cohorts = defaultdict(list)
    for cell in cells:
        for band in cell.budgets:
            if band.band == "free" or band.maximum_exclusive is not None:
                cohorts[(cell.region.id, cell.category, band.currency, band.band)].append((cell.region, band))
    results = []
    for (region, category, currency, _), entries in cohorts.items():
        observed = prices[(region, category, currency)]
        if not observed:
            continue
        low = min(observed)
        area, band = entries[0]
        crossed = low > 0 if band.band == "free" else low >= band.maximum_exclusive
        if crossed:
            budget = band.model_copy(update={"requests": sum(item.requests for _, item in entries)})
            results.append(AffordabilityGap(region=area, category=category, budget=budget,
                                           lowest_pack_price=low, observed_offers=len(observed)))
    return sorted(results, key=lambda row: (-row.budget.requests, row.region.id, row.category,
                                            row.budget.currency, row.budget.band))


def comparable_prices(db, supply, filters, now, history_ids, sample_history=None):
    listings = {row.id: row for row in supply if row.kind == "listing" and
                all((row.product_id, row.variant_id, row.retailer, row.pack_quantity, row.unit_kind))}
    history = defaultdict(list)
    current = defaultdict(list)
    specs = {}

    def add(collection, listing, currency, amount, date):
        if not filters.start <= date.strftime("%Y-%m") <= filters.end:
            return
        group = (listing.product_id, listing.variant_id, currency, listing.pack_quantity, listing.unit_kind)
        specs.setdefault(group, listing)
        collection[group].append(ObservedPrice(listing_id=listing.id, retailer=listing.retailer,
            price=amount, unit_price=Decimal(amount) / listing.pack_quantity, date=date, source_url=listing.source_url))

    for row in listings.values():
        if row.price_status == "current" and row.observed_at and row.price is not None and row.currency:
            add(current, row, row.currency, row.price, row.observed_at)
            if sample_history and row.id in sample_history:
                for date, amount in sample_history[row.id]:
                    add(history, row, row.currency, amount, date)

    eligible_history = listings.keys() & history_ids
    if eligible_history:
        # Spend one query on the published offer set, including its corrections.
        observations = db.scalars(select(PriceObservation).where(
            PriceObservation.dataset_scope == filters.mode, PriceObservation.listing_id.in_(eligible_history),
            PriceObservation.observed_at <= now,
        )).all()
        superseded = {item.supersedes_id for item in observations if item.supersedes_id}
        for item in observations:
            amount = item.price_amount if item.price_amount is not None else item.price_crc
            if item.id not in superseded and amount is not None and item.price_type == "regular":
                add(history, listings[item.listing_id], item.currency, amount, as_utc(item.observed_at).date())

    result = []
    for group, row in specs.items():
        _, _, currency, count, unit = group
        offers = sorted(current[group], key=lambda item: (item.price, item.retailer, item.listing_id))
        prior = sorted(history[group], key=lambda item: (item.date, item.retailer, item.listing_id), reverse=True)
        middle = median(item.price for item in offers) if offers else None
        result.append(ComparablePrices(
            id=key("market-prices", *group), product=row.name, variant_label=row.variant_label,
            currency=currency, pack_quantity=count, unit_kind=unit,
            minimum=offers[0].price if offers else None, median=middle, maximum=offers[-1].price if offers else None,
            median_unit_price=middle / Decimal(count) if middle is not None else None,
            current_offers=offers, history=prior[:40],
        ))
    def order(row):
        offers = row.current_offers or row.history
        regional = bool(sample_history and offers and offers[0].listing_id in sample_history)
        return regional, -len(row.current_offers), row.product.es, row.currency, row.id

    return sorted(result, key=order)


def aggregate_csv(overview):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(("mode", "country", "from_month", "to_month", "section", "group", "metric", "value", "currency"))
    filters = overview.filters

    def emit(section, group, name, value, currency=""):
        if value is not None:
            writer.writerow((filters.mode, filters.country, filters.start, filters.end, section, group,
                             name, value, currency))

    for name, value in overview.metrics.model_dump().items():
        emit("overview", "", name, value)
    for dimension, rows in (("month", overview.trends), ("category", overview.categories),
                            ("area", overview.geography)):
        for row in rows:
            for name in ("requests", "suitable", "without_suitable"):
                emit(dimension, row.id, name, getattr(row, name))
    for outcome, count in (overview.outcomes or {}).items():
        emit("outcome", outcome, "requests", count)
    for row in overview.budgets:
        emit("budget", row.band, "requests", row.requests, row.currency)
    for row in overview.affordability_gaps:
        group = f"{row.region.id}:{row.category}:{row.budget.band}"
        emit("affordability", group, "released_budget_band_requests", row.budget.requests, row.budget.currency)
        emit("affordability", group, "lowest_observed_pack_price", row.lowest_pack_price, row.budget.currency)
    for row in overview.comparable_prices:
        for metric in ("minimum", "median", "maximum", "median_unit_price"):
            emit("price", row.id, metric, getattr(row, metric), row.currency)
    return buffer.getvalue()
