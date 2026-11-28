from uuid import UUID

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from app.ai.assistant import assist
from app.dependencies import DB, Token
from app.errors import language
from app.models import DemandSignal, utcnow
from app.schemas import (
    Catalog,
    Category,
    ChatRequest,
    ChatResult,
    ConsumerPlan,
    ConsumerPlanCreated,
    ConsumerPlanRequest,
    DemandReceipt,
    DemandRequest,
    Listing,
    Preferences,
    Recommendations,
    Region,
    RegionID,
    SessionCreated,
    SessionRequest,
)
from app.services import demand, plans
from app.services.catalog import records
from app.services.matching import recommend

router = APIRouter()


@router.post("/demo/session", response_model=SessionCreated, status_code=201)
def demo_session(payload: SessionRequest, db: DB):
    return SessionCreated(role=payload.role, token=plans.start_session(db, payload.role))


@router.get("/products", response_model=Catalog)
def products(db: DB, region_id: RegionID | None = None, category: Category | None = None):
    listings = [
        row
        for row in records(db, "listing", Listing)
        if (region_id is None or row.region_id == region_id)
        and (category is None or row.category == category)
    ]
    return Catalog(regions=records(db, "region", Region), listings=listings)


@router.post("/chat", response_model=ChatResult)
async def chat(payload: ChatRequest, request: Request):
    state = request.app.state
    return await assist(state.provider, state.settings, state.ai_limit, payload.message, language(request))


def match(db: DB, preferences: Preferences, request: Request) -> Recommendations:
    return recommend(
        records(db, "listing", Listing),
        preferences,
        utcnow(),
        request.app.state.settings.stale_days,
    )


@router.post("/recommendations", response_model=Recommendations)
def recommendations(payload: Preferences, request: Request, db: DB):
    return match(db, payload, request)


@router.post("/plans", response_model=ConsumerPlanCreated, status_code=201)
def create_plan(payload: ConsumerPlanRequest, request: Request, db: DB, token: Token):
    actor = plans.require_role(db, token, "consumer")

    def snapshot():
        return {
            "preferences": payload.preferences.model_dump(mode="json"),
            "result": match(db, payload.preferences, request).model_dump(mode="json"),
        }

    row, key = plans.save_plan(db, actor, token, "consumer", payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/plans/{plan_id}", response_model=ConsumerPlan)
def get_plan(plan_id: UUID, db: DB, token: Token):
    row = plans.authorized_plan(db, plan_id, token, "consumer")
    receipt = db.scalar(select(DemandSignal.id).where(DemandSignal.plan_id == row.id))
    return {**plans.plan_data(row), "demand_id": receipt}


@router.post("/demand", response_model=DemandReceipt, status_code=201)
def contribute(payload: DemandRequest, db: DB, token: Token):
    row = plans.authorized_plan(db, payload.plan_id, token, "consumer")
    return DemandReceipt(id=demand.contribute(db, row, utcnow()))


@router.delete("/demand/{signal_id}", status_code=204, response_class=Response)
def withdraw(signal_id: UUID, db: DB, token: Token):
    demand.withdraw(db, str(signal_id), token)
    return Response(status_code=204)
