from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, utcnow


class Scoped:
    dataset_scope: Mapped[str] = mapped_column(String(8), primary_key=True)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)


class Source(Scoped, Base):
    __tablename__ = "catalogue_sources"
    __table_args__ = (
        Index("ix_catalogue_source_due", "dataset_scope", "enabled", "next_due_at"),
        CheckConstraint("dataset_scope IN ('demo','research','live','preview')", name="ck_catalogue_source_scope"),
        CheckConstraint(
            "permission_status IN ('approved', 'pending', 'rejected')", name="ck_catalogue_permission"
        ),
        CheckConstraint(
            "acquisition_method IN ('manual_csv', 'authorized_api', 'licensed_file', 'fictional', 'firecrawl', 'openstreetmap')",
            name="ck_catalogue_acquisition",
        ),
        CheckConstraint("(acquisition_method = 'openstreetmap') = (id LIKE 'osm-%')", name="ck_osm_source_namespace"),
        CheckConstraint(
            "(dataset_scope = 'preview') = (id LIKE 'preview-%') AND "
            "(dataset_scope <> 'preview' OR acquisition_method IN ('firecrawl', 'manual_csv'))",
            name="ck_preview_source_namespace",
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
    country_code: Mapped[str | None] = mapped_column(String(2))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    collector_config: Mapped[dict | None] = mapped_column(JSON)
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    license_url: Mapped[str | None] = mapped_column(String(1000))
    geography_snapshot_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    collection_status: Mapped[str | None] = mapped_column(String(16))
    commercial_reuse_status: Mapped[str | None] = mapped_column(String(16))
    collection_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    collection_evidence: Mapped[dict | None] = mapped_column(JSON)


class Product(Scoped, Base):
    __tablename__ = "catalogue_products"
    __table_args__ = (
        CheckConstraint("dataset_scope IN ('demo','research','live','preview')", name="ck_catalogue_product_scope"),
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
        CheckConstraint(
            "country_code IN ('BZ','GT','HN','SV','NI','CR','PA') AND (dataset_scope IN ('live','preview') OR country_code = 'CR')",
            name="ck_catalogue_country",
        ),
        Index("ix_catalogue_listing_public", "dataset_scope", "country_code", "publication_status"),
        Index("ix_listing_retailer_location", "dataset_scope", "retailer_location_id"),
        CheckConstraint("source_id NOT LIKE 'osm-%'", name="ck_listing_no_osm_source"),
        CheckConstraint("dataset_scope <> 'preview' OR publication_status <> 'published'", name="ck_preview_listing_staged"),
        ForeignKeyConstraint(
            ["dataset_scope", "retailer_location_id", "retailer_id", "country_code"],
            ["catalogue_retailer_locations.dataset_scope", "catalogue_retailer_locations.id",
             "catalogue_retailer_locations.retailer_id", "catalogue_retailer_locations.country_code"],
            name="fk_listing_retailer_location",
        ),
        CheckConstraint("stock_units >= 0", name="ck_catalogue_stock"),
    )

    variant_id: Mapped[str] = mapped_column(String(64))
    legacy_product_id: Mapped[str | None] = mapped_column(String(64))
    retailer_location_id: Mapped[str | None] = mapped_column(String(64))
    retailer_id: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(64))
    external_id: Mapped[str] = mapped_column(String(200))
    country_code: Mapped[str] = mapped_column(String(2))
    region_id: Mapped[str | None] = mapped_column(String(64))
    locality_id: Mapped[str | None] = mapped_column(String(12))
    coverage_scope: Mapped[str | None] = mapped_column(String(16))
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
        CheckConstraint(
            "currency IN ('BZD','GTQ','HNL','USD','NIO','CRC','PAB','MXN','CAD','EUR') "
            "AND (dataset_scope IN ('live','preview') OR currency = 'CRC')",
            name="ck_catalogue_currency",
        ),
        CheckConstraint(
            "price_amount >= 0 AND mandatory_fee_amount >= 0 AND delivery_fee_amount >= 0",
            name="ck_catalogue_original_amounts",
        ),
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
    price_amount: Mapped[Decimal | None] = mapped_column(Numeric(16, 4))
    mandatory_fee_amount: Mapped[Decimal | None] = mapped_column(Numeric(16, 4))
    delivery_fee_amount: Mapped[Decimal | None] = mapped_column(Numeric(16, 4))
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


class AvailabilityObservation(Scoped, Base):
    __tablename__ = "catalogue_availability_observations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_scope", "listing_id", "source_id"],
            ["catalogue_listings.dataset_scope", "catalogue_listings.id", "catalogue_listings.source_id"],
        ),
        UniqueConstraint("dataset_scope", "listing_id", "observed_at"),
        CheckConstraint("stock_units >= 0", name="ck_catalogue_availability_units"),
        Index("ix_catalogue_availability_date", "dataset_scope", "listing_id", "observed_at"),
    )

    listing_id: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(64))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ingestion_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    availability: Mapped[str] = mapped_column(String(16))
    stock_units: Mapped[int | None] = mapped_column(Integer)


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


