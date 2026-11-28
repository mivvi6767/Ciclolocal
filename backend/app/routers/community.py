from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Query, Request
from pydantic import AwareDatetime, Field, StringConstraints, model_validator
from sqlalchemy import or_, select

from app.catalogue.csv_rows import verify_url
from app.catalogue.models import (
    CommunityProgram,
    DistributionLocation,
    PartnershipInquiry,
    PrototypePage,
    Source,
)
from app.catalogue.normalize import as_utc
from app.dependencies import DB
from app.errors import ApiError
from app.geography import GeoRadiusSearch, location_value, name_filters, requested_center, spatial_expressions
from app.models import utcnow
from app.schemas import Category, CentralCountry, CommunitySite, Contract, LocalityID
from app.services.discovery import gazetteer

router = APIRouter()
NOTICE_VERSION = "2026-11-partnership"

PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
OrganizationName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Email = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^\s@/]+@[^\s@/]+\.[^\s@/]+$")
]


class PartnershipRequest(Contract):
    name: PersonName
    organization: OrganizationName
    email: Email
    country: CentralCountry
    partner_type: Literal["sponsor", "ngo", "retailer", "manufacturer", "distributor", "other"]
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]
    consent: Literal[True]
    website: str = Field(default="", max_length=200)


class PartnershipReceipt(Contract):
    received: Literal[True] = True


class ProgramDetails(Contract):
    products: list[Category] = Field(min_length=1, max_length=9)
    eligibility: str = Field(min_length=1, max_length=500)
    method: str = Field(min_length=1, max_length=500)
    schedule: str | None = Field(default=None, max_length=500)


class ProgramEvidence(Contract):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")
    name: str = Field(min_length=1, max_length=200)
    organization: str = Field(min_length=1, max_length=200)
    country: CentralCountry
    locality_id: LocalityID | None = None
    source_url: str = Field(min_length=8, max_length=1000)
    contact_url: str | None = Field(default=None, max_length=1000)
    access_type: Literal["donated", "subsidized"]
    details: ProgramDetails
    verified_at: AwareDatetime
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_evidence(self):
        verify_url(self.source_url, "live")
        verify_url(self.contact_url, "live")
        if self.locality_id and self.locality_id not in gazetteer()[self.country]:
            raise ValueError("The locality must belong to the program country")
        if self.verified_at > utcnow() or (self.starts_at and self.ends_at and self.starts_at > self.ends_at):
            raise ValueError("Invalid program dates")
        return self


class Resource(ProgramEvidence):
    distribution_sites: list[CommunitySite] = Field(default_factory=list)


class CommunityQuery(GeoRadiusSearch):
    country: CentralCountry = "CR"
    access_type: Literal["donated", "subsidized"] | None = None


class SuggestedProgram(Contract):
    id: str
    name: str
    organization: str
    country: CentralCountry
    source_url: str
    published_locality: str | None = None
    historical: bool = False
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    contact_url: str | None = None


class Directory(Contract):
    programs: list[Resource]
    is_sample: bool
    suggested_programs: list[SuggestedProgram] = Field(default_factory=list)


def prototype_programs(db, query, now):
    statement = (
        select(CommunityProgram)
        .join(Source, (Source.dataset_scope == CommunityProgram.dataset_scope) & (Source.id == CommunityProgram.source_id))
        .join(PrototypePage, (PrototypePage.dataset_scope == CommunityProgram.dataset_scope)
              & (PrototypePage.source_id == CommunityProgram.source_id)
              & (PrototypePage.url == CommunityProgram.source_url) & (PrototypePage.kind == "community"))
        .where(CommunityProgram.dataset_scope == "preview", CommunityProgram.country == query.country,
               CommunityProgram.status == "pending", Source.collection_status == "permitted",
               Source.permission_status != "rejected", PrototypePage.status == "collected")
        .order_by(PrototypePage.collected_at.desc(), CommunityProgram.id)
        .limit(query.limit)
    )
    if query.locality_id:
        statement = statement.where(CommunityProgram.locality_id == query.locality_id)
    return [SuggestedProgram(id=row.id, name=row.name, organization=row.organization,
        country=row.country, source_url=row.source_url, contact_url=row.contact_url,
        published_locality=row.details.get("published_locality"),
        historical=bool(row.details.get("historical") or (row.ends_at and as_utc(row.ends_at) < now)),
        starts_at=as_utc(row.starts_at), ends_at=as_utc(row.ends_at)) for row in db.scalars(statement)]


