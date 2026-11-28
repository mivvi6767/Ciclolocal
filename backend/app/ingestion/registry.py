"""Reviewed source configuration and inert, unverified discovery leads."""

from datetime import datetime
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field, model_validator
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import verify_url
from app.catalogue.models import Source
from app.catalogue.normalize import normalized
from app.ingestion.firecrawl import approved_url
from app.models import utcnow
from app.schemas import BudgetCurrency, Category, CentralCountry, Contract, ProductQuantity
from app.services.plans import insert_once

COUNTRY_CURRENCIES = {
    "BZ": ("BZD", "USD"),
    "GT": ("GTQ", "USD"),
    "HN": ("HNL", "USD"),
    "SV": ("USD",),
    "NI": ("NIO", "USD"),
    "CR": ("CRC", "USD"),
    "PA": ("PAB", "USD"),
}
CANDIDATES = (
    ("CR", "walmart-cr", "Walmart Costa Rica", "https://www.walmart.co.cr/"),
    ("CR", "foemi-cr", "Foemi", "https://foemicr.com/"),
    ("CR", "ciclica-cr", "CÃ­clica Oficial", "https://ciclicaoficial.com/"),
    ("CR", "precios-cr", "Precios Costa Rica", "https://precioscostarica.com/"),
    ("GT", "walmart-gt", "Walmart Guatemala", "https://www.walmart.com.gt/"),
    ("GT", "precios-gt", "Precios Guate", "https://preciosguate.com/"),
    ("HN", "walmart-hn", "Walmart Honduras", "https://www.walmart.com.hn/"),
    ("HN", "find-your-prices-hn", "Find Your Prices", "https://findyourprices.com/"),
    ("SV", "walmart-sv", "Walmart El Salvador", "https://www.walmart.com.sv/"),
    ("SV", "masmoni-sv", "Masmoni", "https://super.masmoni.com/"),
    ("NI", "la-colonia-ni", "La Colonia", "https://lacolonia.com.ni/"),
    ("PA", "arrocha-pa", "Farmacias Arrocha", None),
    ("PA", "super-99-pa", "Super 99", None),
    ("PA", "rey-pa", "Rey", None),
    ("BZ", "spiez-pharma-bz", "Spiez Pharma", None),
)


class ApprovedPage(Contract):
    url: str = Field(max_length=1000)
    category: Category
    expected_name: str = Field(min_length=3, max_length=200)
    reviewed_name: str | None = Field(default=None, max_length=200)
    pack_quantity: ProductQuantity | None = None
    variant_label: str | None = Field(default=None, max_length=200)
    currencies: list[BudgetCurrency] = Field(min_length=1, max_length=2)

    def matches(self, value: str):
        return normalized(value) == normalized(self.expected_name)


class ApprovedBranchPage(Contract):
    url: str = Field(max_length=1000)
    branch_external_id: str = Field(min_length=1, max_length=200)
    expected_name: str = Field(min_length=3, max_length=200)
    independent_coordinates_verified: bool = False


class CollectionConfig(Contract):
    interval_days: int = Field(default=7, ge=1, le=90)
    stale_days: int = Field(default=30, ge=1, le=180)
    max_pages: int = Field(default=10, ge=1, le=10)
    pages: list[ApprovedPage | ApprovedBranchPage] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_pages(self):
        urls = [approved_url(page.url) for page in self.pages]
        if len(set(urls)) != len(urls):
            raise ValueError("Approved URLs must be unique")
        branch_ids = [page.branch_external_id for page in self.pages if isinstance(page, ApprovedBranchPage)]
        if len(set(branch_ids)) != len(branch_ids):
            raise ValueError("Approved branch identifiers must be unique")
        return self


class ReviewedSource(Contract):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")
    name: str = Field(min_length=1, max_length=200)
    country_code: CentralCountry
    homepage: str = Field(max_length=1000)
    terms_url: str = Field(max_length=1000)
    reviewer: str = Field(min_length=1, max_length=200)
    reviewed_at: AwareDatetime
    attribution: str = Field(min_length=1, max_length=300)
    notes: str = Field(min_length=10, max_length=1000)
    acquisition_method: str = Field(pattern=r"^(firecrawl|manual_csv|licensed_file|authorized_api)$")
    config: CollectionConfig | None = None

    @model_validator(mode="after")
    def validate_permission(self):
        verify_url(self.homepage, "live")
        verify_url(self.terms_url, "live")
        if self.reviewed_at > utcnow():
            raise ValueError("Review date cannot be in the future")
        if (self.acquisition_method == "firecrawl") != (self.config is not None):
            raise ValueError("Firecrawl sources require an explicit product URL configuration")
        if self.config:
            for page in self.config.pages:
                if urlsplit(page.url).hostname != urlsplit(self.homepage).hostname:
                    raise ValueError("Approved pages must use the reviewed homepage hostname")
                if isinstance(page, ApprovedPage) and not set(page.currencies) <= set(COUNTRY_CURRENCIES[self.country_code]):
                    raise ValueError("Use an approved currency for the source country")
        return self


def register_candidates(db: Session) -> None:
    for country, id_, name, homepage in CANDIDATES:
        insert_once(
            db,
            Source,
            {
                "dataset_scope": "live",
                "id": id_,
                "name": name,
                "country_code": country,
                "homepage": homepage,
                "acquisition_method": "firecrawl",
                "permission_status": "pending",
                "allowed_uses": [],
                "notes": "Unverified lead. Review terms and obtain publication rights.",
            },
            ["dataset_scope", "id"],
        )


def review_source(db: Session, review: ReviewedSource, now: datetime) -> None:
    source = db.get(Source, ("live", review.id), with_for_update=True)
    if source and source.country_code != review.country_code:
        raise ValueError("A registered source cannot change countries")
    values = review.model_dump(exclude={"id", "config"})
    values.update(
        permission_status="approved",
        collection_status="permitted",
        commercial_reuse_status="verified",
        allowed_uses=["live"],
        enabled=False,
        next_due_at=now,
        collector_config=review.config.model_dump(mode="json") if review.config else None,
    )
    if source:
        for field, value in values.items():
            setattr(source, field, value)
    else:
        db.add(Source(dataset_scope="live", id=review.id, **values))


def valid_config(source: Source) -> CollectionConfig | None:
    if (
        source.permission_status != "approved"
        or source.acquisition_method != "firecrawl"
        or source.commercial_reuse_status not in (None, "verified")
        or not source.reviewed_at
        or not source.reviewer
        or not source.attribution
        or not source.terms_url
        or "live" not in source.allowed_uses
        or not source.collector_config
    ):
        return None
    try:
        config = CollectionConfig.model_validate(source.collector_config)
        if any(
            urlsplit(page.url).hostname != urlsplit(source.homepage or "").hostname
            or (isinstance(page, ApprovedPage) and not set(page.currencies) <= set(COUNTRY_CURRENCIES.get(source.country_code, ())))
            for page in config.pages
        ):
            return None
        return config
    except ValueError:
        return None
