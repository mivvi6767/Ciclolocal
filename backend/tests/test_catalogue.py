import csv
import io
import json
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import OPTIONAL, REQUIRED
from app.catalogue.ingest import import_bytes
from app.catalogue.legacy import SAMPLE_SOURCE
from app.catalogue.models import (
    DuplicateCandidate,
    ImportBatch,
    PackVariant,
    PriceObservation,
    RetailListing,
    Source,
)
from app.catalogue.normalize import gtin14, parse_price
from app.config import Settings
from app.routers import consumer
from app.seed import CATALOGUE_PATH, CATALOGUE_REFERENCE, seed

NOW = CATALOGUE_REFERENCE + timedelta(days=1)
PRODUCTS = "/api/v1/products"
RECOMMEND = "/api/v1/recommendations"
TAMARINDO = "sample-tamarindo"
INPUT = {
    "source_id": SAMPLE_SOURCE,
    "dataset_scope": "demo",
    "external_id": "000901",
    "product_name_es": "Toallas de algodón Archivo Demo",
    "brand": "Archivo Demo",
    "category": "disposable_pad",
    "variant_label": "Normal",
    "pack_quantity": "20",
    "unit_kind": "pad",
    "retailer": "Puesto Archivo Demo",
    "region_id": TAMARINDO,
    "price_crc": "1560",
    "currency": "CRC",
    "price_type": "regular",
    "availability": "in_stock",
    "observed_at": (NOW - timedelta(hours=1)).isoformat(),
    "availability_observed_at": (NOW - timedelta(hours=2)).isoformat(),
    "source_url": "",
    "access_type": "retail",
    "stock_units": "100",
    "pickup": "true",
    "delivery": "true",
    "tax_included": "true",
    "mandatory_fee_crc": "0",
}


@pytest.fixture(autouse=True)
def catalogue_clock(monkeypatch):
    monkeypatch.setattr(consumer, "utcnow", lambda: NOW)


def csv_bytes(*rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, sorted(REQUIRED | OPTIONAL))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def imported(db, *rows, apply=True, source=SAMPLE_SOURCE, scope="demo", locale=None):
    report = import_bytes(db, csv_bytes(*rows), source, scope, NOW, apply=apply, price_locale=locale)
    if apply:
        db.commit()
    return report


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def search(api, **params):
    response = api.get(PRODUCTS, params=params)
    assert response.status_code == 200, response.json()
    return response.json()


def test_seed_manifest_counts_and_idempotency(engine):
    manifest = json.loads(CATALOGUE_PATH.with_name("catalogue-manifest.json").read_text())
    with Session(engine) as db:
        expected = manifest["combined"]
        assert count(db, PackVariant) == expected["variants"]
        assert count(db, RetailListing) == expected["listings"]
        assert count(db, PriceObservation) == expected["observations"]
        seed(db, NOW)
        assert count(db, PriceObservation) == expected["observations"]


def test_dry_run_invalid_batch_and_repeat_preserve_ids(engine):
    valid = {**INPUT, "price_crc": "₡1.560"}
    with Session(engine) as db:
        before = count(db, PriceObservation)
        batches = count(db, ImportBatch)
        dry = imported(db, valid, apply=False, locale="es-CR")
        assert dry["counts"] == {"accepted": 1, "rejected": 0, "duplicates": 0}
        assert not dry["applied"] and count(db, PriceObservation) == before
        rejected = imported(db, valid, {**valid, "currency": "USD"}, locale="es-CR")
        assert not rejected["applied"] and rejected["errors"][0]["row"] == 3
        assert count(db, PriceObservation) == before and count(db, ImportBatch) == batches
        first = imported(db, valid, locale="es-CR")
        assert first["applied"] and count(db, PriceObservation) == before + 1
        repeat = imported(db, valid, locale="es-CR")
        assert repeat["applied"] and repeat["counts"]["duplicates"] == 1 and repeat["id"] == first["id"]
        assert count(db, PriceObservation) == before + 1 and count(db, ImportBatch) == batches + 1
        item = db.scalar(select(RetailListing).where(RetailListing.external_id == "000901"))
        offer = db.scalar(select(PriceObservation).where(PriceObservation.listing_id == item.id))
        assert item.external_id == "000901"
        assert offer.price_crc == 1560 and offer.original_price_text == "₡1.560"


