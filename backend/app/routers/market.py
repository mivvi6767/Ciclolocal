import hmac
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response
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
from app.market.intelligence import aggregate_csv
from app.models import DemoSession, SavedPlan, utcnow
from app.services import plans

router = APIRouter()
KIND = "market"


def csv_response(data):
    return Response(aggregate_csv(data), media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=ciclolocal-market.csv",
        "Cache-Control": "private, no-store",
    })


def market_actor(request, db, token, filters=None):
    scope = request.app.state.settings.catalogue_scope
    actor = plans.require_role(db, token, "business", scope)
    if filters and scope == "live" and filters.mode != "live":
        raise ApiError("forbidden", 403)
    return actor


@router.get("/analytics/overview", response_model=MarketOverview)
def overview(filters: Annotated[MarketFilter, Query()], request: Request, db: DB, token: Token):
    if "mode" not in request.query_params:
        filters = filters.model_copy(update={"mode": request.app.state.settings.catalogue_scope})
    market_actor(request, db, token, filters)
    if not request.app.state.market_query_limit.allow():
        raise ApiError("rate_limited", 429)
    return service.overview(db, filters, request.app.state.settings, utcnow())


@router.get("/analytics/export", response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def export_overview(filters: Annotated[MarketFilter, Query()], request: Request, db: DB, token: Token):
    return csv_response(overview(filters, request, db, token))


@router.post("/analytics/assistant", response_model=MarketAnswer)
async def ask(payload: MarketQuestion, request: Request, db: DB, token: Token):
    market_actor(request, db, token, payload.filters)
    if not request.app.state.market_question_limit.allow():
        raise ApiError("rate_limited", 429)
    filters, topic = assistant.question_scope(payload.filters, payload.question)
    locale = language(request)
    if topic is None:
        return assistant.clarify_question(locale)
    data = service.overview(db, filters, request.app.state.settings, utcnow())
    return await assistant.answer(data, topic, locale, request.app.state, assist=payload.assist)


@router.get("/reports", response_model=list[MarketReportSummary])
def reports(request: Request, db: DB, token: Token):
    actor = market_actor(request, db, token)
    query = select(SavedPlan).where(SavedPlan.owner_id == actor.id, SavedPlan.kind == KIND)
    summaries = []
    for row in db.scalars(query.order_by(SavedPlan.created_at.desc()).limit(100)):
        summary = plans.plan_data(row)
        summary.pop("snapshot")
        summaries.append(summary)
    return summaries


@router.post("/reports", response_model=MarketReportCreated, status_code=201)
def save_report(payload: MarketReportRequest, request: Request, db: DB, token: Token):
    actor = market_actor(request, db, token, payload.filters)

    def snapshot():
        evidence = service.overview(db, payload.filters, request.app.state.settings, utcnow())
        if payload.opportunity_id and not any(
            row.id == payload.opportunity_id for row in evidence.opportunities
        ):
            raise ApiError("opportunity_unavailable", 422)
        report_evidence = evidence.model_copy(update={
            "research": [row for row in evidence.research if not row.noncommercial_only],
        })
        return {
            "filters": evidence.filters.model_dump(mode="json"),
            "purpose": payload.purpose,
            "opportunity_id": payload.opportunity_id,
            "snapshot": report_evidence.model_dump(mode="json"),
        }

    row, key = plans.save_plan(db, actor, token, KIND, payload.client_request_id, payload, snapshot)
    return {**plans.plan_data(row), "token": key}


@router.get("/reports/{report_id}", response_model=MarketSavedReport)
def reopen_report(report_id: UUID, request: Request, db: DB, token: Token):
    row = db.get(SavedPlan, str(report_id))
    if row is None or row.kind != KIND or row.dataset_scope != request.app.state.settings.catalogue_scope:
        raise ApiError("not_found", 404)
    owner = db.get(DemoSession, row.owner_id)
    candidate = plans.digest(token)
    if not hmac.compare_digest(row.token_hash, candidate) and not (
        owner and owner.role == "business" and hmac.compare_digest(owner.token_hash, candidate)
    ):
        raise ApiError("not_found", 404)
    return plans.plan_data(row)


@router.get("/reports/{report_id}/export", response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def export_report(report_id: UUID, request: Request, db: DB, token: Token):
    report = MarketSavedReport.model_validate(reopen_report(report_id, request, db, token))
    return csv_response(report.snapshot)
