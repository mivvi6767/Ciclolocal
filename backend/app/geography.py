"""Validated search areas and independently documented geographic evidence."""

from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field, model_validator
from sqlalchemy import Float, case, cast, func, literal_column, text
from sqlalchemy.types import UserDefinedType

from app.catalogue.normalize import as_utc, normalized
from app.errors import ApiError
from app.models import utcnow
from app.schemas import CentralCountry, Contract, GeographicAddress, LocalityID


class GeoFilters(Contract):
    administrative_area_1: str | None = Field(None, min_length=1, max_length=200)
    administrative_area_2: str | None = Field(None, min_length=1, max_length=200)
    administrative_area_3: str | None = Field(None, min_length=1, max_length=200)
    locality: str | None = Field(None, min_length=1, max_length=200)
    neighborhood: str | None = Field(None, min_length=1, max_length=200)
    center_latitude: float | None = Field(None, ge=-90, le=90)
    center_longitude: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def validate_pair(self):
        if (self.center_latitude is None) != (self.center_longitude is None):
            raise ValueError("Supply both coordinates for the search center")
        if any(value is not None and not value.strip() for value in self.area_names().values()):
            raise ValueError("Geographic filters cannot be blank")
        return self

    def area_names(self):
        return {
            field: getattr(self, field)
            for field in (
                "administrative_area_1",
                "administrative_area_2",
                "administrative_area_3",
                "locality",
                "neighborhood",
            )
        }


class GeoRadiusSearch(GeoFilters):
    country: CentralCountry
    locality_id: LocalityID | None = None
    radius_km: int | None = Field(None, ge=1, le=500)
    limit: int = Field(50, ge=1, le=100)


MappedPlaceKind = Literal["pharmacy", "supermarket", "convenience", "community"]


class GeoSearch(GeoRadiusSearch):
    mapped_kind: MappedPlaceKind | None = None


class LocationEvidence(GeographicAddress):
    country_code: CentralCountry
    external_location_id: str = Field(min_length=1, max_length=200)
    google_place_id: str | None = Field(None, pattern=r"^[A-Za-z0-9_-]{8,255}$")
    location_source_url: str = Field(min_length=8, max_length=1000)
    location_verified_at: AwareDatetime

    @model_validator(mode="after")
    def verify(self):
        if not self.external_location_id.strip():
            raise ValueError("A source location identifier is required")
        self.external_location_id = self.external_location_id.strip()
        if self.location_verified_at > utcnow():
            raise ValueError("Verification date cannot be in the future")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Supply both or neither coordinate")
        location = urlsplit(self.location_source_url)
        hostname = location.hostname or ""
        if (
            location.scheme != "https"
            or not hostname
            or location.username
            or location.password
            or hostname in ("google.com", "googleapis.com", "goo.gl", "maps.app.goo.gl")
            or hostname.endswith((".google.com", ".googleapis.com", ".gstatic.com"))
            or hostname.startswith("maps.google.")
        ):
            raise ValueError("A verified independent HTTPS location source is required")
        if self.locality_id:
            from app.services.discovery import gazetteer

            if self.locality_id not in gazetteer()[self.country_code]:
                raise ValueError("The locality must belong to the country")
        for column in (
            "administrative_area_1",
            "administrative_area_2",
            "administrative_area_3",
            "locality",
            "neighborhood",
            "street_address",
            "postal_code",
            "formatted_address",
        ):
            value = getattr(self, column)
            if value is not None:
                setattr(self, column, value.strip() or None)
        return self


class BranchEvidence(LocationEvidence):
    branch_name: str | None = Field(None, min_length=1, max_length=200)


class DistributionEvidence(LocationEvidence):
    site_name: str | None = Field(None, min_length=1, max_length=200)
    public_location_confirmed: Literal[True]


@dataclass(frozen=True)
class Center:
    latitude: float
    longitude: float


def search_center(country, locality_id, latitude=None, longitude=None):
    from app.services.discovery import gazetteer

    locality = gazetteer()[country].get(locality_id) if country and locality_id else None
    if locality_id and not locality:
        return None
    if latitude is not None and longitude is not None:
        return Center(latitude, longitude)
    if locality and locality.latitude is not None and locality.longitude is not None:
        return Center(locality.latitude, locality.longitude)
    return None


