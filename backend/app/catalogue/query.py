import base64
import binascii
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.catalogue.grouping import apply_memberships, group_listings
from app.catalogue.models import (
    PackVariant,
    PriceObservation,
    Product,
    PrototypePage,
    Retailer,
    RetailerLocation,
    RetailListing,
    Source,
)
from app.catalogue.normalize import as_utc, key, normalized
from app.catalogue.pricing import payable, payable_original, price_status, unit_price
from app.errors import ApiError
from app.geography import GeoFilters, location_value, name_filters, search_center, spatial_expressions
from app.schemas import (
    AccessArea,
    AccessType,
    Availability,
    BudgetCurrency,
    Category,
    CentralCountry,
    Listing,
    LocalityID,
    LocalText,
    RegionID,
    RetailerBranch,
    SearchCoverage,
)
from app.services.catalog import age_status

DEMO = "demo"
EARLIEST = datetime.min.replace(tzinfo=UTC)


class ProductQuery(GeoFilters):
    group_by_product: bool = False
    q: str | None = Field(default=None, min_length=1, max_length=100)
    category: Category | None = None
    categories: list[Category] | None = Field(default=None, min_length=1, max_length=9)
    region_id: RegionID | None = None
    max_price_crc: int | None = Field(default=None, ge=0, le=100_000_000)
    reusable: bool | None = None
    access_type: AccessType | None = None
    availability: Availability | None = None
    sort: Literal["id", "price_asc", "price_desc", "unit_price_asc", "newest", "distance"] = "id"
    limit: int = Field(default=100, ge=1, le=100)
    cursor: str | None = Field(default=None, min_length=1, max_length=256)
    country: CentralCountry | None = None
    locality_id: LocalityID | None = None
    radius_km: int | None = Field(default=None, ge=1, le=500)
    budget_amount: Decimal | None = Field(default=None, ge=0, le=100_000_000, decimal_places=2)
    budget_currency: BudgetCurrency | None = None
    display_currency: BudgetCurrency | None = None
    free_only: bool | None = None

    @model_validator(mode="after")
    def validate_discovery(self):
        scoped_geo = self.locality_id or self.radius_km or self.center_latitude is not None or any(self.area_names().values())
        if self.country is None and scoped_geo:
            raise ValueError("Specify a country for geographical search")
        if self.radius_km and self.locality_id is None and self.center_latitude is None:
            raise ValueError("Specify a locality or point for the radius")
        if self.sort == "distance" and not (self.locality_id or self.center_latitude is not None):
            raise ValueError("Specify a locality or point for distance sorting")
        if (self.budget_amount is None) != (self.budget_currency is None):
            raise ValueError("Specify both a budget amount and currency")
        if self.budget_amount is not None and self.max_price_crc is not None:
            raise ValueError("Specify one price limit")
        if self.category is not None and self.categories is not None:
            raise ValueError("Provide a category or categories")
        if self.free_only and (self.max_price_crc or self.budget_amount):
            raise ValueError("Free options require a zero or omitted budget")
        if self.categories is not None:
            self.categories = sorted(set(self.categories))
        return self

    def access_area(self) -> AccessArea | None:
        if not self.country:
            return None
        return AccessArea(country=self.country, locality_id=self.locality_id,
                          radius_km=self.radius_km if self.locality_id else None)


def published(scope: str = DEMO) -> tuple:
    if scope == "preview":
        return (
            RetailListing.dataset_scope == "preview",
            RetailListing.publication_status == "staged",
            Source.permission_status != "rejected",
            Source.collection_status == "permitted",
            Source.country_code == RetailListing.country_code,
        )
    permissions = (
        (Source.acquisition_method == "fictional",)
        if scope == DEMO else
        (Source.acquisition_method.not_in(("fictional", "openstreetmap")), Source.reviewed_at.is_not(None), Source.attribution.is_not(None),
         Source.country_code == RetailListing.country_code)
    )
    return (
        RetailListing.dataset_scope == scope,
        RetailListing.publication_status == "published",
        Source.permission_status == "approved",
        *permissions,
    )


