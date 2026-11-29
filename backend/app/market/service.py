from collections import Counter, defaultdict
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func, select

from app.catalogue.locations import branch_rows, osm_rows, published_community_rows
from app.catalogue.models import CommunityProgram, DistributionLocation, RetailerLocation
from app.catalogue.normalize import CATEGORY_DETAILS, as_utc, key, normalized
from app.catalogue.query import ProductQuery, catalogue_listings
from app.errors import ApiError
from app.models import CatalogRecord, DemandRelease
from app.services.demand import BUDGET_BREAKS, MINIMUM_COHORT
from app.services.discovery import DEMO_LOCALITIES, gazetteer
from app.services.plans import local_month
from app.services.search_evidence import GAP_OUTCOMES

from .contracts import (
    BudgetCount,
    GeographicCoverage,
    LiveMarketSnapshot,
    MarketMetrics,
    MarketOpportunity,
    MarketOverview,
    MarketPriceRange,
    MarketRegion,
    MetricGroup,
    PublicCohort,
    SupplyEvidence,
)
from .intelligence import affordability_gaps, budget_medians, comparable_prices, retailer_assortment
from .places import area_token, branch_position, locality, map_frame, sample_position
from .regional_demo import regional_evidence
from .research import records_for


def budget_count(currency, band, requests):
    first, second = BUDGET_BREAKS[currency]
    lower, upper = {"free": (0, None), "low": (0, first), "medium": (first, second), "high": (second, None)}[
        band
    ]
    return BudgetCount(
        currency=currency, band=band, requests=requests, minimum=lower, maximum_exclusive=upper
    )


@lru_cache(maxsize=4)
def read_live_snapshot(path: Path, _changed: int) -> LiveMarketSnapshot:
    if path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Live snapshot exceeds permitted size")
    return LiveMarketSnapshot.model_validate_json(path.read_bytes())


def live_evidence(path: Path | None) -> LiveMarketSnapshot:
    if path is None:
        return LiveMarketSnapshot()
    try:
        return read_live_snapshot(path, path.stat().st_mtime_ns)
    except (OSError, ValueError):
        raise ApiError("unavailable", 503) from None


def demo_cohorts(db, regions):
    rows = {}
    for record in db.scalars(select(CatalogRecord).where(CatalogRecord.kind == "market_baseline")):
        cell = PublicCohort.model_validate(record.data)
        rows[(cell.country, cell.region.id, cell.category, cell.period)] = cell
    for release in db.scalars(select(DemandRelease)):
        for group in release.groups:
            if group["requests"] < MINIMUM_COHORT:
                continue
            region = group["region_id"]
            cell = PublicCohort(
                country=group.get("country", "CR"),
                region=MarketRegion(id=region, name=group.get("region_label") or regions.get(region, region)),
                category=group["category"],
                period=release.period,
                requests=group["requests"],
                outcomes=group.get("outcomes"),
                budgets=[budget_count(**item) for item in group.get("budgets", [])],
                basis="sealed_demo",
            )
            rows[(cell.country, region, cell.category, cell.period)] = cell
    return list(rows.values())


