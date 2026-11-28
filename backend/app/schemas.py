from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Language = Literal["es", "en"]
Role = Literal["consumer", "business"]
RegionID = Literal["sample-santa-cruz", "sample-nicoya", "sample-liberia"]
Category = Literal["disposable_pad", "reusable_pad", "other"]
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


class LocalText(Contract):
    es: str
    en: str


class Region(Sample):
    id: RegionID
    name: str


class Listing(Sample):
    id: str
    product_id: str
    name: LocalText
    category: Category
    region_id: RegionID
    location: LocalText
    price_crc: Budget | None
    pack_quantity: ProductQuantity | None
    stock_units: Annotated[int, Field(ge=0)] | None
    access_type: Literal["retail", "subsidized", "donated"]
    absorbency: Absorbency | None
    size: Size | None
    delivery: bool | None
    verified_at: datetime | None
    source: str


class Preferences(Contract):
    region_id: RegionID
    product_preference: Preference = "unsure"
    budget_crc: Budget | None = None
    quantity: ProductQuantity | None = None
    care_access: Care = "unknown"
    absorbency: Absorbency | None = None
    size: Size | None = None
    pickup: Literal["local", "nearby", "delivery_only"] = "local"


class ProductOption(Sample):
    listing: Listing
    packs_required: int | None
    total_crc: int | None
    stock_status: Literal["available", "insufficient", "unknown", "outdated"]
    reasons: list[str]


class Recommendations(Sample):
    matches: list[ProductOption]
    over_budget: list[ProductOption]
    verify_first: list[ProductOption]
    community: list[ProductOption]
    alternatives: list[Category]
    outcome: Literal["matched", "unmatched", "uncertain"]


class ConsumerPlanRequest(Contract):
    client_request_id: UUID
    preferences: Preferences


class ConsumerPlan(Sample):
    id: UUID
    created_at: datetime
    preferences: Preferences
    result: Recommendations
    demand_id: UUID | None = None


class ConsumerPlanCreated(ConsumerPlan):
    token: str


class SessionRequest(Contract):
    role: Role


class SessionCreated(Sample):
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


DemandCategory = Literal["disposable_pad", "reusable_pad", "other", "either", "unsure"]


class DemandBucket(Sample):
    region_id: RegionID
    category: DemandCategory
    period: Period
    status: Literal["reported", "suppressed"]
    requests: int | None = None
    matched: int | None = None
    unmatched: int | None = None
    known_outcomes: int | None = None


class DemandReport(Sample):
    period: Period
    periods: list[Period]
    start_date: str
    end_date: str
    minimum_cohort: int
    coverage: Literal["synthetic_baseline", "published_sample", "none"]
    groups: list[DemandBucket]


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


class Catalog(Sample):
    regions: list[Region]
    listings: list[Listing]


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