def great_circle_km(latitude, longitude, center_latitude, center_longitude):
    if latitude is None or longitude is None:
        return None
    lat, center_lat = radians(latitude), radians(center_latitude)
    a = (
        sin((center_lat - lat) / 2) ** 2
        + cos(lat) * cos(center_lat) * sin(radians(center_longitude - longitude) / 2) ** 2
    )
    return 12742.0176 * asin(sqrt(min(1, max(0, a))))


class Geography(UserDefinedType):
    cache_ok = True

    def __init__(self, schema):
        self.schema = schema

    def get_col_spec(self, **_):
        return self.schema + ".geography"


def spatial_expressions(db, model, center: Center | None, radius: float | None):
    """Return distance in km and an optional radius predicate over the same point."""
    if center is None:
        return None, None
    bind = db.get_bind()
    network_postgres = bind.dialect.name == "postgresql"
    if network_postgres:
        extension = db.scalar(
            text(
                "SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='postgis'"
            )
        )
        if extension:
            ns = getattr(func, extension)
            type_ = Geography(bind.dialect.identifier_preparer.quote_schema(extension))
            feature = cast(
                ns.st_setsrid(ns.st_makepoint(model.longitude, model.latitude), literal_column("4326")), type_
            )
            origin = cast(
                ns.st_setsrid(ns.st_makepoint(center.longitude, center.latitude), literal_column("4326")),
                type_,
            )
            distance = ns.st_distance(feature, origin) / 1000.0
            return distance, ns.st_dwithin(feature, origin, radius * 1000) if radius is not None else None
        a = func.power(func.sin(func.radians(center.latitude - model.latitude) / 2), 2) + func.cos(
            func.radians(model.latitude)
        ) * cos(radians(center.latitude)) * func.power(
            func.sin(func.radians(center.longitude - model.longitude) / 2), 2
        )
        distance = cast(12742.0176 * func.asin(func.sqrt(func.least(1.0, func.greatest(0.0, a)))), Float)
        distance = case((model.latitude.is_not(None) & model.longitude.is_not(None), distance))
    else:
        distance = func.ciclolocal_distance_km(
            model.latitude, model.longitude, center.latitude, center.longitude
        )
    return distance, distance <= radius if radius is not None else None


def name_filters(model, filters: GeoFilters):
    return [
        func.lower(getattr(model, field)) == value.strip().lower()
        for field, value in filters.area_names().items()
        if value is not None
    ]


def same_location(existing, evidence: LocationEvidence) -> bool:
    for field in (
        "country_code",
        "locality_id",
        "google_place_id",
        "street_address",
        "administrative_area_1",
        "administrative_area_2",
        "administrative_area_3",
        "locality",
        "neighborhood",
        "latitude",
        "longitude",
    ):
        a = getattr(existing, field)
        b = getattr(evidence, field)
        if a is not None and b is not None:
            if isinstance(a, str) and field not in ("google_place_id", "locality_id"):
                if normalized(a) != normalized(b):
                    return False
            elif a != b:
                return False
    return True


def location_value(model, row, distance=None, **extra):
    fields = {field: getattr(row, field) for field in GeographicAddress.model_fields}
    fields["location_verified_at"] = as_utc(fields["location_verified_at"])
    return model(id=row.id, country_code=row.country_code, distance_km=distance, **fields, **extra)


def requested_center(query: GeoRadiusSearch, settings):
    if query.radius_km is not None and query.radius_km > settings.geo_max_radius_km:
        raise ApiError("invalid_input", 422)
    center = search_center(query.country, query.locality_id, query.center_latitude, query.center_longitude)
    if (query.radius_km is not None or query.center_latitude is not None) and center is None:
        raise ApiError("invalid_input", 422)
    radius = (
        (query.radius_km or min(settings.geo_default_radius_km, settings.geo_max_radius_km))
        if center
        else None
    )
    return center, radius