def demo_supply(db, regions, now, stale_days):
    evidence, locations = [], {}
    for row in catalogue_listings(db, now, stale_days):
        location_id = (key("demo-market-branch", row.region_id, row.retailer_name or "", row.store_reference)
                       if row.store_reference and row.region_id and row.access_type == "retail" else None)
        position = sample_position("CR", row.region_id, location_id) if location_id else {}
        verified = (
            row.access_type == "retail"
            and row.store_reference
            and row.availability_observed_at
            and row.stock_observation_status == "current"
            and row.availability in {"in_stock", "out_of_stock"}
        )
        item = SupplyEvidence(
            id=row.id,
            product_id=row.canonical_product_id or row.product_id,
            variant_id=row.canonical_variant_id or row.variant_id,
            variant_label=row.variant_label,
            name=row.name,
            country="CR",
            region=MarketRegion(id=row.region_id, name=regions[row.region_id])
            if row.region_id in regions
            else None,
            category=row.category,
            kind="community" if row.access_type != "retail" else "listing",
            retailer=row.retailer_name,
            retailer_location_id=location_id,
            site_reference=row.store_reference,
            scope="branch" if row.store_reference else "area" if row.region_id else "unknown",
            price=row.price_crc,
            currency="CRC" if row.price_crc is not None else None,
            unit="pack",
            pack_quantity=row.pack_quantity,
            unit_kind=row.unit_kind,
            access=row.access_type,
            price_status=row.price_status,
            stock="confirmed"
            if verified
            else "outdated"
            if row.stock_observation_status == "stale"
            else "unknown",
            availability=row.availability if verified else None,
            stock_units=row.stock_units if verified else None,
            observed_at=row.price_observed_at.date() if row.price_observed_at else None,
            stock_observed_at=row.availability_observed_at.date() if row.availability_observed_at else None,
            source=row.source_label or row.source,
            source_url=row.source_url,
            is_sample=True,
            **position,
        )
        evidence.append(item)
        if row.store_reference and row.retailer_name and row.access_type == "retail":
            locations.setdefault(
                (row.store_reference, row.retailer_name, row.region_id),
                SupplyEvidence(
                    id="location-" + row.id,
                    name={"en": row.retailer_name, "es": row.retailer_name},
                    country="CR",
                    region=item.region,
                    kind="retailer",
                    retailer=row.retailer_name,
                    retailer_location_id=location_id,
                    site_reference=row.store_reference,
                    scope="branch",
                    observed_at=item.observed_at,
                    source=item.source,
                    source_url=item.source_url,
                    is_sample=True,
                    **position,
                ),
            )
    return [*evidence, *locations.values()]


def market_region(country, locality_id, locality_name=None, division=None):
    place = gazetteer()[country].get(locality_id)
    if place:
        return MarketRegion(id=place.id, name=place.name, administrative_area_1=division or place.division)
    if locality_name and division:
        id_ = key("locality", country, normalized(division), normalized(locality_name))
        return MarketRegion(id=id_, name=locality_name, administrative_area_1=division)
    return None


def live_supply(db, country, now, stale_days):
    evidence = []
    for row in catalogue_listings(db, now, stale_days, ProductQuery(country=country), scope="live"):
        date = row.price_observed_at or row.availability_observed_at
        if not date or not row.source_url:
            continue
        branch = row.retailer_location
        division = branch.administrative_area_1 if branch else None
        region = market_region(country, row.locality_id, branch.locality if branch else None, division)
        scope = {"online": "chain", "locality": "area", "branch": "branch", "chain": "chain"}.get(
            row.coverage_scope, "unknown"
        )
        verified = (
            scope == "branch" and row.access_type == "retail" and row.availability_observed_at
            and row.stock_observation_status == "current" and row.availability != "unknown"
        )
        evidence.append(SupplyEvidence(
            id=row.id, name=row.name, country=country,
            product_id=row.canonical_product_id or row.product_id, variant_id=row.canonical_variant_id or row.variant_id,
            variant_label=row.variant_label,
            region=region, administrative_area_1=division, retailer_location_id=row.retailer_location_id,
            category=row.category, kind="listing" if row.access_type == "retail" else "community",
            retailer=row.retailer_name, site_reference=row.store_reference, scope=scope,
            price=row.price_amount, currency=row.currency, unit="pack",
            pack_quantity=row.pack_quantity, unit_kind=row.unit_kind, access=row.access_type,
            price_status=row.price_status, stock="confirmed" if verified else "outdated"
            if scope == "branch" and row.stock_observation_status == "stale" else "unknown",
            availability=row.availability if verified else None,
            stock_units=row.stock_units if verified else None, observed_at=date.date(),
            stock_observed_at=row.availability_observed_at.date() if row.availability_observed_at else None,
            source=row.source_label or row.source, source_url=row.source_url, is_sample=False,
            **(branch_position(branch, now) if scope == "branch" else {}),
        ))
    statement = branch_rows("live", country).where(RetailerLocation.location_verified_at <= now,
        RetailerLocation.location_source_url.is_not(None))
    for branch, retailer, source in db.execute(statement):
        if "live" not in source.allowed_uses:
            continue
        evidence.append(SupplyEvidence(
            id=f"location-{branch.id}", name={"es": retailer.display_name, "en": retailer.display_name},
            country=country, region=market_region(country, branch.locality_id, branch.locality, branch.administrative_area_1),
            administrative_area_1=branch.administrative_area_1, retailer_location_id=branch.id,
            kind="retailer", retailer=retailer.display_name, site_reference=branch.branch_name,
            scope="branch", observed_at=as_utc(branch.location_verified_at).date(),
            source=source.attribution, source_url=branch.location_source_url, is_sample=False,
            **branch_position(branch, now),
        ))
    return [*evidence, *community_supply(db, country, now, stale_days)]