class CollectorLease(Base):
    __tablename__ = "catalogue_collector_leases"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner: Mapped[str] = mapped_column(String(36))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class IngestionRun(Base):
    __tablename__ = "catalogue_ingestion_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_id: Mapped[str | None] = mapped_column(String(64))
    operation: Mapped[str] = mapped_column(String(24), server_default="production")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24))
    estimated_credits: Mapped[int]
    reported_credits: Mapped[int | None]
    counts: Mapped[dict] = mapped_column(JSON)
    items: Mapped[list[dict]] = mapped_column(JSON)


class PrototypePage(Base):
    __tablename__ = "catalogue_prototype_pages"
    __table_args__ = (
        ForeignKeyConstraint(["dataset_scope", "source_id"], ["catalogue_sources.dataset_scope", "catalogue_sources.id"]),
        UniqueConstraint("source_id", "url", "kind", name="uq_prototype_source_url_kind"),
        CheckConstraint("dataset_scope = 'preview' AND kind IN ('product','community')", name="ck_prototype_page_scope"),
        Index("ix_prototype_page_work", "kind", "collected_at", "checked_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dataset_scope: Mapped[str] = mapped_column(String(8))
    source_id: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(String(1000))
    kind: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(32))
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    price_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    stock_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    facts: Mapped[dict | None] = mapped_column(JSON)


class CommunityProgram(Scoped, Base):
    __tablename__ = "community_programs"
    __table_args__ = (
        ForeignKeyConstraint(["dataset_scope", "source_id"], ["catalogue_sources.dataset_scope", "catalogue_sources.id"]),
        Index("ix_community_program_country", "dataset_scope", "country", "status"),
        UniqueConstraint("dataset_scope", "id", "country", name="uq_community_program_country"),
    )

    source_id: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(200))
    organization: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(2))
    locality_id: Mapped[str | None] = mapped_column(String(12))
    source_url: Mapped[str] = mapped_column(String(1000))
    contact_url: Mapped[str | None] = mapped_column(String(1000))
    access_type: Mapped[str] = mapped_column(String(16))
    details: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


COUNTRY_CHECK = "country_code IN ('BZ','GT','HN','SV','NI','CR','PA')"
COORDINATE_CHECK = (
    "(latitude IS NULL AND longitude IS NULL) OR "
    "(latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -90 AND 90 "
    "AND longitude BETWEEN -180 AND 180 AND location_source_url IS NOT NULL "
    "AND location_verified_at IS NOT NULL)"
)


class GeographicLocation(Scoped):
    country_code: Mapped[str] = mapped_column(String(2))
    external_location_id: Mapped[str | None] = mapped_column(String(200))
    administrative_area_1: Mapped[str | None] = mapped_column(String(200))
    administrative_area_2: Mapped[str | None] = mapped_column(String(200))
    administrative_area_3: Mapped[str | None] = mapped_column(String(200))
    locality: Mapped[str | None] = mapped_column(String(200))
    locality_id: Mapped[str | None] = mapped_column(String(12))
    neighborhood: Mapped[str | None] = mapped_column(String(200))
    street_address: Mapped[str | None] = mapped_column(String(300))
    postal_code: Mapped[str | None] = mapped_column(String(32))
    formatted_address: Mapped[str | None] = mapped_column(String(500))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    google_place_id: Mapped[str | None] = mapped_column(String(255))
    location_source_url: Mapped[str | None] = mapped_column(String(1000))
    location_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


