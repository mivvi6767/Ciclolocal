from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class Scoped:
    dataset_scope: Mapped[str] = mapped_column(String(8), primary_key=True)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)


class Source(Scoped, Base):
    __tablename__ = "catalogue_sources"
    __table_args__ = (
        CheckConstraint("dataset_scope IN ('demo', 'research')", name="ck_catalogue_source_scope"),
        CheckConstraint(
            "permission_status IN ('approved', 'pending', 'rejected')", name="ck_catalogue_permission"
        ),
        CheckConstraint(
            "acquisition_method IN ('manual_csv', 'authorized_api', 'licensed_file', 'fictional')",
            name="ck_catalogue_acquisition",
        ),
    )

    name: Mapped[str] = mapped_column(String(200))
    homepage: Mapped[str | None] = mapped_column(String(1000))
    acquisition_method: Mapped[str] = mapped_column(String(24))
    permission_status: Mapped[str] = mapped_column(String(12))
    terms_url: Mapped[str | None] = mapped_column(String(1000))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewer: Mapped[str | None] = mapped_column(String(200))
    allowed_uses: Mapped[list[str]] = mapped_column(JSON)
    attribution: Mapped[str | None] = mapped_column(String(300))
    refresh_policy: Mapped[str | None] = mapped_column(String(300))
    notes: Mapped[str | None] = mapped_column(String(1000))


class Product(Scoped, Base):
    __tablename__ = "catalogue_products"
    __table_args__ = (
        CheckConstraint("dataset_scope IN ('demo', 'research')", name="ck_catalogue_product_scope"),
        UniqueConstraint("dataset_scope", "identity"),
        Index("ix_catalogue_product_category", "dataset_scope", "category"),
    )

    identity: Mapped[str] = mapped_column(String(64))
    name_es: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[str | None] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(30))
    brand: Mapped[str | None] = mapped_column(String(200))
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    reusable: Mapped[bool | None] = mapped_column(Boolean)
    absorbency: Mapped[str | None] = mapped_column(String(20))
    wings: Mapped[bool | None] = mapped_column(Boolean)
    size: Mapped[str | None] = mapped_column(String(20))
    description_ref: Mapped[str | None] = mapped_column(String(1000))


class PackVariant(Scoped, Base):
    __tablename__ = "catalogue_variants"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "product_id"],
            ["catalogue_products.dataset_scope", "catalogue_products.id"],
        ),
        UniqueConstraint("dataset_scope", "identity"),
        UniqueConstraint("dataset_scope", "gtin"),
        CheckConstraint("pack_quantity > 0", name="ck_catalogue_pack_quantity"),
        Index("ix_catalogue_variant_product", "dataset_scope", "product_id"),
    )

    product_id: Mapped[str] = mapped_column(String(64))
    identity: Mapped[str] = mapped_column(String(64))
    gtin: Mapped[str | None] = mapped_column(String(14))
    pack_quantity: Mapped[int | None] = mapped_column(Integer)
    unit_kind: Mapped[str] = mapped_column(String(12))
    label: Mapped[str | None] = mapped_column(String(200))
    size: Mapped[str | None] = mapped_column(String(20))


class Retailer(Scoped, Base):
    __tablename__ = "catalogue_retailers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "source_id"],
            ["catalogue_sources.dataset_scope", "catalogue_sources.id"],
        ),
        UniqueConstraint("dataset_scope", "id", "source_id"),
    )

    source_id: Mapped[str] = mapped_column(String(64))
    display_name: Mapped[str] = mapped_column(String(200))
    website: Mapped[str | None] = mapped_column(String(1000))
    channel: Mapped[str] = mapped_column(String(16))