def community_supply(db, country, now, stale_days):
    statement = published_community_rows(country, now, stale_days).where(
        CommunityProgram.access_type.in_(("donated", "subsidized")),
    )
    programmes = list(db.execute(statement))
    sites = defaultdict(list)
    for site in db.scalars(select(DistributionLocation).where(
        DistributionLocation.dataset_scope == "live",
        DistributionLocation.country_code == country,
        DistributionLocation.program_id.in_(statement.with_only_columns(CommunityProgram.id)),
        DistributionLocation.location_verified_at <= now,
        DistributionLocation.location_verified_at >= now - timedelta(days=stale_days),
    )):
        sites[site.program_id].append(site)
    for programme, source in programmes:
        if "live" not in source.allowed_uses:
            continue
        categories = [kind for kind in programme.details.get("products", [])
                      if isinstance(kind, str) and kind in CATEGORY_DETAILS]
        for site in sites[programme.id] or [None]:
            region = (market_region(country, site.locality_id, site.locality, site.administrative_area_1)
                      if site else market_region(country, programme.locality_id))
            yield SupplyEvidence(
                id="programme-" + (site.id if site else programme.id), product_id=programme.id,
                name={"es": programme.name, "en": programme.name}, kind="community", country=country,
                region=region, category=categories[0] if len(set(categories)) == 1 else None,
                scope="area" if region else "unknown", access=programme.access_type,
                observed_at=as_utc(programme.verified_at).date(), source=source.attribution,
                source_url=programme.source_url, is_sample=False,
            )


def administrative_label(country, region, recorded=None):
    if recorded or (region and region.administrative_area_1):
        return recorded or region.administrative_area_1
    if region:
        place = gazetteer()[country].get(DEMO_LOCALITIES.get(region.id, region.id))
        if place:
            return place.division
    return None


def area_group(level, country, region, recorded=None):
    if level == "country":
        return country, country
    if level == "administrative_area_1":
        name = administrative_label(country, region, recorded)
        return (key("administrative-area", country, area_token(name)), name) if name else None
    return (region.id, region.name) if region else None


def retailer_identity(row):
    return row.retailer_location_id or (row.retailer or row.id, row.region.id if row.region else None,
                                       row.site_reference)


def geographic_coverage(cells, supply, level):
    demand = defaultdict(list)
    observed = defaultdict(list)
    names = {}
    for cell in cells:
        group = area_group(level, cell.country, cell.region)
        if group:
            id_, name = group
            names.setdefault(id_, name)
            demand[id_].append(cell)
    for row in supply:
        group = area_group(level, row.country, row.region, row.administrative_area_1)
        if group:
            id_, name = group
            names[id_] = min(name, names.get(id_, name), key=lambda item: (len(item), normalized(item)))
            observed[id_].append(row)
    country = (cells[0] if cells else supply[0]).country if cells or supply else None
    places = gazetteer()[country] if country else {}
    capitals = {}
    if level == "administrative_area_1":
        for place in places.values():
            division = area_token(place.division)
            if place.latitude is not None and (division not in capitals or place.population > capitals[division].population):
                capitals[division] = place
    rows = []
    for id_, name in sorted(names.items(), key=lambda entry: (normalized(entry[1]), entry[0])):
        location = (capitals.get(area_token(name)) if level == "administrative_area_1"
                    else places.get(DEMO_LOCALITIES.get(id_, id_)))
        _, unmatched, outcomes = totals(demand[id_])
        rows.append(GeographicCoverage(id=id_, name=name, requests=sum(cell.requests for cell in demand[id_]) or None,
            observed_listings=sum(row.kind == "listing" for row in observed[id_]) if observed[id_] else None,
            retailer_locations=len({retailer_identity(row) for row in observed[id_]
                                    if row.kind == "retailer" or row.scope == "branch"}) if observed[id_] else None,
            unmatched=unmatched, outside_budget=outcomes.get("outside_budget", 0) if outcomes is not None else None,
            assistance=len({row.product_id or row.id for row in observed[id_] if row.kind == "community"})
            if observed[id_] else None,
            latitude=location.latitude if location else None, longitude=location.longitude if location else None,
        ))
    return rows


