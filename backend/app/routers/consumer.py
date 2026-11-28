from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.ai.assistant import assist
from app.ai.education import GuideRequest, GuideResponse, answer
from app.catalogue.query import ProductQuery, demo_listings, page
from app.dependencies import DB, Token
from app.errors import ApiError, language
from app.models import utcnow
from app.schemas import (
    BudgetInput,
    Catalog,
    ChatRequest,
    ChatResult,
    ConsumerPlan,
    ConsumerPlanCreated,
    ConsumerPlanRequest,
    DemandReceipt,
    DemandRequest,
    LocalityReverse,
    LocalitySearch,
    Preferences,
    PublicLocality,
    Recommendations,
    Region,
    SearchCoverage,
    SessionCreated,
    SessionRequest,
)
from app.services import demand, discovery, plans
from app.services.catalog import age_status, records
from app.services.matching import recommend, snapshot_stale
from app.services.search_evidence import classify

router = APIRouter()


@router.post("/demo/session", response_model=SessionCreated, status_code=201)
def demo_session(payload: SessionRequest, db: DB):
    return SessionCreated(role=payload.role, token=plans.start_session(db, payload.role))


@router.get("/products", response_model=Catalog)
def products(request: Request, db: DB, query: Annotated[ProductQuery, Query()]):
    coverage = discovery.resolve(query.access_area(), request.app.state.location_provider)
    sample_regions = None
    if coverage and (coverage.country != "CR" or coverage.status != "country"):
        sample_regions = coverage.sample_regions
    estimate = discovery.estimate(
        BudgetInput(amount=query.budget_amount, currency=query.budget_currency)
        if query.budget_amount is not None
        else None
    )
    listings, cursor = page(
        demo_listings(
            db,
            utcnow(),
            request.app.state.settings.stale_days,
            query,
            sample_regions=sample_regions,
            estimated_ceiling=estimate.amount_crc if estimate else None,
        ),
        query,
    )
    return Catalog(
        regions=records(db, "region", Region),
        listings=listings,
        next_cursor=cursor,
        coverage=coverage,
        budget_estimate=estimate,
        budget_conversion_unavailable=query.budget_amount is not None and estimate is None,
        display_price=discovery.display_price(query.display_currency),
    )


@router.post("/localities/search", response_model=list[PublicLocality])
def search_localities(payload: LocalitySearch, request: Request):
    return request.app.state.location_provider.autocomplete(payload.country, payload.query)


@router.post("/localities/reverse", response_model=PublicLocality | None)
def reverse_locality(payload: LocalityReverse, request: Request):
    return request.app.state.location_provider.reverse(payload.country, payload.latitude, payload.longitude)


@router.post("/chat", response_model=ChatResult)
async def chat(payload: ChatRequest, request: Request):
    state = request.app.state
    return await assist(state.provider, state.settings, state.ai_limit, payload.message, language(request))


@router.post("/guide", response_model=GuideResponse)
async def guide(payload: GuideRequest, request: Request):
    state = request.app.state
    return await answer(
        payload, language(request), state.provider, state.ai_limit, state.settings.ai_timeout_seconds
    )


def match(
    db: DB, preferences: Preferences, request: Request, coverage: SearchCoverage | None
) -> Recommendations:
    now = utcnow()
    stale_days = request.app.state.settings.stale_days
    listings = demo_listings(
        db, now, stale_days, sample_regions=coverage.sample_regions if coverage else None
    )
    result = recommend(
        listings,
        preferences,
        now,
        stale_days,
        coverage,
        discovery.estimate(preferences.budget_input),
        discovery.display_price(preferences.display_currency),
    )
    result.discovery_outcome = classify(result)
    return result


@router.post("/recommendations", response_model=Recommendations)
def recommendations(payload: Preferences, request: Request, db: DB):
    return match(
        db, payload, request, discovery.resolve(payload.access_area, request.app.state.location_provider)
    )


@router.post("/plans", response_model=ConsumerPlanCreated, status_code=201)
def create_plan(payload: ConsumerPlanRequest, request: Request, db: DB, token: Token):
    actor = plans.require_role(db, token, "consumer")
    coverage = discovery.resolve(payload.preferences.access_area, request.app.state.location_provider)
    preferences = payload.preferences
    if coverage:
        if coverage.status in ("unverified", "ambiguous"):
            raise ApiError("invalid_input", 422)
        preferences = preferences.model_copy(update={"access_area": discovery.stored_area(coverage)})
        payload = payload.model_copy(update={"preferences": preferences})

    def snapshot():
        return {
            "preferences": preferences.model_dump(mode="json"),
            "result": match(db, preferences, request, coverage).model_dump(mode="json"),
        }

    row, key = plans.save_plan(db, actor, token, "consumer", payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/plans/{plan_id}", response_model=ConsumerPlan)
def get_plan(plan_id: UUID, request: Request, db: DB, token: Token):
    row = plans.authorized_plan(db, plan_id, token, "consumer")
    receipt = demand.receipt_for_plan(db, row)
    data = plans.plan_data(row)
    now = utcnow()
    stale_days = request.app.state.settings.stale_days
    stale = age_status(data["created_at"], now, stale_days) == "outdated" or snapshot_stale(
        Recommendations.model_validate(data["result"]),
        now,
        stale_days,
    )
    return {**data, "demand_id": receipt, "snapshot_stale": stale}


@router.post("/demand", response_model=DemandReceipt, status_code=201)
def contribute(payload: DemandRequest, db: DB, token: Token):
    row = plans.authorized_plan(db, payload.plan_id, token, "consumer")
    return DemandReceipt(id=demand.contribute(db, row, utcnow()))


@router.delete("/demand/{signal_id}", status_code=204, response_class=Response)
def withdraw(signal_id: UUID, db: DB, token: Token):
    demand.withdraw(db, str(signal_id), token)
    return Response(status_code=204)
