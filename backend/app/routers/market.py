import hmac
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request
from sqlalchemy import select

from app.dependencies import DB, Token
from app.errors import ApiError, language
from app.market import assistant, service
from app.market.contracts import (
    MarketAnswer,
    MarketFilter,
    MarketOverview,
    MarketQuestion,
    MarketReportCreated,
    MarketReportRequest,
    MarketReportSummary,
    MarketSavedReport,
)
from app.models import DemoSession, SavedPlan, utcnow
from app.services import plans

router = APIRouter()
KIND = "market"


@router.get("/analytics/overview", response_model=MarketOverview)
def overview(filters: Annotated[MarketFilter, Query()], request: Request, db: DB, token: Token):
    plans.require_role(db, token, "business")
    return service.overview(db, filters, request.app.state.settings, utcnow())


@router.post("/analytics/assistant", response_model=MarketAnswer)
async def ask(payload: MarketQuestion, request: Request, db: DB, token: Token):
    plans.require_role(db, token, "business")
    if not request.app.state.market_question_limit.allow():
        raise ApiError("rate_limited", 429)
    filters, topic = assistant.question_scope(payload.filters, payload.question)
    data = service.overview(db, filters, request.app.state.settings, utcnow())
    return await assistant.answer(data, topic, language(request), request.app.state)


@router.get("/reports", response_model=list[MarketReportSummary])
def reports(db: DB, token: Token):
    actor = plans.require_role(db, token, "business")
    query = select(SavedPlan).where(SavedPlan.owner_id == actor.id, SavedPlan.kind == KIND)
    summaries = []
    for row in db.scalars(query.order_by(SavedPlan.created_at.desc()).limit(100)):
        summary = plans.plan_data(row)
        summary.pop("snapshot")
        summaries.append(summary)
    return summaries


@router.post("/reports", response_model=MarketReportCreated, status_code=201)
def save_report(payload: MarketReportRequest, request: Request, db: DB, token: Token):
    actor = plans.require_role(db, token, "business")

    def snapshot():
        evidence = service.overview(db, payload.filters, request.app.state.settings, utcnow())
        if payload.opportunity_id and not any(
            row.id == payload.opportunity_id for row in evidence.opportunities
        ):
            raise ApiError("opportunity_unavailable", 422)
        return {
            "filters": evidence.filters.model_dump(mode="json"),
            "purpose": payload.purpose,
            "opportunity_id": payload.opportunity_id,
            "snapshot": evidence.model_dump(mode="json"),
        }

    row, key = plans.save_plan(db, actor, token, KIND, payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/reports/{report_id}", response_model=MarketSavedReport)
def reopen_report(report_id: UUID, db: DB, token: Token):
    row = db.get(SavedPlan, str(report_id))
    if row is None or row.kind != KIND:
        raise ApiError("not_found", 404)
    owner = db.get(DemoSession, row.owner_id)
    candidate = plans.digest(token)
    if not hmac.compare_digest(row.token_hash, candidate) and not (
        owner and owner.role == "business" and hmac.compare_digest(owner.token_hash, candidate)
    ):
        raise ApiError("not_found", 404)
    return plans.plan_data(row)