def totals(cells):
    if not cells or any(cell.outcomes is None for cell in cells):
        return None, None, None
    outcomes = Counter()
    for cell in cells:
        outcomes.update(cell.outcomes)
    suitable, gap = outcomes["suitable"], sum(outcomes[key] for key in GAP_OUTCOMES)
    return (suitable, gap, dict(outcomes)) if suitable + gap else (None, None, dict(outcomes))


def series(cells, group):
    groups = defaultdict(list)
    for cell in cells:
        groups[group(cell)].append(cell)
    result = []
    for (id_, label), group_cells in sorted(groups.items()):
        suitable, gap, _ = totals(group_cells)
        result.append(
            MetricGroup(
                id=id_,
                label=label,
                requests=sum(cell.requests for cell in group_cells),
                suitable=suitable,
                without_suitable=gap,
            )
        )
    return result


def prices_for(supply):
    prices = defaultdict(list)
    for row in supply:
        if row.kind == "listing" and (row.is_sample or row.price_status == "current") and all(
            value is not None
            for value in (row.category, row.currency, row.pack_quantity, row.unit_kind, row.price)
        ):
            prices[(row.category, row.currency, row.pack_quantity, row.unit_kind)].append(row.price)
    return [
        MarketPriceRange(
            category=category,
            currency=currency,
            pack_quantity=count,
            unit_kind=unit,
            minimum=min(values),
            maximum=max(values),
            observations=len(values),
        )
        for (category, currency, count, unit), values in sorted(prices.items())
    ]


def opportunities_for(cells, supply, affordability):
    budget_gaps = {(row.region.id, row.category) for row in affordability}
    by_market = defaultdict(list)
    for cell in cells:
        by_market[(cell.region.id, cell.category)].append(cell)
    result = []
    for (region, category), group in by_market.items():
        _, gap, outcomes = totals(group)
        evidence = [
            row for row in supply if row.region and row.region.id == region and row.category == category
        ]
        if evidence and not gap and (region, category) not in budget_gaps:
            continue
        result.append(
            MarketOpportunity(
                id=f"{region}:{category}",
                region=group[0].region,
                country=group[0].country,
                category=category,
                start=min(cell.period for cell in group),
                end=max(cell.period for cell in group),
                requests=sum(cell.requests for cell in group),
                without_suitable=gap,
                outside_budget=outcomes.get("outside_budget", 0) if outcomes is not None else None,
                observed_listings=sum(row.kind == "listing" for row in evidence) if evidence else None,
                basis="recorded_gap" if gap and evidence else "coverage_review",
                sources=evidence[:5],
                action=(
                    "affordability" if (region, category) in budget_gaps or outcomes and outcomes.get("outside_budget")
                    else "distribution" if outcomes and any(item.band == "free" for cell in group for item in cell.budgets)
                    else "sourcing" if category == "reusable_pad" and gap and group[0].country == "CR"
                    else "coverage"
                ),
            )
        )
    return sorted(
        result,
        key=lambda item: (
            item.basis != "recorded_gap",
            -(item.without_suitable or 0),
            -item.requests,
            item.id,
        ),
    )[:25]