@pytest.mark.parametrize(
    "text,locale", [("1.560", None), ("1,560", "es-CR"), ("-5", None), ("1,23", "en-US")]
)
def test_ambiguous_or_invalid_price_requires_review(text, locale):
    with pytest.raises(ValueError):
        parse_price(text, locale)


def test_localized_grouping_and_barcode_checks():
    assert parse_price("₡1,560", "en-US") == parse_price("₡1.560", "es-CR") == 1560
    assert gtin14("036000291452") == "00036000291452"
    with pytest.raises(ValueError, match="checksum"):
        gtin14("036000291453")


def test_missing_inputs_and_fuzzy_identity_do_not_merge(api, engine):
    missing = {**INPUT, "price_crc": "", "pack_quantity": "", "observed_at": ""}
    other = {
        **INPUT,
        "external_id": "000902",
        "product_name_es": "Toallas de algodón Archivos Demo",
        "pack_quantity": "10",
    }
    with Session(engine) as db:
        assert imported(db, missing, other)["applied"]
        assert count(db, DuplicateCandidate) > 0
    rows = search(api, q="algodon archivo")["listings"]
    assert len(rows) == 2 and len({row["canonical_product_id"] for row in rows}) == 2
    no_data = next(row for row in rows if row["price_crc"] is None)
    assert no_data["pack_quantity"] is no_data["unit_price_crc"] is no_data["price_observed_at"] is None
    assert no_data["price_status"] == "unknown"
    assert no_data["id"] not in {row["id"] for row in search(api, max_price_crc=5000)["listings"]}


def test_gtin_conflict_and_inconsistent_fields_reject_batch(engine):
    with Session(engine) as db:
        with_gtin = {**INPUT, "gtin": "036000291452"}
        assert imported(db, with_gtin)["applied"]
        incompatible = {**with_gtin, "external_id": "000902", "pack_quantity": "10"}
        result = imported(db, incompatible, {**INPUT, "reusable": "true"})
        assert result["counts"]["rejected"] == 2 and not result["applied"]
        for patch in (
            {"pack_quantity": "0"},
            {"price_crc": "0"},
            {"observed_at": "2026-11-27"},
            {"availability": "out_of_stock", "stock_units": "9"},
            {"source_id": "foreign"},
            {"dataset_scope": "research"},
            {"country_code": "US"},
        ):
            assert not imported(db, {**INPUT, **patch})["applied"]


def test_undated_row_identity_deduplicates_without_fabricating_time(engine):
    row = {**INPUT, "observed_at": "", "row_identity": "inventory-line-01"}
    with Session(engine) as db:
        assert imported(db, row)["applied"]
        assert imported(db, row)["counts"]["duplicates"] == 1
        assert not imported(db, {**row, "price_crc": "1650"})["applied"]
        item = db.scalar(select(RetailListing).where(RetailListing.external_id == INPUT["external_id"]))
        offer = db.scalar(select(PriceObservation).where(PriceObservation.listing_id == item.id))
        assert offer.observed_at is None


def test_product_api_filters_stable_cursor_and_like_unit_prices(api):
    filters = {
        "q": "Toallas de dia",
        "category": "disposable_pad",
        "region_id": TAMARINDO,
        "sort": "unit_price_asc",
    }
    first = search(api, limit=2, **filters)
    assert [Decimal(row["unit_price_crc"]) for row in first["listings"]] == [Decimal(78), Decimal(86)]
    assert len({row["variant_id"] for row in first["listings"]}) == 1
    next_page = search(api, limit=2, cursor=first["next_cursor"], **filters)
    assert next_page["listings"][0]["pack_quantity"] == 10
    assert next_page["listings"][0]["variant_id"] != first["listings"][0]["variant_id"]
    assert next_page["next_cursor"] is None
    assert search(api, max_price_crc=0, access_type="donated", reusable=True)["listings"]
    assert search(api, availability="out_of_stock")["listings"]
    for invalid in ({"cursor": "bad"}, {"limit": 101}, {"sort": "random"}, {"cursor": first["next_cursor"]}):
        assert api.get(PRODUCTS, params=invalid).status_code == 422


