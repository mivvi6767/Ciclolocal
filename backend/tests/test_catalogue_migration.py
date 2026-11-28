import json
import os
from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import MetaData, Table, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command
from app.catalogue.models import RetailerLocation, RetailListing
from app.config import Settings
from app.database import make_engine
from app.main import create_app
from app.models import CatalogRecord, SavedPlan, utcnow
from app.schemas import ConsumerPlanRequest
from app.seed import FIXTURE_PATH, seed
from app.services.plans import digest, plan_token


@pytest.fixture(params=["sqlite", "postgresql"])
def migration_url(request, tmp_path):
    if request.param == "sqlite":
        yield f"sqlite:///{(tmp_path / 'upgrade.sqlite').as_posix()}"
        return
    value = os.getenv("CICLOLOCAL_MIGRATION_TEST_URL")
    if not value:
        pytest.skip("Set CICLOLOCAL_MIGRATION_TEST_URL to an isolated development PostgreSQL target")
    url = make_url(value)
    if url.host not in ("localhost", "127.0.0.1", "::1"):
        pytest.fail("Run the PostgreSQL migration fixture on a local test connection")
    engine = make_engine(url)
    schema = "ciclolocal_test_" + uuid4().hex
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        yield url.update_query_dict({"options": f"-csearch_path={schema}"}).render_as_string(hide_password=False)
    finally:
        with engine.begin() as connection:
            connection.exec_driver_sql(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        engine.dispose()


def test_upgrade_from_0001_keeps_existing_listing_and_plan_contract(migration_url, monkeypatch):
    url = migration_url
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.delenv("MIGRATION_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("LOCATION_PROVIDER", "google")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "0001")
    engine = make_engine(url)
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    sample = next(row for row in fixture["listings"] if row["id"] == "sample-sc-daily")
    listing = {
        **{name: value for name, value in sample.items() if name != "verified_days_ago"},
        "is_sample": True,
        "verified_at": (utcnow() - timedelta(days=2)).isoformat(),
    }
    saved_id = str(uuid4())
    request = ConsumerPlanRequest(
        client_request_id=uuid4(),
        preferences={
            "region_id": "sample-santa-cruz",
            "product_preference": "disposable",
            "budget_crc": 2000,
            "quantity": 8,
        },
    ).model_dump(mode="json")
    for field in (
        "category",
        "access_area",
        "budget_input",
        "cost_basis",
        "categories",
        "reusability",
        "free_only",
        "display_currency",
        "discovery_channel",
    ):
        request["preferences"].pop(field)
    snapshot = {
        "preferences": request["preferences"],
        "result": {
            "matches": [
                {
                    "listing": listing,
                    "packs_required": 1,
                    "total_crc": 1750,
                    "stock_status": "available",
                    "reasons": ["budget_fit"],
                    "is_sample": True,
                }
            ],
            "over_budget": [],
            "verify_first": [],
            "community": [],
            "alternatives": [],
            "outcome": "matched",
            "is_sample": True,
        },
    }
    with Session(engine) as db:
        db.add(CatalogRecord(kind="region", id="sample-santa-cruz", data=fixture["regions"][0]))
        for row in fixture["listings"]:
            legacy = dict(row)
            days = legacy.pop("verified_days_ago")
            legacy["verified_at"] = (
                (utcnow() - timedelta(days=days)).isoformat() if days is not None else None
            )
            db.add(CatalogRecord(kind="listing", id=row["id"], data=legacy))
        session_token = token_urlsafe(32)
        actor_id = str(uuid4())
        metadata = MetaData()
        connection = db.connection()
        old_sessions = Table("demo_sessions", metadata, autoload_with=connection)
        old_plans = Table("saved_plans", metadata, autoload_with=connection)
        db.execute(old_sessions.insert().values(id=actor_id, role="consumer",
                   token_hash=digest(session_token), created_at=utcnow()))
        token = plan_token(session_token, "consumer", saved_id)
        db.execute(
            old_plans.insert().values(
                id=saved_id,
                owner_id=actor_id,
                created_at=utcnow(),
                kind="consumer",
                client_request_id=request["client_request_id"],
                request_hash=digest(json.dumps(request, sort_keys=True)),
                token_hash=digest(token),
                data=snapshot,
            )
        )
        db.commit()

    command.upgrade(config, "0004")
    with engine.begin() as conn:
        conn.execute(text("UPDATE catalogue_listings SET coverage_scope='branch', store_reference='Recorded store', "
                          "locality_id='3621607' WHERE dataset_scope='demo' AND id=:listing"), {"listing":listing["id"]})
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.check(config)
    with Session(engine) as db:
        found = db.get(RetailListing, {"id": listing["id"], "dataset_scope": "demo"})
        assert found.legacy_product_id == listing["product_id"]
        assert found.region_id == "sample-santa-cruz"
        branch = db.get(RetailerLocation, ("demo", found.retailer_location_id))
        assert branch.branch_name == "Recorded store" and branch.locality_id == "3621607"
        assert branch.latitude is None and branch.longitude is None and branch.location_verified_at is None
        assert db.get(RetailListing, ("demo", "sample-ni-disposable")).retailer_location_id is None
        two = db.scalars(
            select(RetailListing).where(
                RetailListing.id.in_(["sample-ni-disposable", "sample-li-disposable"])
            )
        ).all()
        assert len(two) == 2 and len({item.variant_id for item in two}) == 1
        assert db.get(SavedPlan, saved_id).data == snapshot
        assert db.get(SavedPlan, saved_id).dataset_scope == "demo"
        seed(db, utcnow())

    with TestClient(create_app(Settings(app_env="test", database_url=url, ai_enabled=False))) as client:
        reply = client.get("/api/v1/products", params={"region_id": "sample-santa-cruz"})
        assert reply.status_code == 200
        projected = next(row for row in reply.json()["listings"] if row["id"] == listing["id"])
        assert projected["product_id"] == listing["product_id"] and projected["price_crc"] == 1750
        assert projected["canonical_product_id"] and projected["observation_id"]
        old = client.get(f"/api/v1/plans/{saved_id}", headers={"Authorization": f"Bearer {token}"})
        assert old.status_code == 200
        assert old.json()["result"]["matches"][0]["listing"]["observation_id"] is None
        retry = client.post(
            "/api/v1/plans", json=request, headers={"Authorization": f"Bearer {session_token}"}
        )
        assert retry.status_code == 201 and retry.json()["token"] == token and retry.json()["id"] == saved_id
    engine.dispose()
