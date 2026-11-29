"""Scoped memberships preserve every underlying product, variant and offer."""

from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.catalogue.models import Scoped
from app.models import Base


class CatalogueAIDecision(Scoped, Base):
    __tablename__ = "catalogue_ai_decisions"
    __table_args__ = (Index("ix_catalogue_ai_work", "dataset_scope", "stage", "status", "updated_at"),)

    stage: Mapped[str] = mapped_column(String(24))
    target_id: Mapped[str] = mapped_column(String(64))
    candidate_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(24))
    model: Mapped[str | None] = mapped_column(String(160))
    evidence: Mapped[dict] = mapped_column(JSON)
    decision: Mapped[dict | None] = mapped_column(JSON)
    attempts: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Membership(Scoped):
    canonical_id: Mapped[str] = mapped_column(String(64))
    decision_id: Mapped[str] = mapped_column(String(64))


def membership_constraints(name, target):
    return (
        ForeignKeyConstraint(["dataset_scope", "id"], [target + ".dataset_scope", target + ".id"]),
        ForeignKeyConstraint(["dataset_scope", "canonical_id"], [target + ".dataset_scope", target + ".id"]),
        ForeignKeyConstraint(["dataset_scope", "decision_id"],
                             ["catalogue_ai_decisions.dataset_scope", "catalogue_ai_decisions.id"]),
        CheckConstraint("id <> canonical_id"),
        Index("ix_" + name + "_root", "dataset_scope", "canonical_id"),
    )


class ProductMembership(Membership, Base):
    __tablename__ = "catalogue_product_membership"
    __table_args__ = membership_constraints(__tablename__, "catalogue_products")


class VariantMembership(Membership, Base):
    __tablename__ = "catalogue_variant_membership"
    __table_args__ = membership_constraints(__tablename__, "catalogue_variants")