def test_stock_price_freshness_fees_and_documented_donation(api):
    expired = search(api, q="toallas regulares", region_id=TAMARINDO, category="disposable_pad")["listings"][
        0
    ]
    assert expired["price_status"] == "expired"
    stale = search(api, q="toallas nocturnas", region_id=TAMARINDO)["listings"][0]
    assert stale["price_status"] == "stale" and stale["stock_observation_status"] == "current"
    undated = search(api, q="toallas de tela ligeras", region_id=TAMARINDO)["listings"][0]
    assert undated["price_observed_at"] is None and undated["price_status"] == "unverified"
    online = search(api, q="tampones de dia")["listings"][0]
    assert online["region_id"] is None and online["availability"] == "unknown"
    reusable = {
        "region_id": TAMARINDO,
        "category": "reusable_pad",
        "quantity": 4,
        "budget_crc": 20000,
        "care_access": "yes",
    }
    result = api.post(RECOMMEND, json={**reusable, "pickup": "delivery_only"}).json()
    delivery = next(item for item in result["verify_first"] if "largas" in item["listing"]["name"]["es"])
    assert delivery["total_crc"] is None and delivery["pack_subtotal_crc"] == 3200
    assert "cost_incomplete" in delivery["reasons"]
    donation = api.post(RECOMMEND, json={**reusable, "category": "period_underwear", "quantity": 1}).json()
    free = next(item for item in donation["verify_first"] if item["listing"]["price_crc"] == 0)
    assert free["listing"]["conditions"] and "access_conditions" in free["reasons"]


def test_latest_history_corrections_and_saved_snapshot(api, engine, monkeypatch):
    with Session(engine) as db:
        assert imported(db, INPUT)["applied"]
    old = search(api, q="algodon archivo")["listings"][0]
    preferences = {"region_id": TAMARINDO, "category": "disposable_pad", "quantity": 25, "budget_crc": 4000}
    result = api.post(RECOMMEND, json=preferences).json()
    match = next(item for item in result["matches"] if item["listing"]["id"] == old["id"])
    assert match["packs_required"] == 2 and match["total_crc"] == 3120
    assert Decimal(match["listing"]["unit_price_crc"]) == Decimal(78)

    token = api.post("/api/v1/demo/session", json={"role": "consumer"}).json()["token"]
    access = {"Authorization": "Bearer " + token}
    response = api.post(
        "/api/v1/plans",
        headers=access,
        json={
            "client_request_id": str(uuid4()),
            "preferences": preferences,
        },
    )
    assert response.status_code == 201, response.json()
    plan = response.json()
    headers = {"Authorization": "Bearer " + plan["token"]}
    plan_url = "/api/v1/plans/" + plan["id"]
    assert api.get(plan_url).status_code == 401
    latest = {
        **INPUT,
        "observed_at": NOW.isoformat(),
        "price_crc": "1750",
        "external_observation_id": "00001",
    }
    with Session(engine) as db:
        assert imported(db, latest)["applied"]
        assert not imported(db, {**latest, "price_crc": "1700"})["applied"]
    newest = search(api, q="algodon archivo")["listings"][0]
    assert newest["price_crc"] == 1750
    correction = {
        **latest,
        "price_crc": "1800",
        "external_observation_id": "00002",
        "supersedes_id": newest["observation_id"],
    }
    with Session(engine) as db:
        assert imported(db, correction)["applied"]
        offers = list(db.scalars(select(PriceObservation).where(PriceObservation.listing_id == old["id"])))
        assert {row.price_crc for row in offers} == {1560, 1750, 1800}
    current = search(api, q="algodon archivo")["listings"][0]
    assert (
        current["price_crc"] == 1800
        and current["availability_observed_at"] == old["availability_observed_at"]
    )
    saved = api.get(plan_url, headers=headers).json()
    assert saved["result"] == plan["result"]
    assert not saved["snapshot_stale"]
    monkeypatch.setattr(consumer, "utcnow", lambda: NOW + timedelta(days=31))
    assert api.get(plan_url, headers=headers).json()["snapshot_stale"]


