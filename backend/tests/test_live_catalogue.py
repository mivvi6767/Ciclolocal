import csv
import io
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import REQUIRED
from app.catalogue.ingest import import_bytes
from app.catalogue.models import (
    AvailabilityObservation,
    CommunityProgram,
    IngestionRun,
    PartnershipInquiry,
    PriceObservation,
    RetailListing,
    Source,
)
from app.config import Settings
from app.ingestion.collector import acquire, run_collection
from app.ingestion.firecrawl import FetchError, approved_url
from app.ingestion.registry import ReviewedSource, register_candidates, review_source
from app.main import create_app
from app.models import DemandSignal, utcnow
from app.services.google_places import GooglePlaces, GoogleSearch, NearbyRequest

PAGE = "https://retailer.example.org/products/pads"
NOW = datetime(2026, 8, 5, tzinfo=UTC)
PARTNER = {
    "name": "Example Reviewer",
    "organization": "Fictional Group",
    "email": "contact@example.org",
    "country": "CR",
    "partner_type": "ngo",
    "message": "Fictional test inquiry for local distribution.",
    "consent": True,
}


def review(db, *, source_id="fixture-shop", country="CR", method="firecrawl"):
    config = None
    if method == "firecrawl":
        config = {
            "pages": [
                {
                    "url": PAGE,
                    "category": "disposable_pad",
                    "expected_name": "Fixture Pads 20",
                    "pack_quantity": 20,
                    "currencies": ["CRC", "USD"],
                }
            ]
        }
    review_source(
        db,
        ReviewedSource(
            id=source_id,
            country_code=country,
            name="Fixture retailer",
            homepage="https://retailer.example.org/",
            terms_url="https://retailer.example.org/terms",
            acquisition_method=method,
            config=config,
            reviewer="Fixture reviewer",
            reviewed_at=NOW,
            attribution="Fixture data",
            notes="Synthetic fixture for tests.",
        ),
        NOW,
    )
    db.flush()
    source = db.get(Source, ("live", source_id))
    source.enabled = config is not None
    db.commit()


def settings_live(settings, **changes):
    return settings.model_copy(update={"dataset_scope": "live", **changes})


def csv_bytes(now, **changes):
    row = dict.fromkeys(REQUIRED, "")
    row.update(
        source_id="fixture-file",
        dataset_scope="live",
        external_id="fixture-20",
        product_name_es="Fixture Pads 20",
        category="disposable_pad",
        unit_kind="pad",
        retailer="Fixture Retailer",
        pack_quantity="20",
        country_code="PA",
        locality_id="3703443",
        coverage_scope="branch",
        store_reference="Fixture store",
        price_amount="4.125",
        mandatory_fee_amount="0",
        currency="USD",
        price_type="regular",
        availability="in_stock",
        stock_units="500",
        pickup="true",
        tax_included="true",
        observed_at=now.isoformat(),
        availability_observed_at=now.isoformat(),
        source_url=PAGE,
        access_type="retail",
    )
    row.update(changes)
    file = io.StringIO(newline="")
    writer = csv.DictWriter(file, fieldnames=sorted(row))
    writer.writeheader()
    writer.writerow(row)
    return file.getvalue().encode()


def run_csv(db, now, data=None, apply=True):
    return import_bytes(db, data or csv_bytes(now), "fixture-file", "live", now, apply=apply)


