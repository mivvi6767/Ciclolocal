from sqlalchemy import select

from app.catalogue.models import Retailer, RetailerLocation, Source
from app.geography import location_value
from app.schemas import RetailerBranch


def branch_rows(scope, country):
    statement = (
        select(RetailerLocation, Retailer, Source)
        .join(
            Retailer,
            (Retailer.dataset_scope == RetailerLocation.dataset_scope)
            & (Retailer.id == RetailerLocation.retailer_id),
        )
        .join(Source, (Source.dataset_scope == Retailer.dataset_scope) & (Source.id == Retailer.source_id))
        .where(
            RetailerLocation.dataset_scope == scope,
            RetailerLocation.country_code == country,
            Source.permission_status == "approved",
        )
    )
    if scope == "live":
        statement = statement.where(
            Source.reviewed_at.is_not(None),
            Source.attribution.is_not(None),
            Source.country_code == country,
            Source.acquisition_method.not_in(("fictional", "openstreetmap")),
        )
    else:
        statement = statement.where(Source.acquisition_method == "fictional")
    return statement


def branch_value(branch, retailer, distance=None):
    return location_value(
        RetailerBranch,
        branch,
        distance,
        retailer_id=retailer.id,
        retailer_name=retailer.display_name,
        branch_name=branch.branch_name,
    )


def approved_google_matches(db, country, ids):
    if not ids:
        return {}
    statement = (
        select(RetailerLocation.google_place_id, RetailerLocation.id, Source)
        .join(
            Retailer,
            (Retailer.dataset_scope == RetailerLocation.dataset_scope)
            & (Retailer.id == RetailerLocation.retailer_id),
        )
        .join(Source, (Source.dataset_scope == Retailer.dataset_scope) & (Source.id == Retailer.source_id))
        .where(
            RetailerLocation.dataset_scope == "live",
            RetailerLocation.country_code == country,
            RetailerLocation.google_place_id.in_(ids),
            RetailerLocation.location_verified_at.is_not(None),
            Source.country_code == country,
            Source.permission_status == "approved",
            Source.reviewed_at.is_not(None),
            Source.attribution.is_not(None),
            Source.acquisition_method.not_in(("fictional", "openstreetmap")),
        )
    )
    matches = {}
    conflicts = set()
    for google_id, location_id, source in db.execute(statement):
        if "live" not in source.allowed_uses:
            continue
        if google_id in matches:
            conflicts.add(google_id)
        matches[google_id] = location_id
    return {google_id: id_ for google_id, id_ in matches.items() if google_id not in conflicts}
