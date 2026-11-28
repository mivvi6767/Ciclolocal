import json
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy import select

from app.catalogue.locations import branch_rows, branch_value
from app.catalogue.models import Retailer, RetailerLocation, Source
from app.catalogue.normalize import as_utc
from app.dependencies import DB
from app.errors import ApiError
from app.geography import GeoSearch, MappedPlaceKind, name_filters, requested_center, spatial_expressions
from app.osm import ATTRIBUTION, COPYRIGHT, LICENSE
from app.schemas import CentralCountry, Contract, RetailerBranch

router = APIRouter()


class MappedPlace(Contract):
    id: str
    name: str | None
    country_code: CentralCountry
    kind: MappedPlaceKind
    osm_type: Literal["node", "way", "relation"]
    osm_id: int
    position_precision: Literal["node", "mapped_center"]
    latitude: float
    longitude: float
    address: str | None
    locality: str | None
    distance_km: float | None
    source_url: str
    checked_at: datetime
    snapshot_at: datetime


class OSMAttribution(Contract):
    text: str = ATTRIBUTION
    url: str = COPYRIGHT
    license_url: str = LICENSE


class BranchSearchResult(Contract):
    branches: list[RetailerBranch]
    radius_km: int | None = None
    is_sample: bool
    mapped_places: list[MappedPlace] = Field(default_factory=list)
    osm_attribution: OSMAttribution | None = None


def osm_rows(country):
    return (
        select(RetailerLocation)
        .join(Retailer, (Retailer.dataset_scope == RetailerLocation.dataset_scope)
              & (Retailer.id == RetailerLocation.retailer_id))
        .join(Source, (Source.dataset_scope == Retailer.dataset_scope) & (Source.id == Retailer.source_id))
        .where(
            RetailerLocation.dataset_scope == "live",
            RetailerLocation.country_code == country,
            RetailerLocation.osm_active.is_(True),
            RetailerLocation.osm_type.is_not(None),
            RetailerLocation.latitude.is_not(None),
            RetailerLocation.longitude.is_not(None),
            Source.acquisition_method == "openstreetmap",
            Source.permission_status == "approved",
            Source.country_code == country,
        )
    )


def mapped_value(place, distance):
    return MappedPlace(
        id=place.id, name=place.branch_name, country_code=place.country_code, kind=place.osm_kind,
        osm_type=place.osm_type, osm_id=place.osm_id, position_precision=place.osm_position,
        latitude=place.latitude, longitude=place.longitude, distance_km=distance,
        address=place.formatted_address or place.street_address, locality=place.locality,
        source_url=place.location_source_url, checked_at=as_utc(place.location_verified_at),
        snapshot_at=as_utc(place.osm_snapshot_at),
    )


def in_search(statement, query, distance, within):
    statement = statement.where(*name_filters(RetailerLocation, query))
    if within is not None:
        statement = statement.where(RetailerLocation.latitude.is_not(None), RetailerLocation.longitude.is_not(None), within)
    elif query.locality_id:
        statement = statement.where(RetailerLocation.locality_id == query.locality_id)
    if distance is not None:
        statement = statement.add_columns(distance).order_by(distance.asc().nulls_last())
    return statement.order_by(RetailerLocation.id).limit(query.limit)


@router.post("/retailer-locations/search", response_model=BranchSearchResult)
def retailer_locations(query: GeoSearch, request: Request, db: DB):
    settings = request.app.state.settings
    scope = settings.catalogue_scope
    center, radius = requested_center(query, settings)
    distance, within = spatial_expressions(db, RetailerLocation, center, radius)
    statement = in_search(branch_rows(scope, query.country), query, distance, within)
    mapped = []
    if scope == "live":
        osm = osm_rows(query.country)
        if query.mapped_kind:
            osm = osm.where(RetailerLocation.osm_kind == query.mapped_kind)
        osm = in_search(osm, query, distance, within)
        mapped = [mapped_value(row[0], row[1] if distance is not None else None) for row in db.execute(osm)]
    return BranchSearchResult(
        branches=[
            branch_value(row[0], row[1], row[3] if distance is not None else None)
            for row in db.execute(statement) if scope in row[2].allowed_uses
        ],
        radius_km=radius, is_sample=scope == "demo",
        mapped_places=mapped, osm_attribution=OSMAttribution() if mapped else None,
    )


@router.get("/retailer-locations/osm-export", response_class=StreamingResponse,
            responses={200: {"content": {"application/geo+json": {"schema": {"type": "object"}}}}})
def export_geography(country: CentralCountry, request: Request, db: DB):
    if request.app.state.settings.catalogue_scope != "live":
        raise ApiError("forbidden", 403)
    statement = osm_rows(country).add_columns(Retailer.display_name).order_by(
        RetailerLocation.osm_type, RetailerLocation.osm_id,
    )
    places = db.execute(statement).yield_per(500)

    def geojson():
        metadata = {"type": "FeatureCollection", "country": country,
                    "attribution": ATTRIBUTION, "attribution_url": COPYRIGHT, "license": LICENSE}
        yield json.dumps(metadata, ensure_ascii=False)[:-1] + ',"features":['
        for index, (place, organization_name) in enumerate(places):
            value = mapped_value(place, None).model_dump(
                mode="json", exclude={"latitude", "longitude", "distance_km"},
            )
            value.update(retailer_id=place.retailer_id, organization_name=organization_name)
            value.update({
                column: getattr(place, column)
                for column in ("administrative_area_1", "administrative_area_2", "administrative_area_3",
                               "neighborhood", "street_address", "postal_code", "formatted_address")
            })
            feature = {
                "type": "Feature", "id": f"{place.osm_type}/{place.osm_id}",
                "geometry": {"type": "Point", "coordinates": [place.longitude, place.latitude]},
                "properties": value,
            }
            yield ("," if index else "") + json.dumps(feature, ensure_ascii=False)
        yield "]}"

    return StreamingResponse(geojson(), media_type="application/geo+json", headers={
        "Content-Disposition": f'attachment; filename="ciclolocal-osm-{country.lower()}.geojson"',
    })