def listing_rows(query: ProductQuery, sample_regions: list[RegionID] | None = None, *, scope: str = DEMO):
    statement = (
        select(RetailListing, PackVariant, Product, Retailer, Source)
        .join_from(
            RetailListing,
            PackVariant,
            (PackVariant.id == RetailListing.variant_id)
            & (PackVariant.dataset_scope == RetailListing.dataset_scope),
        )
        .join_from(
            PackVariant,
            Product,
            (Product.id == PackVariant.product_id) & (Product.dataset_scope == PackVariant.dataset_scope),
        )
        .join_from(
            RetailListing,
            Retailer,
            (Retailer.id == RetailListing.retailer_id)
            & (Retailer.dataset_scope == RetailListing.dataset_scope),
        )
        .join_from(
            RetailListing,
            Source,
            (Source.id == RetailListing.source_id) & (Source.dataset_scope == RetailListing.dataset_scope),
        )
        .where(*published(scope))
    )
    if scope == "preview":
        statement = statement.join(PrototypePage,
            (PrototypePage.dataset_scope == RetailListing.dataset_scope)
            & (PrototypePage.source_id == RetailListing.source_id)
            & (PrototypePage.url == RetailListing.source_url)
            & (PrototypePage.kind == "product")
            & (PrototypePage.status == "collected"))
    for column, value in (
        (RetailListing.region_id, query.region_id),
        (Product.category, query.category),
        (Product.reusable, query.reusable),
        (RetailListing.access_type, query.access_type),
        (RetailListing.availability, query.availability if scope == DEMO else None),
    ):
        if value is not None:
            statement = statement.where(column == value)
    if scope in ("live", "preview") and query.country:
        statement = statement.where(RetailListing.country_code == query.country)
    if query.categories:
        statement = statement.where(Product.category.in_(query.categories))
    return (
        statement if sample_regions is None else statement.where(RetailListing.region_id.in_(sample_regions))
    )


def project(row, observation, now: datetime, stale_days: int, prototype_page=None) -> Listing:
    listing, variant, product, store, source = row[:5]
    branch = row[5] if len(row) > 5 else None
    distance = row[6] if len(row) > 6 else None
    public_branch = location_value(RetailerBranch, branch, distance, retailer_id=store.id,
        retailer_name=store.display_name, branch_name=branch.branch_name) if branch else None
    price = observation.price_crc if observation else None
    amount = observation.price_amount if observation else None
    observed = as_utc(observation.observed_at) if observation else None
    stock_date = as_utc(listing.availability_observed_at)
    if listing.dataset_scope == "live" and source.collector_config:
        policy = source.collector_config.get("stale_days")
        if type(policy) is int and 1 <= policy <= 180:
            stale_days = policy
    stock_age = age_status(stock_date, now, stale_days)
    orderable = None
    orderability_date = as_utc(prototype_page.stock_checked_at) if prototype_page else None
    if prototype_page and age_status(orderability_date, now, stale_days) is None:
        variant_facts = (prototype_page.facts or {}).get("variants", {}).get(listing.external_id, {})
        orderable = variant_facts.get("published_orderable")
    conditions = [
        value
        for value in (
            listing.access_conditions,
            observation.conditions if observation else None,
        )
        if value
    ]
    return Listing(
        is_sample=listing.dataset_scope == DEMO,
        dataset_scope="live" if listing.dataset_scope == "preview" else listing.dataset_scope,
        is_prototype=listing.dataset_scope == "preview",
        requires_review=listing.dataset_scope == "preview",
        commercial_reuse_status=source.commercial_reuse_status if listing.dataset_scope == "preview" else None,
        published_online_availability=listing.availability if listing.dataset_scope == "preview" and stock_age is None else None,
        published_online_orderable=orderable if type(orderable) is bool else None,
        id=listing.id,
        currency=observation.currency if observation else "CRC" if listing.dataset_scope == DEMO else None,
        price_amount=amount,
        unit_price_amount=unit_price(amount, variant.pack_quantity),
        mandatory_fee_amount=observation.mandatory_fee_amount if observation else None,
        delivery_fee_amount=observation.delivery_fee_amount if observation else None,
        country_code=listing.country_code,
        locality_id=(branch.locality_id or listing.locality_id) if branch else listing.locality_id,
        retailer_location_id=listing.retailer_location_id,
        retailer_location=public_branch,
        distance_km=distance,
        coverage_scope=listing.coverage_scope,
        product_id=listing.legacy_product_id or product.id,
        canonical_product_id=product.id,
        variant_id=variant.id,
        category=product.category,
        name=LocalText(es=product.name_es, en=product.name_en or product.name_es),
        region_id=listing.region_id,
        location=(LocalText(es=branch.formatted_address, en=branch.formatted_address)
                  if branch and branch.formatted_address else listing.location),
        access_type=listing.access_type,
        retailer_name=store.display_name,
        store_reference=listing.store_reference,
        reusable=product.reusable,
        brand=product.brand,
        variant_label=variant.label,
        size=variant.size or product.size,
        absorbency=product.absorbency,
        price_crc=price,
        pack_quantity=variant.pack_quantity,
        unit_kind=variant.unit_kind,
        unit_price_crc=unit_price(price, variant.pack_quantity),
        verified_at=observed,
        availability=listing.availability,
        stock_units=listing.stock_units,
        stock_observation_status={"outdated": "stale", "verification_unknown": "unverified"}.get(
            stock_age, "current"
        ),
        availability_observed_at=stock_date or (orderability_date if type(orderable) is bool else None),
        price_observed_at=observed,
        price_status=price_status(observation, now, stale_days),
        delivery=listing.delivery,
        conditions=conditions,
        access_conditions=listing.access_conditions,
        pickup_available=listing.pickup,
        pickup_notes=listing.pickup_notes,
        source_url=listing.source_url,
        source=observation.original_values.get("legacy_source", source.id) if observation else source.id,
        source_label=source.attribution or source.name,
        observation_id=observation.id if observation else None,
        price_type=observation.price_type if observation else None,
        promotion_expires_at=as_utc(observation.promotion_expires_at) if observation else None,
        tax_included=observation.tax_included if observation else None,
        shipping_included=observation.shipping_included if observation else None,
        mandatory_fee_crc=observation.mandatory_fee_crc if observation else None,
        delivery_fee_crc=observation.delivery_fee_crc if observation else None,
    )