OSM_IDENTITY = (
    "(osm_type IS NULL AND osm_id IS NULL AND osm_kind IS NULL AND osm_snapshot_at IS NULL AND osm_position IS NULL) OR "
    "(dataset_scope = 'live' AND osm_type IS NOT NULL AND osm_type IN ('node','way','relation') AND osm_id IS NOT NULL "
    "AND osm_id > 0 AND osm_kind IS NOT NULL AND osm_kind IN ('pharmacy','supermarket','convenience','community') "
    "AND osm_snapshot_at IS NOT NULL AND osm_position IS NOT NULL AND osm_position IN ('node','mapped_center'))"
)


class RetailerLocation(GeographicLocation, Base):
    __tablename__ = "catalogue_retailer_locations"
    __table_args__ = (
        ForeignKeyConstraint(["dataset_scope", "retailer_id"], ["catalogue_retailers.dataset_scope", "catalogue_retailers.id"]),
        UniqueConstraint("dataset_scope", "id", "retailer_id", "country_code", name="uq_retailer_location_owner"),
        UniqueConstraint("dataset_scope", "retailer_id", "external_location_id", name="uq_retailer_location_external"),
        UniqueConstraint("dataset_scope", "retailer_id", "google_place_id", name="uq_retailer_location_google"),
        CheckConstraint(COUNTRY_CHECK, name="ck_retailer_location_country"),
        CheckConstraint(COORDINATE_CHECK, name="ck_retailer_location_coordinates"),
        CheckConstraint(OSM_IDENTITY, name="ck_osm_location_identity"),
        UniqueConstraint("dataset_scope", "osm_type", "osm_id", name="uq_osm_location_identity"),
        Index("ix_osm_location_export", "dataset_scope", "country_code", "osm_active", "osm_type", "osm_id"),
        Index("ix_catalogue_retailer_locations_area", "dataset_scope", "country_code", "administrative_area_1", "locality_id"),
    )

    retailer_id: Mapped[str] = mapped_column(String(64))
    branch_name: Mapped[str | None] = mapped_column(String(200))
    osm_type: Mapped[str | None] = mapped_column(String(8))
    osm_id: Mapped[int | None] = mapped_column(BigInteger)
    osm_kind: Mapped[str | None] = mapped_column(String(16))
    osm_position: Mapped[str | None] = mapped_column(String(16))
    osm_snapshot_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    osm_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class DistributionLocation(GeographicLocation, Base):
    __tablename__ = "community_distribution_locations"
    __table_args__ = (
        ForeignKeyConstraint(["dataset_scope", "program_id", "country_code"],
            ["community_programs.dataset_scope", "community_programs.id", "community_programs.country"],
            name="fk_distribution_program_country"),
        UniqueConstraint("dataset_scope", "program_id", "external_location_id", name="uq_distribution_location_external"),
        UniqueConstraint("dataset_scope", "program_id", "google_place_id", name="uq_distribution_location_google"),
        CheckConstraint(COUNTRY_CHECK, name="ck_distribution_location_country"),
        CheckConstraint(COORDINATE_CHECK, name="ck_distribution_location_coordinates"),
        Index("ix_community_distribution_locations_area", "dataset_scope", "country_code", "administrative_area_1", "locality_id"),
    )

    program_id: Mapped[str] = mapped_column(String(64))
    site_name: Mapped[str | None] = mapped_column(String(200))


class OSMGeocodingCache(Base):
    __tablename__ = "osm_geocoding_cache"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    result: Mapped[dict | None] = mapped_column(JSON)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=False)
    __table_args__ = (Index("ix_osm_geocoding_cache_expiry", "expires_at"),)


class PartnershipInquiry(Base):
    __tablename__ = "partnership_inquiries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    name: Mapped[str] = mapped_column(String(100))
    organization: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254))
    country: Mapped[str] = mapped_column(String(2))
    partner_type: Mapped[str] = mapped_column(String(24))
    message: Mapped[str] = mapped_column(String(2000))
    notice_version: Mapped[str] = mapped_column(String(24))
