from fastapi import APIRouter, Request

from app.catalogue.locations import branch_rows, branch_value
from app.catalogue.models import RetailerLocation
from app.dependencies import DB
from app.geography import GeoSearch, name_filters, requested_center, spatial_expressions
from app.schemas import Contract, RetailerBranch

router = APIRouter()


class BranchSearchResult(Contract):
    branches: list[RetailerBranch]
    radius_km: int | None = None
    is_sample: bool


@router.post("/retailer-locations/search", response_model=BranchSearchResult)
def retailer_locations(query: GeoSearch, request: Request, db: DB):
    settings = request.app.state.settings
    scope = settings.catalogue_scope
    center, radius = requested_center(query, settings)
    distance, within = spatial_expressions(db, RetailerLocation, center, radius)
    statement = branch_rows(scope, query.country).where(*name_filters(RetailerLocation, query))
    if within is not None:
        statement = statement.where(within)
    elif query.locality_id:
        statement = statement.where(RetailerLocation.locality_id == query.locality_id)
    if distance is not None:
        statement = statement.add_columns(distance).order_by(distance.asc().nulls_last())
    statement = statement.order_by(RetailerLocation.id).limit(query.limit)
    return BranchSearchResult(
        branches=[
            branch_value(row[0], row[1], row[3] if distance is not None else None)
            for row in db.execute(statement)
            if scope in row[2].allowed_uses
        ],
        radius_km=radius,
        is_sample=scope == "demo",
    )