class RetailListing(Scoped, Base):
    __tablename__ = "catalogue_listings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "variant_id"],
            ["catalogue_variants.dataset_scope", "catalogue_variants.id"],
        ),
        ForeignKeyConstraint(
            ["dataset_scope", "retailer_id", "source_id"],
            ["catalogue_retailers.dataset_scope", "catalogue_retailers.id", "catalogue_retailers.source_id"],
        ),
        UniqueConstraint("dataset_scope", "source_id", "retailer_id", "external_id"),
        UniqueConstraint("dataset_scope", "id", "source_id"),
        Index("ix_catalogue_listing_region", "dataset_scope", "region_id"),
        Index("ix_catalogue_listing_variant", "dataset_scope", "variant_id"),
        Index("ix_catalogue_listing_source", "dataset_scope", "source_id"),
        CheckConstraint("country_code = 'CR'", name="ck_catalogue_country"),
        CheckConstraint("stock_units >= 0", name="ck_catalogue_stock"),
    )

    variant_id: Mapped[str] = mapped_column(String(64))
    legacy_product_id: Mapped[str | None] = mapped_column(String(64))
    retailer_id: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(64))
    external_id: Mapped[str] = mapped_column(String(200))
    country_code: Mapped[str] = mapped_column(String(2))
    region_id: Mapped[str | None] = mapped_column(String(64))
    store_reference: Mapped[str | None] = mapped_column(String(200))
    location: Mapped[dict] = mapped_column(JSON)
    source_url: Mapped[str | None] = mapped_column(String(1000))
    access_type: Mapped[str] = mapped_column(String(16))
    access_conditions: Mapped[str | None] = mapped_column(String(1000))
    pickup_notes: Mapped[str | None] = mapped_column(String(1000))
    pickup: Mapped[bool | None] = mapped_column(Boolean)
    delivery: Mapped[bool | None] = mapped_column(Boolean)
    availability: Mapped[str] = mapped_column(String(16))
    stock_units: Mapped[int | None] = mapped_column(Integer)
    availability_observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    publication_status: Mapped[str] = mapped_column(String(12))


class PriceObservation(Scoped, Base):
    __tablename__ = "catalogue_price_observations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "listing_id", "source_id"],
            ["catalogue_listings.dataset_scope", "catalogue_listings.id", "catalogue_listings.source_id"],
        ),
        ForeignKeyConstraint(
            ["dataset_scope", "supersedes_id", "listing_id", "source_id"],
            [
                "catalogue_price_observations.dataset_scope",
                "catalogue_price_observations.id",
                "catalogue_price_observations.listing_id",
                "catalogue_price_observations.source_id",
            ],
        ),
        UniqueConstraint("dataset_scope", "id", "listing_id", "source_id"),
        UniqueConstraint("dataset_scope", "import_key"),
        UniqueConstraint("dataset_scope", "listing_id", "supersedes_id"),
        Index("ix_catalogue_observation_date", "dataset_scope", "listing_id", "observed_at"),
        CheckConstraint("currency = 'CRC'", name="ck_catalogue_currency"),
        CheckConstraint("price_crc >= 0", name="ck_catalogue_price"),
        CheckConstraint("mandatory_fee_crc >= 0 AND delivery_fee_crc >= 0", name="ck_catalogue_fees"),
    )

    listing_id: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(64))
    import_key: Mapped[str] = mapped_column(String(64))
    external_observation_id: Mapped[str | None] = mapped_column(String(200))
    supersedes_id: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3))
    price_crc: Mapped[int | None] = mapped_column(Integer)
    price_type: Mapped[str] = mapped_column(String(16))
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ingestion_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    promotion_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    conditions: Mapped[str | None] = mapped_column(String(1000))
    tax_included: Mapped[bool | None] = mapped_column(Boolean)
    shipping_included: Mapped[bool | None] = mapped_column(Boolean)
    mandatory_fee_crc: Mapped[int | None] = mapped_column(Integer)
    delivery_fee_crc: Mapped[int | None] = mapped_column(Integer)
    original_price_text: Mapped[str | None] = mapped_column(String(200))
    original_values: Mapped[dict] = mapped_column(JSON)


class ImportBatch(Scoped, Base):
    __tablename__ = "catalogue_import_batches"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "source_id"],
            ["catalogue_sources.dataset_scope", "catalogue_sources.id"],
        ),
    )

    source_id: Mapped[str] = mapped_column(String(64))
    checksum: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16))
    counts: Mapped[dict] = mapped_column(JSON)
    rejected_rows: Mapped[list[dict]] = mapped_column(JSON)


class DuplicateCandidate(Scoped, Base):
    __tablename__ = "catalogue_duplicate_candidates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "product_id"],
            ["catalogue_products.dataset_scope", "catalogue_products.id"],
        ),
        ForeignKeyConstraint(
            ["dataset_scope", "candidate_id"],
            ["catalogue_products.dataset_scope", "catalogue_products.id"],
        ),
        ForeignKeyConstraint(
            ["dataset_scope", "canonical_id"],
            ["catalogue_products.dataset_scope", "catalogue_products.id"],
        ),
    )

    product_id: Mapped[str] = mapped_column(String(64))
    candidate_id: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16))
    reviewer: Mapped[str | None] = mapped_column(String(200))
    resolution: Mapped[str | None] = mapped_column(String(1000))
    canonical_id: Mapped[str | None] = mapped_column(String(64))
