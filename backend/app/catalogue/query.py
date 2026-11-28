import base64
import binascii
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue.models import PackVariant, PriceObservation, Product, Retailer, RetailListing, Source
from app.catalogue.normalize import as_utc, key, normalized
from app.catalogue.pricing import payable, price_status, unit_price
from app.errors import ApiError
from app.schemas import (
    AccessArea,
    AccessType,
    Availability,
    BudgetCurrency,
    Category,
    CentralCountry,
    Contract,
    Listing,
    LocalityID,
    LocalText,
    RegionID,
)
from app.services.catalog import age_status

DEMO = "demo"
EARLIEST = datetime.min.replace(tzinfo=UTC)


class ProductQuery(Contract):
    q: str | None = Field(default=None, min_length=1, max_length=100)
    category: Category | None = None
    categories: list[Category] | None = Field(default=None, min_length=1, max_length=8)
    region_id: RegionID | None = None
    max_price_crc: int | None = Field(default=None, ge=0, le=100_000_000)
    reusable: bool | None = None
    access_type: AccessType | None = None
    availability: Availability | None = None
    sort: Literal["id", "price_asc", "price_desc", "unit_price_asc", "newest"] = "id"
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
        if self.country is None and (self.locality_id or self.radius_km):
            raise ValueError("Specify a country for the locality or radius")
        if self.radius_km and self.locality_id is None:
            raise ValueError("Specify a locality for the radius")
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
        return AccessArea(country=self.country, locality_id=self.locality_id, radius_km=self.radius_km)


def published() -> tuple:
    return (
        RetailListing.dataset_scope == DEMO,
        RetailListing.publication_status == "published",
        Source.dataset_scope == DEMO,
        Source.permission_status == "approved",
        Source.acquisition_method == "fictional",
    )


def listing_rows(query: ProductQuery, sample_regions: list[RegionID] | None = None):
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
        .where(*published())
    )
    for column, value in (
        (RetailListing.region_id, query.region_id),
        (Product.category, query.category),
        (Product.reusable, query.reusable),
        (RetailListing.access_type, query.access_type),
        (RetailListing.availability, query.availability),
    ):
        if value is not None:
            statement = statement.where(column == value)
    if query.categories:
        statement = statement.where(Product.category.in_(query.categories))
    return (
        statement if sample_regions is None else statement.where(RetailListing.region_id.in_(sample_regions))
    )


def project(row, observation, now: datetime, stale_days: int) -> Listing:
    listing, variant, product, store, source = row
    price = observation.price_crc if observation else None
    observed = as_utc(observation.observed_at) if observation else None
    stock_date = as_utc(listing.availability_observed_at)
    stock_age = age_status(stock_date, now, stale_days)
    conditions = [
        value
        for value in (
            listing.access_conditions,
            observation.conditions if observation else None,
        )
        if value
    ]
    return Listing(
        id=listing.id,
        product_id=listing.legacy_product_id or product.id,
        canonical_product_id=product.id,
        variant_id=variant.id,
        category=product.category,
        name=LocalText(es=product.name_es, en=product.name_en or product.name_es),
        region_id=listing.region_id,
        location=listing.location,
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
        availability_observed_at=stock_date,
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


def selected_observations(db: Session, statement, now: datetime) -> dict[str, PriceObservation]:
    listing_scope = statement.with_only_columns(RetailListing.id)
    statement = select(PriceObservation).where(
        PriceObservation.dataset_scope == DEMO,
        PriceObservation.listing_id.in_(listing_scope),
    )
    groups = defaultdict(list)
    for offer in db.scalars(statement):
        if (as_utc(offer.observed_at) or EARLIEST) <= now:
            groups[offer.listing_id].append(offer)

    def rank(offer):
        expiry = as_utc(offer.promotion_expires_at)
        expired = offer.price_type == "promo" and expiry is not None and expiry <= now
        return (not expired, as_utc(offer.observed_at) or EARLIEST, as_utc(offer.ingestion_at), offer.id)

    selected = {}
    for id_, offers in groups.items():
        superseded = {offer.supersedes_id for offer in offers if offer.supersedes_id}
        candidates = [offer for offer in offers if offer.id not in superseded]
        if candidates:
            selected[id_] = max(candidates, key=rank)
    return selected


def demo_listings(
    db: Session,
    now: datetime,
    stale_days: int,
    query: ProductQuery | None = None,
    *,
    sample_regions: list[RegionID] | None = None,
    estimated_ceiling: Decimal | None = None,
) -> list[Listing]:
    query = query or ProductQuery()
    statement = listing_rows(query, sample_regions)
    observations = selected_observations(db, statement, now)
    rows = [
        project(row, observations.get(row[0].id), now, stale_days)
        for row in db.execute(statement)
        if "demo" in row[4].allowed_uses
    ]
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


def page(rows: list[Listing], query: ProductQuery) -> tuple[list[Listing], str | None]:
    def order(row: Listing):
        current = row.price_status == "current"
        if query.sort == "unit_price_asc":
            return (
                row.category,
                row.unit_kind or "",
                not current or row.unit_price_crc is None,
                row.unit_price_crc or 0,
                row.id,
            )
        if query.sort in ("price_asc", "price_desc"):
            values = (row.price_crc or 0) * (-1 if query.sort == "price_desc" else 1)
            return (not current or row.price_crc is None, values, row.id)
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

    rows = sorted(rows, key=order)
    filters = query.model_dump(exclude={"cursor", "limit"})
    for field in ("categories", "display_currency", "free_only"):
        if filters[field] is None:
            filters.pop(field)
    fingerprint = key("search", filters)[:16]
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