def test_live_catalogue_plans_budget_and_market(engine, settings, api):
    now = utcnow() - timedelta(minutes=2)
    with Session(engine) as db:
        review(db, source_id="fixture-file", country="PA", method="manual_csv")
        assert not run_csv(db, now, apply=False)["applied"]
        result = run_csv(db, now)
        assert result["applied"], result
        assert run_csv(db, now)["counts"]["duplicates"] == 1
        assert run_csv(db, now, csv_bytes(now, price_amount="-10"))["counts"]["rejected"] == 1
        older = now - timedelta(days=2)
        assert run_csv(db, now, csv_bytes(older, price_amount="5.00", stock_units="100"))["applied"]
        db.commit()
        assert db.scalar(select(func.count()).select_from(AvailabilityObservation)) == 2

    with TestClient(create_app(settings_live(settings))) as live:
        assert live.get("/ready").status_code == 200
        catalog = live.get("/api/v1/products", params={"country": "PA", "locality_id": "3703443"}).json()
        assert catalog["dataset_scope"] == "live" and catalog["regions"] == []
        (row,) = catalog["listings"]
        assert row["currency"] == "USD" and Decimal(row["price_amount"]) == Decimal("4.125")
        assert row["price_crc"] is None and row["stock_units"] == 500
        assert not live.get("/api/v1/products", params={"country": "GT"}).json()["listings"]
        assert not live.get("/api/v1/products", params={"country": "PA", "free_only": True}).json()[
            "listings"
        ]
        assert api.get("/api/v1/products").json()["is_sample"] is True
        assert row["id"] not in {item["id"] for item in api.get("/api/v1/products").json()["listings"]}

        preferences = {
            "access_area": {"country": "PA", "locality_id": "3703443"},
            "quantity": 25,
            "category": "disposable_pad",
            "budget_input": {"amount": "9.00", "currency": "USD"},
        }
        result = live.post("/api/v1/recommendations", json=preferences).json()
        (option,) = result["matches"]
        assert option["packs_required"] == 2 and Decimal(option["total_amount"]) == Decimal("8.25")
        assert option["total_crc"] is None
        no_limit = {key: value for key, value in preferences.items() if key != "budget_input"}
        assert live.post("/api/v1/recommendations", json=no_limit).json()["matches"]
        preferences["budget_input"]["currency"] = "PAB"
        unsupported = live.post("/api/v1/recommendations", json=preferences).json()
        assert unsupported["budget_conversion_unavailable"] and not unsupported["matches"]
        no_coverage = live.post("/api/v1/recommendations", json={"access_area": {"country": "BZ"}}).json()
        assert (
            no_coverage["discovery_outcome"] == "limited_coverage" and no_coverage["outcome"] == "uncertain"
        )

        assert live.post("/api/v1/demo/session", json={"role": "consumer"}).status_code == 403
        token = live.post("/api/v1/sessions", json={"role": "consumer"}).json()["token"]
        saved = live.post(
            "/api/v1/plans",
            json={"client_request_id": str(uuid4()), "preferences": preferences},
            headers={"Authorization": f"Bearer {token}"},
        ).json()
        url = "/api/v1/plans/" + saved["id"]
        recovery = {"Authorization": "Bearer " + saved["token"]}
        assert live.get(url, headers=recovery).status_code == 200
        assert api.get(url, headers=recovery).status_code == 404
        assert (
            live.post(
                "/api/v1/demand", headers=recovery, json={"plan_id": saved["id"], "consent": True}
            ).status_code
            == 403
        )

        token = live.post("/api/v1/sessions", json={"role": "business"}).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        overview = live.get(
            "/api/v1/analytics/overview", params={"mode": "live", "country": "PA"}, headers=headers
        )
        assert overview.status_code == 200, overview.json()
        assert overview.json()["metrics"]["listings"] == 1 and overview.json()["metrics"]["requests"] is None
        assert all(not item["is_sample"] for item in overview.json()["supply"])
        assert (
            live.get("/api/v1/analytics/overview", params={"mode": "demo"}, headers=headers).status_code
            == 403
        )

    with Session(engine) as db:
        assert (
            db.scalar(
                select(func.count()).select_from(DemandSignal).where(DemandSignal.plan_id == saved["id"])
            )
            == 0
        )


def provider_page(url=PAGE, price="2.4500", currency="USD", status=200):
    product = {
        "@type": "Product",
        "name": "Fixture Pads 20",
        "offers": {"@type": "Offer", "price": price, "priceCurrency": currency},
    }
    html = '<script type="application/ld+json">' + json.dumps(product) + "</script>"
    return httpx.Response(
        200,
        json={
            "success": True,
            "data": {
                "rawHtml": html,
                "metadata": {
                    "url": url,
                    "statusCode": status,
                    "creditsUsed": 1,
                },
            },
        },
    )


