"""Source-attributed market evidence, independent of prices and private demand."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, model_validator
from sqlalchemy import JSON, CheckConstraint, Index, String, select
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base
from app.schemas import CentralCountry, Contract, LocalText

ResearchKind = Literal["indicator", "trade", "finding", "supplier", "programme", "procurement", "wholesale", "material"]


class MarketResearch(Contract):
    country: CentralCountry
    geography: LocalText
    kind: ResearchKind
    code: Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$")]
    label: LocalText
    source: Annotated[str, Field(min_length=1, max_length=260)]
    source_url: HttpUrl | None
    is_sample: bool = False
    reference_period: Annotated[str, Field(pattern=r"^\d{4}(-\d{2}(-\d{2})?)?$")] | None = None
    observed_on: date
    source_updated_on: date | None = None
    unit: Literal["people", "percent", "USD", "EUR", "USD_2015", "BZD", "CRC", "GTQ", "HNL", "NIO", "records"]
    currency: Literal["USD", "EUR", "BZD", "CRC", "GTQ", "HNL", "NIO"] | None = None
    amount: Annotated[Decimal, Field(max_digits=32, allow_inf_nan=False)] | None = None
    verification: Literal["published", "lead"]
    note: LocalText
    limitation: LocalText
    license_url: HttpUrl | None = None
    noncommercial_only: bool = False
    supplier_focus: Literal["product", "textile"] | None = None

    @model_validator(mode="after")
    def verify_evidence(self):
        if self.source_url is None and not self.is_sample:
            raise ValueError("Published market research requires a source link")
        for url in (self.source_url, self.license_url):
            if url and (url.scheme != "https" or url.username or url.password):
                raise ValueError("Research links must be public HTTPS URLs")
        numeric = self.kind in {"indicator", "trade", "material", "wholesale"}
        if self.supplier_focus is not None and self.kind != "supplier":
            raise ValueError("Supplier focus can only be set on supplier records")
        if numeric and (self.amount is None or self.reference_period is None or self.verification != "published"):
            raise ValueError("Numeric market evidence requires a value, period and published verification")
        if self.unit == "USD_2015" and self.currency != "USD":
            raise ValueError("Constant-dollar observations require USD currency")
        if self.unit in {"USD", "EUR", "BZD", "CRC", "GTQ", "HNL", "NIO"}:
            if self.currency != self.unit:
                raise ValueError("Monetary observations require matching currency and units")
        elif self.unit != "USD_2015" and self.currency:
            raise ValueError("Non-monetary records must omit currency")
        if (self.amount is not None and self.unit != "percent" and self.amount < 0) or (
            self.source_updated_on and self.source_updated_on > self.observed_on
        ):
            raise ValueError("Market evidence amount or date is inconsistent")
        return self


class MarketResearchRecord(Base):
    __tablename__ = "market_research"
    __table_args__ = (
        CheckConstraint("country IN ('BZ','CR','GT','HN','NI','PA','SV')", name="ck_market_research_country"),
        CheckConstraint(
            "kind IN ('indicator','trade','finding','supplier','programme','procurement','wholesale','material')",
            name="ck_market_research_kind",
        ),
        Index("ix_market_research_country_kind", "country", "kind"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    country: Mapped[str] = mapped_column(String(2))
    kind: Mapped[str] = mapped_column(String(16))
    data: Mapped[dict] = mapped_column(JSON)


def records_for(db, country, *, include_noncommercial=False):
    rows = db.scalars(select(MarketResearchRecord).where(MarketResearchRecord.country == country))
    return sorted(
        (MarketResearch.model_validate(row.data) for row in rows
         if not row.data.get("is_sample") and (include_noncommercial or not row.data.get("noncommercial_only"))),
        key=lambda row: (row.kind, row.code, row.reference_period or "", str(row.source_url)),
    )
