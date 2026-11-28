from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class CatalogRecord(Base):
    __tablename__ = "catalog_records"

    kind: Mapped[str] = mapped_column(String(24), primary_key=True)
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)


class DemoSession(Base):
    __tablename__ = "demo_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    role: Mapped[str] = mapped_column(String(16))
    dataset_scope: Mapped[str] = mapped_column(String(8), default="demo", server_default="demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SavedPlan(Base):
    __tablename__ = "saved_plans"
    __table_args__ = (UniqueConstraint("owner_id", "kind", "client_request_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("demo_sessions.id"))
    kind: Mapped[str] = mapped_column(String(16))
    dataset_scope: Mapped[str] = mapped_column(String(8), default="demo", server_default="demo")
    client_request_id: Mapped[str] = mapped_column(String(36))
    request_hash: Mapped[str] = mapped_column(String(64))
    token_hash: Mapped[str] = mapped_column(String(64))
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DemandSignal(Base):
    __tablename__ = "demand_signals"
    __table_args__ = (UniqueConstraint("event_key", name="uq_demand_signals_event_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    plan_id: Mapped[str] = mapped_column(ForeignKey("saved_plans.id"), unique=True)
    region_id: Mapped[str] = mapped_column(String(64))
    category: Mapped[str] = mapped_column(String(32))
    quantity: Mapped[int | None] = mapped_column(Integer)
    matched: Mapped[bool | None] = mapped_column(Boolean)
    period: Mapped[str] = mapped_column(String(7), index=True)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    event_key: Mapped[str | None] = mapped_column(String(64))
    market: Mapped[dict | None] = mapped_column(JSON)


class DemandRelease(Base):
    __tablename__ = "demand_releases"

    period: Mapped[str] = mapped_column(String(7), primary_key=True)
    groups: Mapped[list[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
