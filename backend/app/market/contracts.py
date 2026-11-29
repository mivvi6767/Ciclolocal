from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, model_validator

from app.schemas import (
    BudgetCurrency,
    Category,
    CentralCountry,
    Contract,
    DemandCategory,
    DiscoveryOutcome,
    LocalText,
    Period,
)

from .research import MarketResearch

Mode = Literal["demo", "live"]
RegionCode = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]
BudgetBand = Literal["free", "low", "medium", "high"]
Count = Annotated[int, Field(ge=0)]
GeographyLevel = Literal["country", "administrative_area_1", "locality"]
PublicCount = Annotated[int, Field(ge=10)]


class MarketFilter(Contract):
    mode: Mode = "demo"
    country: CentralCountry = "CR"
    region: RegionCode | None = None
    administrative_area_1: str | None = Field(None, min_length=1, max_length=200)
    geography_level: GeographyLevel = "locality"
    category: DemandCategory | None = None
    start: Period | None = None
    end: Period | None = None

    @model_validator(mode="after")
    def validate_range(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("Start month must precede end month")
        return self


class MarketRegion(Contract):
    id: RegionCode
    name: str
    administrative_area_1: str | None = Field(None, max_length=200)


class MapFrame(Contract):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    zoom: int = Field(ge=1, le=18)


class BudgetCount(Contract):
    currency: BudgetCurrency
    band: BudgetBand
    requests: PublicCount
    minimum: Decimal | None = None
    maximum_exclusive: Decimal | None = None


class PublicCohort(Contract):
    country: CentralCountry
    region: MarketRegion
    category: DemandCategory
    period: Period
    requests: PublicCount
    outcomes: dict[DiscoveryOutcome, Count] | None = None
    budgets: list[BudgetCount] = Field(default_factory=list)
    basis: Literal["fictional_baseline", "sealed_demo", "sealed_live"]

    @model_validator(mode="after")
    def released_partition(self):
        if self.outcomes is not None and (
            sum(self.outcomes.values()) != self.requests
            or any(0 < count < 10 for count in self.outcomes.values())
        ):
            raise ValueError("Outcome partition would disclose a small group")
        omitted = self.requests - sum(item.requests for item in self.budgets)
        if omitted < 0 or 0 < omitted < 10:
            raise ValueError("Budget partition would disclose a small group")
        if len({(item.currency, item.band) for item in self.budgets}) != len(self.budgets):
            raise ValueError("Duplicate budget bands")
        return self


class SupplyEvidence(Contract):
    id: str
    name: LocalText
    country: CentralCountry
    region: MarketRegion | None = None
    category: Category | None = None
    kind: Literal["retailer", "listing", "community"]
    retailer: str | None = None
    site_reference: str | None = None
    retailer_location_id: str | None = None
    product_id: str | None = None
    variant_id: str | None = None
    variant_label: str | None = None
    administrative_area_1: str | None = Field(None, max_length=200)
    scope: Literal["branch", "chain", "area", "unknown"] = "unknown"
    price: Annotated[Decimal, Field(ge=0)] | None = None
    currency: BudgetCurrency | None = None
    unit: Literal["pack"] | None = None
    pack_quantity: Annotated[int, Field(ge=1)] | None = None
    unit_kind: str | None = None
    price_status: Literal["current", "stale", "unverified", "unknown", "conditional", "expired"] | None = None
    stock: Literal["confirmed", "outdated", "unknown"] = "unknown"
    availability: Literal["in_stock", "out_of_stock"] | None = None
    stock_units: Count | None = None
    access: Literal["retail", "donated", "subsidized"] | None = None
    observed_at: date | None = None
    stock_observed_at: date | None = None
    source: str
    source_url: HttpUrl | None = None
    is_sample: bool
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    position_approximate: bool = False
    address: str | None = Field(None, min_length=1, max_length=500)
    location_source_url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_scope(self):
        if self.price is not None and (self.currency is None or self.unit is None or self.kind == "retailer"):
            raise ValueError("Price observations require a currency and a unit")
        if self.stock == "confirmed" and (
            self.scope != "branch" or self.stock_observed_at is None or self.kind != "listing"
        ):
            raise ValueError("Confirmed inventory requires a dated branch-level listing")
        if (self.stock_units is not None or self.availability is not None) and self.stock != "confirmed":
            raise ValueError("Availability and quantities require verified inventory")
        if not self.is_sample and (self.source_url is None or self.observed_at is None):
            raise ValueError("Live evidence requires an observation date and source URL")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Map coordinates must be provided together")
        if self.position_approximate and (not self.is_sample or self.latitude is None):
            raise ValueError("Illustrative positions require sample coordinates")
        if not self.is_sample and self.latitude is not None and (
            self.scope != "branch" or not self.retailer_location_id or not self.location_source_url
        ):
            raise ValueError("Live map positions require an independently sourced branch")
        return self


class LiveMarketSnapshot(Contract):
    publication_approved: Literal[True] | None = None
    reviewed_on: date | None = None
    cohorts: list[PublicCohort] = Field(default_factory=list, max_length=5000)
    supply: list[SupplyEvidence] = Field(default_factory=list, max_length=5000)

    @model_validator(mode="after")
    def verify_live(self):
        if (self.cohorts or self.supply) and (not self.publication_approved or not self.reviewed_on):
            raise ValueError("Live evidence requires recorded publication approval")
        if any(cell.basis != "sealed_live" for cell in self.cohorts) or any(
            row.is_sample for row in self.supply
        ):
            raise ValueError("Fictional records cannot enter live reporting")
        unique = {(cell.country, cell.region.id, cell.category, cell.period) for cell in self.cohorts}
        if len(unique) != len(self.cohorts) or len({row.id for row in self.supply}) != len(self.supply):
            raise ValueError("The live snapshot contains duplicate cells or observations")
        return self


class MetricGroup(Contract):
    id: str
    label: str
    requests: int
    suitable: int | None = None
    without_suitable: int | None = None


class MarketMetrics(Contract):
    requests: int | None
    suitable: int | None
    without_suitable: int | None
    match_rate: float | None
    known_outcomes: int | None = None
    unmatched_rate: float | None = None
    listings: int | None
    retailer_locations: int | None
    verified_stock_listings: int | None
    participating_localities: int | None
    distinct_products: Count | None = None
    retailers: Count | None = None
    current_prices: Count | None = None
    dated_prices: Count | None = None


class MarketPriceRange(Contract):
    category: Category
    currency: BudgetCurrency
    pack_quantity: int
    unit_kind: str
    minimum: Decimal
    maximum: Decimal
    observations: int


class ObservedPrice(Contract):
    listing_id: str
    retailer: str
    price: Decimal
    unit_price: Decimal | None = None
    date: date
    source_url: HttpUrl | None = None


class ComparablePrices(Contract):
    id: str
    product: LocalText
    variant_label: str | None = None
    currency: BudgetCurrency
    pack_quantity: int
    unit_kind: str
    minimum: Decimal | None = None
    median: Decimal | None = None
    maximum: Decimal | None = None
    median_unit_price: Decimal | None = None
    current_offers: list[ObservedPrice]
    history: list[ObservedPrice]


class RetailerAssortment(Contract):
    retailer: str
    products: Count | None = None
    listings: Count
    categories: list[Category]


class AffordabilityGap(Contract):
    region: MarketRegion
    category: Category
    budget: BudgetCount
    lowest_pack_price: Decimal
    observed_offers: Count


class MarketOpportunity(Contract):
    id: str
    region: MarketRegion
    country: CentralCountry
    category: DemandCategory
    start: Period
    end: Period
    requests: int
    without_suitable: int | None
    outside_budget: int | None
    observed_listings: int | None
    basis: Literal["recorded_gap", "coverage_review"]
    sources: list[SupplyEvidence]
    action: Literal["coverage", "affordability", "distribution", "sourcing"] | None = None


class GeographicCoverage(Contract):
    id: str
    name: str
    requests: PublicCount | None = None
    observed_listings: Count | None = None
    retailer_locations: Count | None = None
    unmatched: Count | None = None
    outside_budget: Count | None = None
    assistance: Count | None = None
    latitude: float | None = None
    longitude: float | None = None


class MarketOverview(Contract):
    filters: MarketFilter
    minimum_cohort: int
    reporting_months: list[Period]
    regions: list[MarketRegion]
    release_bases: list[Literal["fictional_baseline", "sealed_demo", "sealed_live"]]
    metrics: MarketMetrics
    outcomes: dict[DiscoveryOutcome, int] | None
    trends: list[MetricGroup]
    categories: list[MetricGroup]
    geography: list[MetricGroup]
    geographic_coverage: list[GeographicCoverage] = Field(default_factory=list)
    administrative_areas: list[str] = Field(default_factory=list)
    budgets: list[BudgetCount]
    prices: list[MarketPriceRange]
    supply: list[SupplyEvidence]
    supply_limited: bool
    opportunities: list[MarketOpportunity]
    median_budget_bands: list[BudgetCount] = Field(default_factory=list)
    comparable_prices: list[ComparablePrices] = Field(default_factory=list)
    assortment: list[RetailerAssortment] = Field(default_factory=list)
    mapped_retailers: Count | None = None
    affordability_gaps: list[AffordabilityGap] = Field(default_factory=list)
    research: list[MarketResearch] = Field(default_factory=list)
    research_preview: bool = False
    supply_outside_period: Count = 0
    current_month: Period | None = None
    map_frame: MapFrame | None = None


class MarketQuestion(Contract):
    filters: MarketFilter
    question: Annotated[str, Field(min_length=1, max_length=500)]
    assist: bool = True


class MarketDemandEvidence(Contract):
    category: DemandCategory
    requests: PublicCount


class MarketAIUsage(Contract):
    model: str | None = Field(None, max_length=120)
    input_tokens: Count | None = None
    output_tokens: Count | None = None
    total_tokens: Count | None = None
    completion_id: str | None = Field(None, max_length=200)


class MarketAnswer(Contract):
    text: str
    basis: str
    next_action: str
    source_ids: list[str]
    sources: list[SupplyEvidence]
    mode: Literal["reviewed", "assisted"]
    ai_status: Literal["ready", "assisted", "unavailable", "no_evidence", "needs_clarification"] = "unavailable"
    research_sources: list[MarketResearch] = Field(default_factory=list)
    demand_sources: list[MarketDemandEvidence] = Field(default_factory=list)
    related_text: str | None = None
    ai_usage: MarketAIUsage | None = None
    filters: MarketFilter | None = None


ReportPurpose = Literal["opportunity", "distribution", "overview", "category", "affordability", "pricing"]


class MarketReportRequest(Contract):
    client_request_id: UUID
    filters: MarketFilter
    purpose: ReportPurpose = "overview"
    opportunity_id: Annotated[str, Field(min_length=1, max_length=120)] | None = None

    @model_validator(mode="after")
    def validate_opportunity(self):
        if self.purpose in {"opportunity", "distribution"} and not self.opportunity_id:
            raise ValueError("Choose an opportunity")
        if self.purpose == "category" and not self.filters.category:
            raise ValueError("Choose a product category")
        return self


class MarketReportSummary(Contract):
    id: UUID
    created_at: datetime
    purpose: ReportPurpose
    filters: MarketFilter
    opportunity_id: str | None = None


class MarketSavedReport(MarketReportSummary):
    snapshot: MarketOverview


class MarketReportCreated(MarketSavedReport):
    token: str