def selected_observations(db: Session, statement, now: datetime, scope: str = DEMO) -> dict[str, PriceObservation]:
    listing_scope = statement.with_only_columns(RetailListing.id)
    statement = select(PriceObservation).where(
        PriceObservation.dataset_scope == scope,
        PriceObservation.listing_id.in_(listing_scope),
    )
    groups = defaultdict(list)
    for offer in db.scalars(statement):
        if (as_utc(offer.observed_at) or EARLIEST) <= now:
            groups[offer.listing_id].append(offer)

    def rank(offer):
        expiry = as_utc(offer.promotion_expires_at)
        expired = offer.price_type == "promo" and expiry is not None and expiry <= now
        return (not expired,
                scope == DEMO or offer.price_amount is not None or offer.price_crc is not None,
                as_utc(offer.observed_at) or EARLIEST, as_utc(offer.ingestion_at), offer.id)

    selected = {}
    for id_, offers in groups.items():
        superseded = {offer.supersedes_id for offer in offers if offer.supersedes_id}
        candidates = [offer for offer in offers if offer.id not in superseded]
        if candidates:
            selected[id_] = max(candidates, key=rank)
    return selected


def catalogue_listings(
    db: Session,
    now: datetime,
    stale_days: int,
    query: ProductQuery | None = None,
    *,
    sample_regions: list[RegionID] | None = None,
    estimated_ceiling: Decimal | None = None,
    default_radius: int = 25,
    scope: str = DEMO,
    coverage: SearchCoverage | None = None,
) -> list[Listing]:
    query = query or ProductQuery()
    statement = listing_rows(query, sample_regions, scope=scope)
    if scope in ("live", "preview"):
        statement = statement.outerjoin_from(RetailListing, RetailerLocation,
            (RetailListing.dataset_scope == RetailerLocation.dataset_scope)
            & (RetailListing.retailer_location_id == RetailerLocation.id)).add_columns(RetailerLocation)
        explicit_center = query.center_latitude is not None
        center = search_center(query.country or (coverage.country if coverage else None),
            query.locality_id or (coverage.locality.id if coverage and coverage.locality else None),
            query.center_latitude, query.center_longitude)
        radius = query.radius_km or (coverage.radius_km if coverage else None)
        if explicit_center and center is None:
            raise ApiError("invalid_input", 422)
        if explicit_center and radius is None:
            radius = default_radius
        if explicit_center or any(query.area_names().values()):
            statement = statement.where(RetailerLocation.id.is_not(None), *name_filters(RetailerLocation, query))
        distance, within = spatial_expressions(db, RetailerLocation, center, radius)
        if distance is not None:
            statement = statement.add_columns(distance)
        if within is not None:
            statement = statement.where(within if explicit_center else or_(within, RetailerLocation.latitude.is_(None)))
    observations = selected_observations(db, statement, now, scope)
    if scope == "preview":
        statement = statement.add_columns(PrototypePage)
    rows = [
        project(row[:-1], observations.get(row[0].id), now, stale_days, row[-1])
        if scope == "preview" else project(row, observations.get(row[0].id), now, stale_days)
        for row in db.execute(statement)
        if scope in row[4].allowed_uses
    ]
    rows = apply_memberships(db, scope, rows)
    if scope in ("live", "preview") and query.availability:
        rows = [row for row in rows if known_availability(row) == query.availability]
    if scope in ("live", "preview") and query.center_latitude is None and coverage and coverage.status != "country":
        rows = [row for row in rows if in_area(row, coverage)]
    words = normalized(query.q).split()
    if words:

        def matches(row: Listing) -> bool:
            haystack = normalized(
                " ".join(
                    value
                    for value in (
                        row.name.es,
                        row.name.en,
                        row.brand,
                        row.variant_label,
                        row.retailer_name,
                        row.category.replace("_", " "),
                    )
                    if value
                )
            )
            return all(word in haystack for word in words)

        rows = [row for row in rows if matches(row)]
    ceiling = estimated_ceiling if estimated_ceiling is not None else query.max_price_crc
    if scope in ("live", "preview"):
        amount = query.budget_amount if query.budget_amount is not None else query.max_price_crc
        currency = query.budget_currency or ("CRC" if query.max_price_crc is not None else None)
        if query.free_only or amount is not None:
            def affordable(row):
                _, total = payable_original(row, 1, False)
                if total is None:
                    return False
                if query.free_only:
                    return row.access_type != "retail" and total == 0 and row.price_status in ("current", "conditional")
                return row.currency == currency and row.price_status == "current" and total <= amount
            rows = [row for row in rows if affordable(row)]
        return rows
    if query.free_only:
        rows = [
            row
            for row in rows
            if row.price_status in ("current", "conditional") and payable(row, 1, False)[1] == 0
        ]
    elif ceiling is not None:
        rows = [
            row
            for row in rows
            if row.price_status == "current" and row.price_crc is not None and row.price_crc <= ceiling
        ]
    return rows