def overview(db, filters, settings, now):
    database_listings = []
    mapped_retailers = None
    research = []
    sample_history = None
    current_month = local_month(now)
    live_workspace = filters.mode == "live" and settings.catalogue_scope == "live"
    if live_workspace and any(period and period > current_month for period in (filters.start, filters.end)):
        raise ApiError("future_period", 422)
    if filters.mode == "demo":
        names = {
            row.id: row.data["name"]
            for row in db.scalars(select(CatalogRecord).where(CatalogRecord.kind == "region"))
        }
        cells = demo_cohorts(db, names)
        supply = demo_supply(db, names, now, settings.stale_days)
        database_listings = supply
        if settings.catalogue_scope == "demo" and settings.market_regional_demo:
            sample_cells, sample_supply, sample_history, research = regional_evidence(filters.country, now, budget_count)
            released = {(cell.region.id, cell.category, cell.period) for cell in cells if cell.country == filters.country}
            cells.extend(cell for cell in sample_cells if (cell.region.id, cell.category, cell.period) not in released)
            supply = [*supply, *sample_supply]
    else:
        live = live_evidence(settings.market_live_snapshot)
        cells = [cell for cell in live.cohorts if cell.period < local_month(now)]
        limit = now.date() - timedelta(days=settings.stale_days)
        supply = [
            row.model_copy(update={"stock": "outdated", "stock_units": None, "availability": None})
            if row.stock == "confirmed" and row.stock_observed_at < limit
            else row
            for row in live.supply
            if row.observed_at <= now.date()
            and (row.stock_observed_at is None or row.stock_observed_at <= now.date())
        ]
        if settings.catalogue_scope == "live":
            research = records_for(db, filters.country, include_noncommercial=settings.market_noncommercial_research)
            combined = {row.id: row for row in supply}
            database_listings = live_supply(db, filters.country, now, settings.stale_days)
            combined.update({row.id: row for row in database_listings})
            supply = list(combined.values())
            if not filters.category:
                mapped = osm_rows(filters.country).where(RetailerLocation.osm_kind != "community")
                if filters.region:
                    mapped = mapped.where(RetailerLocation.locality_id == filters.region)
                if filters.administrative_area_1:
                    mapped = mapped.where(func.lower(RetailerLocation.administrative_area_1)
                                          == filters.administrative_area_1.lower())
                mapped_retailers = db.scalar(mapped.with_only_columns(func.count(RetailerLocation.id))) or None
    countries_cells = [cell for cell in cells if cell.country == filters.country]
    countries_supply = [row for row in supply if row.country == filters.country]
    area_labels = {}
    for name in ([administrative_label(cell.country, cell.region) for cell in countries_cells]
                 + [administrative_label(row.country, row.region, row.administrative_area_1) for row in countries_supply]):
        if name:
            token = area_token(name)
            area_labels[token] = min(name, area_labels.get(token, name), key=lambda item: (len(item), normalized(item)))
    if live_workspace:
        for place in gazetteer()[filters.country].values():
            if place.division:
                area_labels.setdefault(area_token(place.division), place.division)
    administrative_areas = sorted(area_labels.values(), key=normalized)
    if filters.administrative_area_1:
        area = area_token(filters.administrative_area_1)
        countries_cells = [cell for cell in countries_cells
                           if area_token(administrative_label(cell.country, cell.region)) == area]
        countries_supply = [row for row in countries_supply
                            if area_token(administrative_label(row.country, row.region, row.administrative_area_1)) == area]
    available = {
        region.id: region
        for region in (
            [cell.region for cell in countries_cells] + [row.region for row in countries_supply if row.region]
        )
    }
    if filters.region and (place := locality(filters.country, filters.region)):
        available.setdefault(filters.region, MarketRegion(
            id=filters.region, name=place.name, administrative_area_1=place.division or None,
        ))
    months = sorted(
        {cell.period for cell in countries_cells}
        | {row.observed_at.strftime("%Y-%m") for row in countries_supply if row.observed_at}
    )
    if live_workspace:
        end = filters.end or current_month
        start = filters.start or f"{end[:4]}-01"
    else:
        start = filters.start or (months[0] if months else current_month)
        end = filters.end or (months[-1] if months else current_month)
    if not filters.start and filters.end and start > end:
        start = end
    if not filters.end and filters.start and start > end:
        end = start
    selected = filters.model_copy(update={"start": start, "end": end})
    cells = [
        cell
        for cell in countries_cells
        if start <= cell.period <= end
        and (not filters.region or filters.region == cell.region.id)
        and (not filters.category or filters.category == cell.category)
    ]
    selected_supply = [
        row
        for row in countries_supply
        if (not filters.region or (row.region and filters.region == row.region.id))
        and (not filters.category or filters.category == row.category)
    ]
    supply = [row for row in selected_supply if not row.observed_at or start <= row.observed_at.strftime("%Y-%m") <= end]
    suitable, gap, outcomes = totals(cells)
    known = (suitable + gap) if suitable is not None else 0
    budgets = Counter()
    for cell in cells:
        for item in cell.budgets:
            budgets[(item.currency, item.band)] += item.requests
    released_budgets = [budget_count(currency, band, count) for (currency, band), count in sorted(budgets.items())]
    listings = [row for row in supply if row.kind == "listing"]
    affordable = affordability_gaps(cells, supply)
    coverage_rows = geographic_coverage(cells, supply, filters.geography_level)
    labels = {row.id: row.name for row in coverage_rows}

    def released_geography(cell):
        area_id, _ = area_group(filters.geography_level, cell.country, cell.region)
        return area_id, labels[area_id]

    return MarketOverview(
        filters=selected,
        minimum_cohort=MINIMUM_COHORT,
        reporting_months=months,
        regions=sorted(available.values(), key=lambda item: item.name),
        release_bases=sorted({cell.basis for cell in cells}),
        metrics=MarketMetrics(
            requests=sum(cell.requests for cell in cells) if cells else None,
            suitable=suitable,
            without_suitable=gap,
            match_rate=round(100 * suitable / known, 1) if known else None,
            known_outcomes=known if known else None,
            unmatched_rate=round(100 * gap / known, 1) if known else None,
            listings=len(listings) if supply else None,
            retailer_locations=len(
                {
                    retailer_identity(row)
                    for row in supply
                    if row.kind == "retailer" or row.scope == "branch"
                }
            )
            if supply
            else None,
            verified_stock_listings=sum(row.stock == "confirmed" for row in supply) if supply else None,
            participating_localities=len({row.region.id for row in supply if row.region}) if supply else None,
            distinct_products=len({row.product_id for row in listings})
            if listings and all(row.product_id for row in listings) else None,
            retailers=len({row.retailer for row in supply if row.retailer}) if supply else None,
            current_prices=sum(row.price is not None and row.price_status == "current" for row in listings)
            if listings else None,
            dated_prices=sum(row.price is not None and row.observed_at is not None for row in listings) if listings else None,
        ),
        outcomes=outcomes,
        trends=series(cells, lambda cell: (cell.period, cell.period)),
        categories=series(cells, lambda cell: (cell.category, cell.category)),
        geography=series(
            [cell for cell in cells if area_group(filters.geography_level, cell.country, cell.region)],
            released_geography,
        ),
        geographic_coverage=coverage_rows,
        administrative_areas=administrative_areas,
        budgets=released_budgets,
        median_budget_bands=budget_medians(released_budgets),
        comparable_prices=comparable_prices(
            db, selected_supply, selected, now, {row.id for row in database_listings}, sample_history,
        ),
        assortment=retailer_assortment(supply),
        mapped_retailers=mapped_retailers,
        affordability_gaps=affordable,
        prices=prices_for(supply),
        supply=supply,
        supply_limited=not any(row.kind != "retailer" for row in supply),
        opportunities=opportunities_for(cells, supply, affordable),
        research=research,
        research_preview=live_workspace and settings.market_noncommercial_research,
        supply_outside_period=sum(row.kind == "listing" for row in selected_supply)
        - sum(row.kind == "listing" for row in supply),
        current_month=current_month if live_workspace else None,
        map_frame=map_frame(selected),
    )