@router.get("/community-resources", response_model=Directory)
def directory(
    request: Request,
    db: DB,
    query: Annotated[CommunityQuery, Query()],
):
    settings = request.app.state.settings
    scope = settings.catalogue_scope
    country, locality_id = query.country, query.locality_id
    now = utcnow()
    center, radius = requested_center(query, settings)
    if locality_id and locality_id not in gazetteer()[country]:
        raise ApiError("invalid_input", 422)
    if scope != "live":
        return Directory(programs=[], is_sample=True)
    statement = (
        select(CommunityProgram, Source)
        .join(
            Source,
            (Source.dataset_scope == CommunityProgram.dataset_scope)
            & (Source.id == CommunityProgram.source_id),
        )
        .where(
            CommunityProgram.dataset_scope == scope,
            CommunityProgram.country == country,
            CommunityProgram.status == "published",
            Source.permission_status == "approved",
            Source.acquisition_method != "fictional",
            Source.reviewed_at.is_not(None),
            Source.country_code == country,
            Source.attribution.is_not(None),
            CommunityProgram.verified_at <= now,
            CommunityProgram.verified_at >= now - timedelta(days=request.app.state.settings.stale_days),
            or_(CommunityProgram.starts_at.is_(None), CommunityProgram.starts_at <= now),
            or_(CommunityProgram.ends_at.is_(None), CommunityProgram.ends_at >= now),
        )
    )
    if query.access_type:
        statement = statement.where(CommunityProgram.access_type == query.access_type)
    site_clause = DistributionLocation.program_id.in_(statement.with_only_columns(CommunityProgram.id))
    site_statement = select(DistributionLocation).where(DistributionLocation.dataset_scope == scope,
        DistributionLocation.country_code == country, site_clause,
        DistributionLocation.location_verified_at <= now,
        DistributionLocation.location_verified_at >= now - timedelta(days=settings.stale_days),
        *name_filters(DistributionLocation, query))
    # Legacy callers may give a locality without a radius. In that case keep the
    # existing locality/country-wide program behavior alongside explicit sites.
    spatial = query.radius_km is not None or query.center_latitude is not None
    distance, within = spatial_expressions(db, DistributionLocation, center if spatial else None, radius)
    if within is not None:
        site_statement = site_statement.where(within).add_columns(distance).order_by(distance.asc())
    elif locality_id:
        site_statement = site_statement.where(DistributionLocation.locality_id == locality_id)
    site_statement = site_statement.order_by(DistributionLocation.id)
    sites = {}
    for row in db.execute(site_statement):
        item = row[0]
        sites.setdefault(item.program_id, []).append(
            location_value(CommunitySite, item, row[1] if within is not None else None, site_name=item.site_name)
        )
    if spatial or any(query.area_names().values()):
        statement = statement.where(CommunityProgram.id.in_(sites))
    elif locality_id:
        statement = statement.where(or_(CommunityProgram.id.in_(sites), CommunityProgram.locality_id.is_(None),
                                        CommunityProgram.locality_id == locality_id))
    programs = []
    for program, source in db.execute(statement.order_by(CommunityProgram.name, CommunityProgram.id)):
        if "live" not in source.allowed_uses:
            continue
        fields = {field: getattr(program, field) for field in ProgramEvidence.model_fields}
        for field in ("verified_at", "starts_at", "ends_at"):
            fields[field] = as_utc(fields[field])
        programs.append(Resource.model_validate({**fields, "distribution_sites": sites.get(program.id, [])}))
    if spatial:
        programs.sort(key=lambda program: program.distribution_sites[0].distance_km)
    suggestions = prototype_programs(db, query, now) if (
        settings.consumer_catalogue_scope == "preview" and not query.access_type and query.center_latitude is None
    ) else []
    return Directory(programs=programs[:query.limit], is_sample=False, suggested_programs=suggestions)


@router.post("/partnership-inquiries", response_model=PartnershipReceipt, status_code=201)
def inquiry(payload: PartnershipRequest, request: Request, db: DB):
    if request.app.state.settings.catalogue_scope != "live":
        raise ApiError("unavailable", 503)
    if not request.app.state.partnership_limit.allow():
        raise ApiError("rate_limited", 429)
    if payload.website:
        return PartnershipReceipt()
    values = payload.model_dump(exclude={"consent", "website"})
    db.add(PartnershipInquiry(id=str(uuid4()), created_at=utcnow(), notice_version=NOTICE_VERSION, **values))
    db.commit()
    return PartnershipReceipt()
