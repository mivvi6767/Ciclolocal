from datetime import UTC, datetime, timedelta
from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CatalogRecord

T = TypeVar("T", bound=BaseModel)


def records(db: Session, kind: str, schema: type[T]) -> list[T]:
    statement = select(CatalogRecord.data).where(CatalogRecord.kind == kind).order_by(CatalogRecord.id)
    return [schema.model_validate(data) for data in db.scalars(statement)]


def age_status(verified_at: datetime | None, now: datetime, stale_days: int) -> str | None:
    if verified_at is None or verified_at > now:
        return "verification_unknown"
    if now - verified_at.astimezone(UTC) > timedelta(days=stale_days):
        return "outdated"
    return None
