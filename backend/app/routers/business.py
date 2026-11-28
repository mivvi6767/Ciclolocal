from uuid import UUID

from fastapi import APIRouter, Request

from app.catalogue.query import catalogue_listings
from app.dependencies import DB, Token
from app.models import utcnow
from app.schemas import (
    CatalogueCoverage,
    DemandReport,
    Material,
    MaterialRole,
    Period,
    ProductionPlan,
    ProductionPlanCreated,
    ProductionPlanRequest,
    RegionID,
    SourcingRequest,
    SourcingResult,
    Supplier,
)
from app.services import demand, plans, sourcing
from app.services.catalog import records

router = APIRouter()


@router.get("/analytics/demand", response_model=DemandReport)
def analytics(request: Request, db: DB, token: Token, period: Period | None = None):
    plans.require_role(db, token, "business")
    now = utcnow()
    catalogue = catalogue_listings(db, now, request.app.state.settings.stale_days)
    result = demand.report(db, period, now)
    result.catalogue_coverage = CatalogueCoverage(
        listing_count=len(catalogue),
        priced_count=sum(row.price_crc is not None for row in catalogue),
        current_price_count=sum(row.price_status == "current" for row in catalogue),
    )
    return result


@router.get("/materials", response_model=list[Material])
def materials(db: DB, token: Token, role: MaterialRole | None = None):
    plans.require_role(db, token, "business")
    return [lot for lot in records(db, "lot", Material) if role is None or lot.role == role]


@router.get("/suppliers", response_model=list[Supplier])
def suppliers(db: DB, token: Token, region_id: RegionID | None = None):
    plans.require_role(db, token, "business")
    return [
        row for row in records(db, "supplier", Supplier) if region_id is None or row.region_id == region_id
    ]


def comparison(db: DB, payload: SourcingRequest, request: Request, now):
    demand.ensure_opportunity(db, payload.opportunity, now)
    return sourcing.compare(
        records(db, "lot", Material),
        records(db, "supplier", Supplier),
        payload,
        now,
        request.app.state.settings.stale_days,
    )


@router.post("/sourcing", response_model=SourcingResult)
def source(payload: SourcingRequest, request: Request, db: DB, token: Token):
    plans.require_role(db, token, "business")
    return comparison(db, payload, request, utcnow())


@router.post("/production-plans", response_model=ProductionPlanCreated, status_code=201)
def create_plan(payload: ProductionPlanRequest, request: Request, db: DB, token: Token):
    actor = plans.require_role(db, token, "business")
    sourcing_request = SourcingRequest.model_validate(
        payload.model_dump(exclude={"client_request_id", "lot_ids"})
    )

    def snapshot():
        now = utcnow()
        options = comparison(db, sourcing_request, request, now)
        selected, total = sourcing.select_options(
            options,
            payload.lot_ids,
            sourcing_request,
            now,
            request.app.state.settings.stale_days,
        )
        return {
            "request": sourcing_request.model_dump(mode="json"),
            "lot_ids": payload.lot_ids,
            "lots": [option.model_dump(mode="json") for option in selected],
            "estimated_cost_crc": str(total) if total is not None else None,
        }

    row, key = plans.save_plan(db, actor, token, "business", payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/production-plans/{plan_id}", response_model=ProductionPlan)
def get_plan(plan_id: UUID, db: DB, token: Token):
    return plans.plan_data(plans.authorized_plan(db, plan_id, token, "business"))