def test_collector_retry_refresh_and_failed_url(engine, settings):
    enabled = Settings(
        app_env="test", dataset_scope="live", ingestion_enabled=True, firecrawl_api_key="test-secret"
    )
    replies = iter(
        (
            httpx.Response(429, headers={"Retry-After": "2"}),
            provider_page(),
            provider_page(),
            provider_page(price="2.7500"),
            provider_page(url="https://other.invalid/path"),
        )
    )
    calls = []

    def send(request):
        calls.append(request.url)
        assert request.url.host == "api.firecrawl.dev"
        assert json.loads(request.content)["formats"] == ["rawHtml"]
        return next(replies)

    waits = []
    with (
        Session(engine, expire_on_commit=False) as db,
        httpx.Client(transport=httpx.MockTransport(send)) as http,
    ):
        register_candidates(db)
        db.commit()
        assert {
            item for item in db.scalars(select(Source.country_code).where(Source.dataset_scope == "live"))
        } == {
            "BZ",
            "GT",
            "HN",
            "SV",
            "NI",
            "CR",
            "PA",
        }
        assert run_collection(db, enabled, source_id="walmart-cr", mode="offline")["pages"] == 0
        assert not calls
        review(db)
        options = dict(
            source_id="fixture-shop",
            http=http,
            preflight=lambda *_: None,
            pause=waits.append,
            clock=lambda: NOW,
        )
        assert run_collection(db, settings_live(settings), **options)["status"] == "disabled"
        assert (
            run_collection(
                db, enabled.model_copy(update={"firecrawl_api_key": settings.firecrawl_api_key}), **options
            )["status"]
            == "missing_firecrawl_key"
        )
        assert run_collection(db, enabled, mode="offline", **options)["pages"] == 1
        assert not calls
        first = run_collection(db, enabled, **options)
        assert first["counts"] == {"inserted": 1} and len(calls) == 2 and waits == [2]
        assert first["estimated_credits"] == 4 and first["reported_credits"] == 1
        assert run_collection(db, enabled, **options)["counts"] == {"duplicate": 1}
        options["clock"] = lambda: NOW + timedelta(days=1)
        assert run_collection(db, enabled, **options)["counts"] == {"inserted": 1}
        options["clock"] = lambda: NOW + timedelta(days=2)
        assert run_collection(db, enabled, **options)["counts"] == {"provider_redirect": 1}
        source = db.get(Source, ("live", "fixture-shop"))
        assert source.last_success_at.date() == (NOW + timedelta(days=1)).date()
        offers = db.scalars(select(PriceObservation).where(PriceObservation.dataset_scope == "live")).all()
        assert sorted(row.price_amount for row in offers) == [Decimal("2.45"), Decimal("2.75")]
        listing = db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "live"))
        assert listing.coverage_scope == "online" and listing.stock_units is None
        assert listing.availability == "unknown"


def test_migration_dsn_matches_existing_project_and_uses_session_connection():
    from pydantic import SecretStr

    project = "https://testproject.supabase.co"
    config = Settings(
        app_env="test",
        supabase_url=project,
        database_url="postgresql://postgres.testproject@aws-0-example.pooler.supabase.com:6543/postgres",
        migration_database_url="postgresql://postgres@db.testproject.supabase.co:5432/postgres",
    )
    assert config.migration_db_url.query["sslmode"] == "require"
    assert config.migration_db_url.port == 5432
    with pytest.raises(ValueError, match="direct or session"):
        _ = config.model_copy(update={"migration_database_url": None}).migration_db_url
    with pytest.raises(ValueError, match="does not match"):
        _ = config.model_copy(
            update={
                "migration_database_url": SecretStr(
                    "postgresql://postgres@db.different.supabase.co:5432/postgres"
                )
            }
        ).migration_db_url


def test_collector_budget_network_dry_run_and_overlap(engine):
    settings = Settings(
        app_env="test",
        dataset_scope="live",
        ingestion_enabled=True,
        firecrawl_api_key="test",
        ingestion_daily_credits=2,
    )
    network = []

    def send(request):
        network.append(request)
        return provider_page()

    with (
        Session(engine, expire_on_commit=False) as db,
        httpx.Client(transport=httpx.MockTransport(send)) as http,
    ):
        review(db)
        options = dict(source_id="fixture-shop", http=http, preflight=lambda *_: None, clock=lambda: NOW)
        assert run_collection(db, settings, mode="network", **options)["counts"] == {"validated": 1}
        assert not db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "live"))
        assert run_collection(db, settings, **options)["status"] == "credit_cap"
        assert len(network) == 1
        assert acquire(db, str(uuid4()), NOW)
        assert run_collection(db, settings, **options)["status"] == "overlap"
        assert db.scalar(select(func.count()).select_from(IngestionRun)) == 2


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1/products/a",
        "https://shop.test/a",
        "https://shop.com/%2e%2e/a",
        "https://shop.com/a?redirect=elsewhere",
        "http://shop.com/a",
    ],
)
def test_disallow_unsafe_source_urls(url):
    with pytest.raises(ValueError):
        approved_url(url)


