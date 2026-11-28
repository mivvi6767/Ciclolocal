import json
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_engine
from app.models import CatalogRecord, utcnow
from app.schemas import DemandBucket, Listing, Material, Region, Supplier
from app.services.plans import insert_once, local_month

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "data" / "seed" / "demo.json"


def seed(db: Session, now: datetime) -> None:
    content = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    valid_regions = {row["id"] for row in content["regions"]}
    valid_suppliers = {row["id"] for row in content["suppliers"]}

    def put(kind: str, id_: str, data: dict):
        insert_once(db, CatalogRecord, {"kind": kind, "id": id_, "data": data}, ["kind", "id"])

    for key, kind, schema in (
        ("regions", "region", Region),
        ("listings", "listing", Listing),
        ("suppliers", "supplier", Supplier),
        ("lots", "lot", Material),
    ):
        for row in content[key]:
            if "verified_days_ago" in row:
                days = row.pop("verified_days_ago")
                row["verified_at"] = now - timedelta(days=days) if days is not None else None
            if "region_id" in row and row["region_id"] not in valid_regions:
                raise ValueError("Missing seed region")
            if "supplier_id" in row and row["supplier_id"] not in valid_suppliers:
                raise ValueError("Missing seed supplier")
            item = schema.model_validate(row)
            put(kind, item.id, item.model_dump(mode="json"))

    year, month = map(int, local_month(now).split("-"))
    for baseline in content["baseline"]:
        period_num = year * 12 + month - 1 - baseline["months_ago"]
        period_year, zero_based_month = divmod(period_num, 12)
        period = f"{period_year:04d}-{zero_based_month + 1:02d}"
        groups = [
            DemandBucket(period=period, status="reported", **row).model_dump(mode="json")
            for row in baseline["groups"]
        ]
        put("demand_baseline", period, {"groups": groups, "is_sample": True})
    db.commit()


def main():
    settings = Settings()
    if not settings.demo_mode or not settings.db_url:
        raise SystemExit("Set DEMO_MODE=true and DATABASE_URL before seeding")
    with Session(make_engine(settings.db_url)) as db:
        seed(db, utcnow())
    print("Fictional fixtures seeded.")


if __name__ == "__main__":
    main()
