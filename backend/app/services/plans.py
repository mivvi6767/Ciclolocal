import hashlib
import hmac
import json
from collections.abc import Callable
from datetime import UTC, datetime
from secrets import token_urlsafe
from uuid import UUID, uuid4

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import DemoSession, SavedPlan


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def insert_record(db: Session, table, values: dict | list[dict]):
    insert = postgres_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    return insert(table).values(values)


def insert_once(db: Session, table, values: dict | list[dict], keys: list[str]) -> None:
    db.execute(insert_record(db, table, values).on_conflict_do_nothing(index_elements=keys))


def start_session(db: Session, role: str, scope: str = "demo") -> str:
    token = token_urlsafe(32)
    db.add(DemoSession(id=str(uuid4()), role=role, dataset_scope=scope, token_hash=digest(token)))
    db.commit()
    return token


def require_role(db: Session, token: str, role: str, scope: str = "demo") -> DemoSession:
    actor = db.scalar(select(DemoSession).where(DemoSession.token_hash == digest(token)))
    if actor is None:
        raise ApiError("unauthorized", 401)
    if actor.role != role or actor.dataset_scope != scope:
        raise ApiError("forbidden", 403)
    return actor


def plan_token(session_token: str, kind: str, plan_id: str) -> str:
    return hmac.new(session_token.encode(), f"{kind}:{plan_id}".encode(), "sha256").hexdigest()


def save_plan(
    db: Session,
    actor: DemoSession,
    session_token: str,
    kind: str,
    key: UUID,
    request: BaseModel,
    build: Callable[[], dict],
) -> tuple[SavedPlan, str]:
    request_data = request.model_dump(mode="json")
    if kind == "consumer":
        for field in (
            "category",
            "access_area",
            "budget_input",
            "cost_basis",
            "categories",
            "reusability",
            "free_only",
            "display_currency",
            "discovery_channel",
        ):
            if request_data["preferences"].get(field) is None:
                request_data["preferences"].pop(field, None)
    if kind == "market":
        filters = request_data["filters"]
        if filters.get("administrative_area_1") is None:
            filters.pop("administrative_area_1", None)
        if filters.get("geography_level") == "locality":
            filters.pop("geography_level")
    fingerprint = digest(json.dumps(request_data, sort_keys=True))
    criterion = select(SavedPlan).where(
        SavedPlan.owner_id == actor.id,
        SavedPlan.kind == kind,
        SavedPlan.client_request_id == str(key),
    )
    saved = db.scalar(criterion)
    if not saved:
        plan_id = str(uuid4())
        insert_once(
            db,
            SavedPlan,
            {
                "id": plan_id,
                "owner_id": actor.id,
                "kind": kind,
                "dataset_scope": actor.dataset_scope,
                "client_request_id": str(key),
                "request_hash": fingerprint,
                "token_hash": digest(plan_token(session_token, kind, plan_id)),
                "data": build(),
            },
            ["owner_id", "kind", "client_request_id"],
        )
        saved = db.scalar(criterion)
        db.commit()
    if saved.request_hash != fingerprint:
        raise ApiError("conflict", 409)
    return saved, plan_token(session_token, kind, saved.id)


def authorized_plan(db: Session, id_: UUID | str, token: str, kind: str, scope: str = "demo") -> SavedPlan:
    row = db.get(SavedPlan, str(id_))
    if row is None or row.kind != kind or row.dataset_scope != scope or not hmac.compare_digest(row.token_hash, digest(token)):
        raise ApiError("not_found", 404)
    return row


def plan_data(row: SavedPlan) -> dict:
    created = row.created_at
    return {
        "id": row.id,
        "created_at": created if created.tzinfo else created.replace(tzinfo=UTC),
        **row.data,
    }


def local_month(now: datetime) -> str:
    from zoneinfo import ZoneInfo

    return now.astimezone(ZoneInfo("America/Costa_Rica")).strftime("%Y-%m")
