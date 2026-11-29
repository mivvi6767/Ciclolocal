from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Language = Literal["es", "en"]
DiscoveryOutcome = Literal[
    "suitable",
    "no_suitable_option",
    "outside_budget",
    "availability_unknown",
    "limited_coverage",
    "location_unresolved",
    "provider_unavailable",
    "unknown",
]
Role = Literal["consumer", "business"]
RegionID = Literal["sample-santa-cruz", "sample-nicoya", "sample-liberia", "sample-tamarindo"]
Category = Literal[
    "disposable_pad",
    "reusable_pad",
    "tampon",
    "menstrual_cup",
    "menstrual_disc",
    "period_underwear",
    "pantyliner",
    "menstrual_kit",
    "other",
]
CentralCountry = Literal["BZ", "GT", "HN", "SV", "NI", "CR", "PA"]
BudgetCurrency = Literal["BZD", "GTQ", "HNL", "USD", "NIO", "CRC", "PAB", "MXN", "CAD", "EUR"]
Categories = Annotated[list[Category], Field(min_length=1, max_length=9)]
RadiusKm = Annotated[int, Field(strict=True, ge=1, le=500)]
LocalityID = Annotated[str, Field(pattern=r"^[0-9]{1,12}$")]
AccessType = Literal["retail", "subsidized", "donated"]
UnitKind = Literal["pad", "tampon", "cup", "disc", "garment", "liner", "kit", "other"]
Availability = Literal["in_stock", "out_of_stock", "unknown"]
PriceStatus = Literal["current", "stale", "unverified", "unknown", "conditional", "expired"]
PriceType = Literal["regular", "promo", "subsidized", "donated", "unknown"]
Preference = Literal["disposable", "reusable", "either", "unsure"]
Care = Literal["yes", "no", "unknown"]
Absorbency = Literal["light", "moderate", "heavy"]
Size = Literal["regular", "long"]
ProductQuantity = Annotated[int, Field(ge=1, le=1000, strict=True)]
Budget = Annotated[int, Field(ge=0, le=100_000_000, strict=True)]
Period = Annotated[str, Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$")]
MaterialRole = Literal["absorbent_core", "skin_contact", "barrier"]
Unit = Literal["g", "kg", "cm2", "m2"]
Amount = Annotated[Decimal, Field(gt=0, le=1_000_000, max_digits=12, decimal_places=4)]
Money = Annotated[Decimal, Field(ge=0, le=100_000_000, max_digits=12, decimal_places=4)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Sample(Contract):
    is_sample: Literal[True] = True


class ScopedResult(Contract):
    is_sample: bool = True
    dataset_scope: Literal["demo", "live"] = "demo"
    is_prototype: bool = False


class LocalText(Contract):
    es: str
    en: str


class Region(Sample):
    id: RegionID
    name: str


class GeographicAddress(Contract):
    administrative_area_1: str | None = Field(None, max_length=200)
    administrative_area_2: str | None = Field(None, max_length=200)
    administrative_area_3: str | None = Field(None, max_length=200)
    locality: str | None = Field(None, max_length=200)
    locality_id: LocalityID | None = None
    neighborhood: str | None = Field(None, max_length=200)
    street_address: str | None = Field(None, max_length=300)
    postal_code: str | None = Field(None, max_length=32)
    formatted_address: str | None = Field(None, max_length=500)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    location_source_url: str | None = Field(None, max_length=1000)
    location_verified_at: datetime | None = None


class RetailerBranch(GeographicAddress):
    id: str
    country_code: CentralCountry
    retailer_id: str
    retailer_name: str
    branch_name: str | None = None
    distance_km: float | None = None


class CommunitySite(GeographicAddress):
    id: str
    country_code: CentralCountry
    site_name: str | None = None
    distance_km: float | None = None


class Listing(ScopedResult):
    id: str
    requires_review: bool = False
    commercial_reuse_status: Literal["unreviewed", "verified", "restricted"] | None = None
    published_online_availability: Availability | None = None
    published_online_orderable: bool | None = None
    product_id: str
    canonical_product_id: str | None = None
    canonical_variant_id: str | None = None
    name: LocalText
    category: Category
    region_id: RegionID | None
    location: LocalText
    price_crc: Budget | None
    currency: BudgetCurrency | None = "CRC"
    price_amount: Money | None = None
    unit_price_amount: Decimal | None = None
    mandatory_fee_amount: Money | None = None
    delivery_fee_amount: Money | None = None
    country_code: CentralCountry | None = None
    locality_id: LocalityID | None = None
    coverage_scope: Literal["branch", "locality", "chain", "online", "unknown"] | None = None
    retailer_location_id: str | None = None
    retailer_location: RetailerBranch | None = None
    distance_km: float | None = None
    pack_quantity: ProductQuantity | None
    stock_units: Annotated[int, Field(ge=0)] | None
    access_type: AccessType
    absorbency: Absorbency | None
    size: Size | None
    delivery: bool | None
    verified_at: datetime | None
    source: str
    variant_id: str | None = None
    retailer_name: str | None = None
    store_reference: str | None = None
    brand: str | None = None
    variant_label: str | None = None
    reusable: bool | None = None
    unit_kind: UnitKind | None = None
    unit_price_crc: Decimal | None = None
    availability: Availability = "unknown"
    stock_observation_status: Literal["current", "stale", "unverified"] | None = None
    price_status: PriceStatus | None = None
    observation_id: str | None = None
    price_observed_at: datetime | None = None
    availability_observed_at: datetime | None = None
    price_type: PriceType | None = None
    promotion_expires_at: datetime | None = None
    conditions: list[str] = Field(default_factory=list)
    access_conditions: str | None = None
    pickup_notes: str | None = None
    pickup_available: bool | None = None
    source_label: str | None = None
    source_url: str | None = None
    tax_included: bool | None = None
    shipping_included: bool | None = None
    mandatory_fee_crc: Budget | None = None
    delivery_fee_crc: Budget | None = None


class ProductVariantGroup(Contract):
    id: str
    label: str | None = None
    pack_quantity: ProductQuantity | None = None
    offers: list[Listing]


class ProductGroup(Contract):
    id: str
    representative: Listing
    variants: list[ProductVariantGroup]


class OfferPriceObservation(Contract):
    observed_at: datetime | None
    amount: Money | None
    currency: BudgetCurrency
    price_type: PriceType
    superseded: bool = False


class AccessArea(Contract):
    country: CentralCountry
    locality_id: LocalityID | None = None
    query: Annotated[str, Field(max_length=100)] | None = None
    radius_km: RadiusKm | None = None

    @model_validator(mode="after")
    def validate_locality(self):
        if self.locality_id and self.query and self.query.strip():
            raise ValueError("Provide a locality ID or a query")
        if self.radius_km and not (self.locality_id or (self.query and self.query.strip())):
            raise ValueError("Provide a locality for the radius")
        return self


class PublicLocality(Contract):
    id: LocalityID
    name: str
    division: str
    country: CentralCountry


class LocalitySearch(Contract):
    country: CentralCountry
    query: str = Field(min_length=1, max_length=100)


class LocalityReverse(Contract):
    country: CentralCountry
    latitude: Annotated[float, Field(ge=-90, le=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]


class SearchCoverage(Contract):
    status: Literal["resolved", "country", "unverified", "ambiguous"]
    country: CentralCountry
    locality: PublicLocality | None = None
    radius_km: RadiusKm | None = None
    sample_regions: list[RegionID] = Field(default_factory=list)
    anchor_region: RegionID | None = None
    distance_available: bool | None = None
    location_provider: Literal["osm"] | None = None


class BudgetInput(Contract):
    amount: Annotated[Decimal, Field(ge=0, le=100_000_000, max_digits=12, decimal_places=2)]
    currency: BudgetCurrency


class BudgetEstimate(BudgetInput):
    amount_crc: Decimal
    reference_date: str | None = None
    source_url: str | None = None


class DisplayPrice(Contract):
    currency: BudgetCurrency
    rate_from_crc: Decimal | None
    reference_date: str | None = None
    source_url: str | None = None


class Preferences(Contract):
    region_id: RegionID | None = None
    product_preference: Preference = "unsure"
    budget_crc: Budget | None = None
    quantity: ProductQuantity | None = None
    care_access: Care = "unknown"
    absorbency: Absorbency | None = None
    size: Size | None = None
    pickup: Literal["local", "nearby", "delivery_only"] = "local"
    category: Category | None = None
    categories: Categories | None = None
    reusability: Literal["disposable", "reusable"] | None = None
    free_only: Literal[True] | None = None
    display_currency: BudgetCurrency | None = None
    access_area: AccessArea | None = None
    budget_input: BudgetInput | None = None
    cost_basis: Literal["one_pack"] | None = None
    discovery_channel: Literal["assistant"] | None = None

    @model_validator(mode="after")
    def validate_input(self):
        if self.region_id is None and self.access_area is None:
            raise ValueError("Provide a sample region or an access area")
        if self.budget_crc is not None and self.budget_input is not None:
            raise ValueError("Provide one budget")
        if self.cost_basis and self.quantity is not None:
            raise ValueError("Choose one-pack comparison or a requested quantity")
        if self.category is not None and self.categories is not None:
            raise ValueError("Provide a category or categories")
        if self.free_only and (self.budget_crc or (self.budget_input and self.budget_input.amount)):
            raise ValueError("Free options require a zero or omitted budget")
        if self.categories is not None:
            self.categories = sorted(set(self.categories))
        return self


class ProductOption(ScopedResult):
    listing: Listing
    packs_required: int | None
    total_crc: int | None
    stock_status: Literal["available", "insufficient", "unknown", "outdated"]
    reasons: list[str]
    pack_subtotal_crc: int | None = None
    total_amount: Decimal | None = None
    pack_subtotal_amount: Decimal | None = None


class RecommendedProduct(Contract):
    product: ProductGroup
    priority: Literal["matches", "verify_first", "over_budget", "community"]
    options: list[ProductOption]


class Recommendations(ScopedResult):
    products: list[RecommendedProduct] = Field(default_factory=list)
    matches: list[ProductOption]
    over_budget: list[ProductOption]
    verify_first: list[ProductOption]
    community: list[ProductOption]
    alternatives: list[Category]
    outcome: Literal["matched", "unmatched", "uncertain"]
    discovery_outcome: DiscoveryOutcome | None = None
    coverage: SearchCoverage | None = None
    budget_estimate: BudgetEstimate | None = None
    budget_conversion_unavailable: bool = False
    display_price: DisplayPrice | None = None
    free_only: bool = False
    cost_basis: Literal["one_pack"] | None = None


class ConsumerPlanRequest(Contract):
    client_request_id: UUID
    preferences: Preferences


class ConsumerPlan(ScopedResult):
    id: UUID
    created_at: datetime
    preferences: Preferences
    result: Recommendations
    demand_id: UUID | None = None
    snapshot_stale: bool = False


class ConsumerPlanCreated(ConsumerPlan):
    token: str


class SessionRequest(Contract):
    role: Role


class SessionCreated(ScopedResult):
    role: Role
    token: str


class DemandRequest(Contract):
    plan_id: UUID
    consent: Literal[True]

    @field_validator("consent", mode="before")
    @classmethod
    def require_explicit_consent(cls, consent):
        if consent is not True:
            raise ValueError("Explicit consent is required")
        return consent


class DemandReceipt(Sample):
    id: UUID


DemandCategory = Literal[
    "disposable_pad",
    "reusable_pad",
    "tampon",
    "menstrual_cup",
    "menstrual_disc",
    "period_underwear",
    "pantyliner",
    "menstrual_kit",
    "other",
    "either",
    "unsure",
]


class DemandBucket(Sample):
    region_id: RegionID
    category: DemandCategory
    period: Period
    status: Literal["reported", "suppressed"]
    requests: int | None = None
    matched: int | None = None
    unmatched: int | None = None
    known_outcomes: int | None = None


class CatalogueCoverage(Sample):
    listing_count: int
    priced_count: int
    current_price_count: int


class DemandReport(Sample):
    period: Period
    periods: list[Period]
    start_date: str
    end_date: str
    minimum_cohort: int
    coverage: Literal["synthetic_baseline", "published_sample", "none"]
    groups: list[DemandBucket]
    catalogue_coverage: CatalogueCoverage | None = None


class Supplier(Sample):
    id: str
    name: str
    region_id: RegionID
    source: str


class Material(Sample):
    id: str
    supplier_id: str
    name: LocalText
    composition: str | None
    role: MaterialRole | None
    origin: Literal["new", "pre_consumer_surplus", "recycled", "unknown"]
    review_status: Literal["eligible", "pending", "rejected"]
    quantity: Amount | None
    unit: Unit | None
    unit_price_crc: Money | None
    transport_crc: Money | None
    handling_crc: Money | None
    screening_crc: Money | None
    verified_at: datetime | None
    source: str | None


class Opportunity(Contract):
    region_id: RegionID
    category: Category
    period: Period
    production_quantity: ProductQuantity


class SourcingRequest(Contract):
    opportunity: Opportunity
    material_role: MaterialRole
    quantity: Amount
    unit: Unit
    budget_crc: Budget | None = None


class MaterialOption(Sample):
    lot: Material
    supplier: Supplier
    quantity: Decimal | None
    unit: Unit
    unit_price_crc: Decimal | None
    material_cost_crc: Decimal | None
    estimated_cost_crc: Decimal | None
    status: Literal["eligible", "verify_first", "excluded"]
    budget_status: Literal["within", "over", "unknown"]
    reasons: list[str]


class SourcingResult(Sample):
    eligible: list[MaterialOption]
    verify_first: list[MaterialOption]
    excluded: list[MaterialOption]


class ProductionPlanRequest(SourcingRequest):
    client_request_id: UUID
    lot_ids: list[str] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def unique_lots(self):
        if len(set(self.lot_ids)) != len(self.lot_ids):
            raise ValueError("Duplicate lot IDs")
        return self


class ProductionPlan(Sample):
    id: UUID
    created_at: datetime
    request: SourcingRequest
    lot_ids: list[str]
    lots: list[MaterialOption]
    estimated_cost_crc: Decimal | None


class ProductionPlanCreated(ProductionPlan):
    token: str


class Catalog(ScopedResult):
    products: list[ProductGroup] = Field(default_factory=list)
    regions: list[Region]
    listings: list[Listing]
    next_cursor: str | None = None
    coverage: SearchCoverage | None = None
    budget_estimate: BudgetEstimate | None = None
    budget_conversion_unavailable: bool = False
    display_price: DisplayPrice | None = None


class ChatRequest(Contract):
    message: str = Field(min_length=1, max_length=600)


class Extraction(Contract):
    product_preference: Preference | None
    budget_crc: Budget | None
    region_id: RegionID | None
    care_access: Care | None
    quantity: ProductQuantity | None
    clarifying_question: Literal["region", "budget", "quantity", "preference", "care"] | None


class ChatResult(Sample):
    status: Literal["extracted", "manual"]
    preferences: Extraction | None = None
    message: str
