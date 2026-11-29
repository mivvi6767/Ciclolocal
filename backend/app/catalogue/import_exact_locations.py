"""Review Google Place IDs for documented branches. Coordinates use independent evidence."""

import argparse
import asyncio
import json
import re

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue.models import Retailer, RetailerLocation, Source
from app.config import Settings
from app.database import make_engine
from app.models import utcnow
from app.services.google_places import GooglePlaces


async def review(settings, limit, branch_id=None, confirmed_id=None):
    key = settings.google_places_api_key.get_secret_value()
    if not settings.google_places_enabled or not key:
        return {"status": "disabled", "matches": {}, "updated": 0}
    engine = make_engine(settings.db_url)
    if engine is None:
        raise ValueError("The configured database is required")
    try:
        async with httpx.AsyncClient(timeout=8, trust_env=False) as http:
            provider = GooglePlaces(key, http)
            with Session(engine) as db:
                statement = (select(RetailerLocation, Retailer.display_name)
                    .join(Retailer, (Retailer.id == RetailerLocation.retailer_id)
                          & (Retailer.dataset_scope == RetailerLocation.dataset_scope))
                    .join(Source, (Source.id == Retailer.source_id) & (Source.dataset_scope == Retailer.dataset_scope))
                    .where(RetailerLocation.dataset_scope == "preview", Source.permission_status != "rejected",
                           Source.collection_status == "permitted", RetailerLocation.location_verified_at <= utcnow(),
                           RetailerLocation.street_address.is_not(None), RetailerLocation.location_source_url.is_not(None),
                           RetailerLocation.google_place_id.is_(None))
                    .order_by(RetailerLocation.id).limit(limit))
                if branch_id:
                    statement = statement.where(RetailerLocation.id == branch_id)
                matches = {}
                updated = 0
                for branch, name in db.execute(statement).all():
                    location = branch.formatted_address or ", ".join(part for part in (
                        branch.street_address, branch.locality, branch.administrative_area_1, branch.country_code,
                    ) if part)
                    ids = await provider.branch_place_ids(branch.country_code, f"{name}, {location}")
                    matches[branch.id] = ids
                    if confirmed_id in ids:
                        branch.google_place_id = confirmed_id
                        branch.updated_at = utcnow()
                        updated += 1
                if confirmed_id:
                    if updated != 1:
                        raise ValueError("The confirmed ID did not match the selected eligible branch")
                    db.commit()
                return {"status": "reviewed", "matches": matches, "updated": updated}
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, choices=range(1, 26), default=5, metavar="1..25")
    parser.add_argument("--branch-id")
    parser.add_argument("--place-id")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply != bool(args.place_id) or (args.apply and (
        not args.branch_id or not re.fullmatch(r"[A-Za-z0-9_-]{8,255}", args.place_id)
    )):
        parser.error("--apply requires one --branch-id and a manually verified --place-id")
    try:
        result = asyncio.run(review(Settings(), args.limit, args.branch_id, args.place_id))
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