def test_newer_expired_promo_does_not_replace_a_valid_price(api, engine):
    ended = {
        **INPUT,
        "price_crc": "999",
        "price_type": "promo",
        "observed_at": (NOW - timedelta(minutes=10)).isoformat(),
        "promotion_expires_at": (NOW - timedelta(minutes=5)).isoformat(),
    }
    with Session(engine) as db:
        assert imported(db, INPUT, ended)["applied"]
    observed = search(api, q="algodon archivo")["listings"][0]
    assert observed["price_crc"] == 1560 and observed["price_status"] == "current"


def test_approved_sources_and_research_scope_isolated(api, engine):
    with Session(engine) as db:
        db.add_all(
            [
                Source(
                    id="other-seed",
                    dataset_scope="demo",
                    name="Pending fixture",
                    acquisition_method="fictional",
                    permission_status="pending",
                    allowed_uses=["demo"],
                ),
                Source(
                    id=SAMPLE_SOURCE,
                    dataset_scope="research",
                    name="Test only",
                    acquisition_method="manual_csv",
                    permission_status="approved",
                    allowed_uses=["research"],
                ),
            ]
        )
        db.commit()
        with pytest.raises(ValueError, match="not approved"):
            imported(db, {**INPUT, "source_id": "other-seed"}, source="other-seed")
        assert imported(
            db,
            {**INPUT, "dataset_scope": "research", "product_name_es": "Fictional research-only marker"},
            scope="research",
        )["applied"]
        research = db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "research"))
        db.execute(
            update(RetailListing)
            .where(RetailListing.dataset_scope == "research")
            .values(publication_status="published")
        )
        db.commit()
        assert research.dataset_scope == "research"
        listing_id = research.id
    assert not search(api, q="research-only marker")["listings"]
    assert api.get(PRODUCTS, params={"dataset_scope": "research"}).status_code == 422
    for route in (
        f"{PRODUCTS}/{listing_id}/listings",
        f"/api/v1/listings/{listing_id}/price-history",
        f"{PRODUCTS}/export",
    ):
        assert api.get(route).status_code == 404
    with Session(engine) as db:
        with pytest.raises(IntegrityError):
            db.execute(
                update(RetailListing)
                .where(RetailListing.dataset_scope == "research")
                .values(
                    variant_id=db.scalar(
                        select(PackVariant.id).where(PackVariant.dataset_scope == "demo").limit(1)
                    ),
                )
            )
        db.rollback()
        db.scalar(
            select(Source).where(Source.dataset_scope == "demo", Source.id == SAMPLE_SOURCE)
        ).permission_status = "rejected"
        db.commit()
    assert not search(api)["listings"]
    assert api.get("/ready").status_code == 503


def test_research_cli_uses_separate_database_and_no_public_runtime(settings):
    db = "postgresql://local.test/ciclolocal"
    research = "postgresql://local.test/ciclolocal_research"
    with pytest.raises(ValueError, match="not enabled"):
        Settings(database_url=db, catalogue_research_database_url=research).catalogue_import_url("research")
    local = Settings(
        app_env="local", demo_mode=False, database_url=db, catalogue_research_database_url=research
    )
    assert local.catalogue_import_url("research").database == "ciclolocal_research"
    with pytest.raises(ValueError, match="distinct"):
        Settings(demo_mode=False, database_url=db, catalogue_research_database_url=db).catalogue_import_url(
            "research"
        )
    production = Settings(
        app_env="production",
        demo_mode=False,
        database_url=db,
        catalogue_research_database_url=research,
        allowed_origins="https://local.test",
    )
    with pytest.raises(ValueError, match="not enabled"):
        production.catalogue_import_url("research")