def known_availability(row: Listing) -> Availability:
    if row.coverage_scope not in ("branch", "locality") or row.stock_observation_status != "current":
        return "unknown"
    return row.availability


def in_area(row: Listing, coverage: SearchCoverage) -> bool:
    if row.coverage_scope in ("online", "chain"):
        return True
    if not coverage.locality:
        return False
    if coverage.radius_km and row.distance_km is not None:
        return row.distance_km <= coverage.radius_km
    if row.locality_id == coverage.locality.id:
        return True
    return False


def grouped_page(rows, query, *, scope):
    if not query.group_by_product:
        listings, cursor = page(rows, query, scope=scope)
        return listings, group_listings(listings), cursor
    groups = group_listings(ordered_listings(rows, query))
    by_offer = {group.representative.id: group for group in groups}
    representatives, cursor = page([group.representative for group in groups], query, scope=scope)
    return representatives, [by_offer[offer.id] for offer in representatives], cursor


def ordered_listings(rows: list[Listing], query: ProductQuery) -> list[Listing]:
    def order(row: Listing):
        current = row.price_status == "current"
        price = row.price_crc if row.is_sample else row.price_amount
        unit = row.unit_price_crc if row.is_sample else row.unit_price_amount
        currency = row.currency or ""
        if query.sort == "distance":
            return (row.distance_km is None, row.distance_km or 0, row.id)
        if query.sort == "unit_price_asc":
            return (
                row.category,
                row.unit_kind or "",
                currency,
                not current or unit is None,
                unit or 0,
                row.id,
            )
        if query.sort in ("price_asc", "price_desc"):
            values = (price or 0) * (-1 if query.sort == "price_desc" else 1)
            return (not current or price is None, currency, values, row.id)
        if query.sort == "newest":
            instant = row.price_observed_at or EARLIEST
            elapsed = instant - EARLIEST
            return (
                row.price_observed_at is None,
                -elapsed.days,
                -elapsed.seconds,
                -elapsed.microseconds,
                row.id,
            )
        return (row.id,)

    return sorted(rows, key=order)


def page(rows: list[Listing], query: ProductQuery, *, scope: str = DEMO) -> tuple[list[Listing], str | None]:
    rows = ordered_listings(rows, query)
    filters = query.model_dump(exclude={"cursor", "limit"})
    if not query.group_by_product:
        filters.pop("group_by_product")
    for field in ("categories", "display_currency", "free_only", "administrative_area_1", "administrative_area_2",
                  "administrative_area_3", "locality", "neighborhood", "center_latitude", "center_longitude"):
        if filters[field] is None:
            filters.pop(field)
    fingerprint = (key("search", filters) if scope == DEMO else key("search", scope, filters))[:16]
    if query.cursor:
        try:
            data = base64.b64decode(query.cursor, altchars=b"-_", validate=True).decode("utf-8")
            expected, last_id = data.split(":", 1)
            if expected != fingerprint:
                raise ValueError()
            index = next(i for i, row in enumerate(rows) if row.id == last_id)
        except (ValueError, UnicodeError, StopIteration, binascii.Error):
            raise ApiError("invalid_input", 422) from None
        rows = rows[index + 1 :]
    selected = rows[: query.limit]
    cursor = None
    if len(rows) > query.limit:
        data = f"{fingerprint}:{selected[-1].id}".encode("utf-8")
        cursor = base64.urlsafe_b64encode(data).decode("ascii")
    return selected, cursor
