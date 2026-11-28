import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.catalogue.ingest import import_bytes
from app.catalogue.legacy import SAMPLE_SOURCE, seed_listing, seed_source
from app.config import Settings
from app.database import make_engine
from app.market.contracts import PublicCohort
from app.market.service import budget_count
from app.models import CatalogRecord, utcnow
from app.schemas import DemandBucket, Material, Region, Supplier
from app.services.plans import insert_once, local_month

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "data" / "seed" / "demo.json"
CATALOGUE_PATH = FIXTURE_PATH.with_name("catalogue-demo.csv")
MARKET_PATH = FIXTURE_PATH.with_name("market-demo.json")
CATALOGUE_REFERENCE = datetime(2026, 11, 27, 18, tzinfo=UTC)


def seed(db: Session, now: datetime) -> None:
    content = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    valid_regions = {row["id"] for row in content["regions"]}
    valid_suppliers = {row["id"] for row in content["suppliers"]}

    def put(kind: str, id_: str, data: dict):
        insert_once(db, CatalogRecord, {"kind": kind, "id": id_, "data": data}, ["kind", "id"])

    for key, kind, schema in (
        ("regions", "region", Region),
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

    seed_source(db, now)
    for row in content["listings"]:
        if row["region_id"] not in valid_regions:
            raise ValueError("Missing seed listing region")
        days = row["verified_days_ago"]
        verified = now - timedelta(days=days) if days is not None else None
        seed_listing(db, row, verified, now)
    imported = import_bytes(
        db,
        CATALOGUE_PATH.read_bytes(),
        SAMPLE_SOURCE,
        "demo",
        CATALOGUE_REFERENCE,
        apply=True,
    )
    if not imported["applied"]:
        raise ValueError(f"Catalogue seed failed validation: {imported['errors']}")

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
    for row in json.loads(MARKET_PATH.read_text(encoding="utf-8")):
        period_number = year * 12 + month - 1 - row.pop("months_ago")
        period_year, period_month = divmod(period_number, 12)
        period = f"{period_year:04d}-{period_month + 1:02d}"
        budgets = [budget_count(**item) for item in row.pop("budgets")]
        cell = PublicCohort(
            **row,
            period=period,
            requests=sum(row["outcomes"].values()),
            budgets=budgets,
            basis="fictional_baseline",
        )
        put(
            "market_baseline",
            f"{period}:{cell.country}:{cell.region.id}:{cell.category}",
            cell.model_dump(mode="json"),
        )
    db.commit()


def main():
    settings = Settings()
    if settings.catalogue_scope != "demo" or not settings.db_url:
        raise SystemExit("Set DATASET_SCOPE=demo and DATABASE_URL before seeding")
    with Session(make_engine(settings.db_url)) as db:
        seed(db, utcnow())
    print("Fictional fixtures seeded.")


if __name__ == "__main__":
    main()