def test_origin_failure_never_calls_provider(engine):
    settings = Settings(
        app_env="test", dataset_scope="live", ingestion_enabled=True, firecrawl_api_key="mock"
    )
    with (
        Session(engine, expire_on_commit=False) as db,
        httpx.Client(
            transport=httpx.MockTransport(
                lambda _: pytest.fail("Provider must not be called after origin redirect")
            )
        ) as http,
    ):
        review(db)

        def redirect(*_):
            raise FetchError("origin_redirect")

        out = run_collection(db, settings, http=http, preflight=redirect, clock=lambda: NOW)
        assert out["counts"] == {"origin_redirect": 1} and out["estimated_credits"] == 0


def test_community_and_inquiries_are_scoped(engine, settings, api):
    now = utcnow()
    with Session(engine) as db:
        review(db, source_id="reviewed-community", method="manual_csv")
        for id_, status, end in (
            ("active", "published", None),
            ("past", "published", now - timedelta(days=1)),
            ("review", "pending", None),
        ):
            db.add(
                CommunityProgram(
                    id=id_,
                    dataset_scope="live",
                    source_id="reviewed-community",
                    name="Fixture program",
                    organization="Fixture NGO",
                    country="CR",
                    source_url=PAGE,
                    access_type="donated",
                    verified_at=now,
                    status=status,
                    ends_at=end,
                    details={
                        "products": ["disposable_pad"],
                        "eligibility": "Fixture rules",
                        "method": "Fixture pickup",
                    },
                )
            )
        db.commit()
    with TestClient(create_app(settings_live(settings))) as client:
        directory = client.get("/api/v1/community-resources").json()
        assert [item["id"] for item in directory["programs"]] == ["active"]
        assert api.get("/api/v1/community-resources").json()["programs"] == []
        endpoint = "/api/v1/partnership-inquiries"
        assert client.get(endpoint).status_code == 405
        assert client.post(endpoint, json={**PARTNER, "consent": False}).status_code == 422
        assert client.post(endpoint, json={**PARTNER, "website": "spam"}).json() == {"received": True}
        assert client.post(endpoint, json=PARTNER).status_code == 201
        assert api.post(endpoint, json=PARTNER).status_code == 503
        assert (
            client.post(
                "/api/v1/localities/google",
                json={"country": "CR", "query": "San", "session_token": str(uuid4())},
            ).json()["status"]
            == "disabled"
        )
    with Session(engine) as db:
        (inquiry,) = db.scalars(select(PartnershipInquiry)).all()
        assert inquiry.notice_version and inquiry.organization == PARTNER["organization"]


@pytest.mark.anyio
async def test_google_uses_scoped_masks_and_store_suggestions():
    def send(request):
        data = json.loads(request.content)
        assert request.headers.get("x-goog-api-key") == "backend-only"
        assert request.headers.get("x-goog-fieldmask")
        if request.url.path.endswith(":autocomplete"):
            assert data["includedRegionCodes"] == ["pa"] and data["sessionToken"]
            return httpx.Response(
                200,
                json={
                    "suggestions": [
                        {"placePrediction": {"placeId": "mock-place", "text": {"text": "Panamá"}}}
                    ]
                },
            )
        assert request.url.path.endswith(":searchNearby")
        assert data["locationRestriction"]["circle"]["radius"] == 50000
        return httpx.Response(
            200,
            json={
                "places": [
                    {
                        "id": "mock-1",
                        "displayName": {"text": "Fixture shop"},
                        "addressComponents": [{"types": ["country"], "shortText": "PA"}],
                    },
                    {
                        "id": "mock-2",
                        "displayName": {"text": "Elsewhere"},
                        "addressComponents": [{"types": ["country"], "shortText": "CR"}],
                    },
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
        service = GooglePlaces("backend-only", client)
        results = await service.autocomplete(
            GoogleSearch(country="PA", query="Pana", session_token=uuid4()), "es"
        )
        assert results[0].id == "mock-place"
        stores = await service.nearby(
            NearbyRequest(country="PA", latitude=8, longitude=-80, radius_km=50), "es"
        )
        assert len(stores) == 1 and stores[0].availability == "unknown"
