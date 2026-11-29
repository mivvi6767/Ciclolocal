import csv
import io
import json
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import REQUIRED
from app.catalogue.ingest import import_bytes
from app.catalogue.models import (
    CommunityProgram,
    DistributionLocation,
    RetailerLocation,
    RetailListing,
    Source,
)
from app.config import Settings
from app.geography import BranchEvidence, great_circle_km
from app.ingestion.collector import run_collection
from app.main import create_app
from app.models import utcnow
from app.services.google_places import NearbyRetailer

SHOP = "https://shops.example.org"
CITY = "3623076"
CENTER = {"center_latitude": 10.635, "center_longitude": -85.438}


def register(db, *, source="geo-fixture", country="CR", method="manual_csv", config=None):
    db.add(
        Source(
            dataset_scope="live",
            id=source,
            name="Example Stores",
            homepage=SHOP,
            country_code=country,
            allowed_uses=["live"],
            permission_status="approved",
            acquisition_method=method,
            attribution="Independent fixture",
            reviewer="Test",
            reviewed_at=utcnow() - timedelta(days=1),
            terms_url=SHOP + "/terms",
            enabled=config is not None,
            collector_config=config,
        )
    )
    db.commit()


def branch(id_, latitude=None, longitude=None, **extra):
    return {
        "external_location_id": id_,
        "branch_name": f"Store {id_}",
        "country_code": "CR",
        "location_source_url": SHOP + "/branches/" + id_,
        "location_verified_at": (utcnow() - timedelta(hours=1)).isoformat(),
        "locality": "Liberia",
        "locality_id": CITY,
        "administrative_area_1": "Guanacaste",
        "administrative_area_2": "Liberia",
        "neighborhood": "Centro",
        "latitude": latitude,
        "longitude": longitude,
        **extra,
    }


def csv_row(offer, location=None, **extra):
    observed = (utcnow() - timedelta(hours=1)).isoformat()
    row = dict.fromkeys(REQUIRED, "")
    row.update(
        source_id="geo-fixture",
        dataset_scope="live",
        external_id=offer,
        product_name_es="Fictional pads",
        category="disposable_pad",
        retailer="Example Stores",
        channel="online",
        country_code="CR",
        unit_kind="pad",
        pack_quantity="20",
        currency="CRC",
        price_crc="1200",
        price_type="regular",
        coverage_scope="branch" if location else "online",
        observed_at=observed,
        availability="unknown",
        source_url=SHOP + "/products/" + offer,
        access_type="retail",
    )
    if location:
        row["branch_location"] = json.dumps(location)
    row.update(extra)
    return row


def import_csv(db, rows, source="geo-fixture"):
    stream = io.StringIO()
    csv_writer = csv.DictWriter(stream, fieldnames=sorted(set().union(*(row.keys() for row in rows))))
    csv_writer.writeheader()
    csv_writer.writerows(rows)
    result = import_bytes(db, stream.getvalue().encode(), source, "live", utcnow(), apply=True)
    db.commit()
    return result


def test_branch_identity_precision_and_search(engine, settings):
    near = branch("near", 10.637, -85.438, google_place_id="test-google-id")
    far = branch("far", 10.83, -85.438)
    unknown = branch("unknown")
    with Session(engine) as db:
        register(db)
        accepted = import_csv(
            db,
            [
                csv_row("a", near),
                csv_row("b", far),
                csv_row("c", unknown),
                csv_row("a-again", near),
                csv_row("online"),
            ],
        )
        assert accepted["applied"], accepted
        assert db.scalar(select(func.count()).select_from(RetailerLocation)) == 3
        rows = db.scalars(select(RetailListing).where(RetailListing.dataset_scope == "live")).all()
        by_id = {row.external_id: row for row in rows}
        assert by_id["online"].retailer_location_id is None
        assert by_id["a"].retailer_location_id == by_id["a-again"].retailer_location_id
        assert by_id["a"].retailer_location_id != by_id["b"].retailer_location_id

        conflict = import_csv(db, [csv_row("wrong", branch("different", google_place_id="test-google-id"))])
        assert not conflict["applied"]
        assert "already uses" in conflict["errors"][0]["error"]
        assert db.scalar(select(func.count()).select_from(RetailerLocation)) == 3
        with pytest.raises(IntegrityError):
            db.execute(
                update(RetailListing).where(RetailListing.id == by_id["a"].id).values(country_code="GT")
            )
            db.commit()
        db.rollback()

    config = settings.model_copy(update={"dataset_scope": "live"})
    with TestClient(create_app(config)) as api:
        search = "/api/v1/retailer-locations/search"
        all_branches = api.post(
            search,
            json={
                "country": "CR",
                "locality": "liberia",
                "neighborhood": "CENTRO",
                "administrative_area_1": "Guanacaste",
                "administrative_area_2": "Liberia",
            },
        ).json()["branches"]
        assert len(all_branches) == 3 and all(row["distance_km"] is None for row in all_branches)
        result = api.post(search, json={"country": "CR", "radius_km": 5, **CENTER})
        assert result.status_code == 200, result.text
        (near_row,) = result.json()["branches"]
        assert near_row["branch_name"] == "Store near"
        assert near_row["distance_km"] == pytest.approx(0.22239, rel=0.01)
        assert (
            api.post(search, json={"country": "CR", "radius_km": 25, **CENTER}).json()["branches"][1][
                "branch_name"
            ]
            == "Store far"
        )
        assert api.post(search, json={"country": "GT", **CENTER}).json()["branches"] == []
        assert (
            api.post(search, json={"country": "CR", "center_latitude": 91, "center_longitude": 0}).status_code
            == 422
        )
        assert api.post(search, json={"country": "CR", "center_latitude": 10}).status_code == 422

        catalog = api.get(
            "/api/v1/products", params={"country": "CR", "radius_km": 5, "sort": "distance", **CENTER}
        )
        assert catalog.status_code == 200, catalog.text
        listings = catalog.json()["listings"]
        assert len(listings) == 2 and all(
            row["retailer_location"]["id"] == near_row["id"] for row in listings
        )
        localized = api.get("/api/v1/products", params={"country": "CR", "locality_id": CITY, "radius_km": 5})
        assert localized.status_code == 200, localized.text
        assert any(
            row["coverage_scope"] == "online"
            and row["distance_km"] is None
            and row["availability"] == "unknown"
            for row in localized.json()["listings"]
        )
        assert any(
            row["retailer_location"]
            and row["retailer_location"]["branch_name"] == "Store unknown"
            and row["distance_km"] is None
            for row in localized.json()["listings"]
        )

        class Places:
            async def nearby(self, request, language):
                return [
                    NearbyRetailer(
                        id="test-google-id",
                        name="Transient map name",
                        directions_url="https://www.google.com/maps/search/",
                    )
                ]

        api.app.state.places = Places()
        suggestions = api.post(
            "/api/v1/retailers/nearby", json={"country": "CR", "locality_id": CITY, "radius_km": 5}
        )
        assert suggestions.status_code == 200
        assert suggestions.json()[0]["retailer_location_id"] == near_row["id"]
        assert suggestions.json()[0]["availability"] == "unknown"


def test_coordinates_and_provenance():
    assert great_circle_km(0, 179, 0, -179) == pytest.approx(222.39, rel=0.001)
    assert great_circle_km(None, None, 0, 0) is None
    for changes in (
        {"latitude": float("nan"), "longitude": 1},
        {"latitude": 0},
        {"latitude": 0, "longitude": 181},
        {"location_source_url": "https://maps.google.com/maps/place/example"},
    ):
        data = {**branch("bad"), **changes}
        with pytest.raises(ValueError):
            BranchEvidence.model_validate(data)


def test_community_radius_and_coarse_market_coverage(engine, settings, tmp_path):
    now = utcnow() - timedelta(minutes=2)
    with Session(engine) as db:
        register(db)
        assert import_csv(db, [csv_row("supply", branch("coverage", 10.64, -85.438))])["applied"]
        for id_ in ("close", "distant", "legacy"):
            db.add(
                CommunityProgram(
                    dataset_scope="live",
                    id=id_,
                    source_id="geo-fixture",
                    name=id_,
                    organization="Fictional NGO",
                    country="CR",
                    locality_id=CITY,
                    source_url=SHOP + "/program",
                    access_type="donated",
                    status="published",
                    verified_at=now,
                    details={"products": ["disposable_pad"], "eligibility": "Open", "method": "Collection"},
                )
            )
        db.flush()
        for id_, latitude in (("close", 10.64), ("distant", 11.2)):
            db.add(
                DistributionLocation(
                    dataset_scope="live",
                    id=f"site-{id_}",
                    program_id=id_,
                    country_code="CR",
                    site_name=f"Public site {id_}",
                    latitude=latitude,
                    longitude=-85.438,
                    locality_id=CITY,
                    location_source_url=SHOP + "/distribution",
                    location_verified_at=now,
                )
            )
        db.commit()
    snapshot = tmp_path / "approved.json"
    snapshot.write_text(
        json.dumps(
            {
                "publication_approved": True,
                "reviewed_on": now.date().isoformat(),
                "cohorts": [
                    {
                        "country": "CR",
                        "region": {"id": CITY, "name": "Liberia"},
                        "requests": 12,
                        "category": "disposable_pad",
                        "basis": "sealed_live",
                        "period": (now - timedelta(days=45)).strftime("%Y-%m"),
                    }
                ],
            }
        ),
        encoding="utf8",
    )
    config = settings.model_copy(update={"dataset_scope": "live", "market_live_snapshot": snapshot})
    with TestClient(create_app(config)) as api:
        programs = api.get("/api/v1/community-resources", params={"country": "CR", "radius_km": 4, **CENTER})
        assert programs.status_code == 200, programs.text
        (program,) = programs.json()["programs"]
        assert program["id"] == "close" and 0 < program["distribution_sites"][0]["distance_km"] < 4
        # The older locality-only route still finds a program with no recorded site.
        old = api.get("/api/v1/community-resources", params={"country": "CR", "locality_id": CITY}).json()
        assert "legacy" in {program["id"] for program in old["programs"]}
        token = api.post("/api/v1/sessions", json={"role": "business"}).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        for level, name in (
            ("country", "CR"),
            ("administrative_area_1", "Guanacaste"),
            ("locality", "Liberia"),
        ):
            report = api.get(
                "/api/v1/analytics/overview",
                params={
                    "mode": "live",
                    "country": "CR",
                    "geography_level": level,
                    "administrative_area_1": "guanacaste",
                },
                headers=headers,
            )
            assert report.status_code == 200, report.text
            pins = [row for row in report.json()["supply"] if row["latitude"] is not None]
            assert {row["kind"] for row in pins} == {"listing", "retailer"}
            assert len({row["retailer_location_id"] for row in pins}) == 1
            assert all(row["latitude"] == 10.64 and not row["position_approximate"] for row in pins)
            assert all(row["location_source_url"].startswith(SHOP) for row in pins)
            (coverage,) = report.json()["geographic_coverage"]
            assert coverage["name"] == name and coverage["requests"] == 12
            assert coverage["retailer_locations"] == 1 and coverage["observed_listings"] == 1
            assert coverage["assistance"] == 3
            if level != "country":
                # The demand map still uses the public locality center.
                assert coverage["latitude"] not in (10.64, 11.2)
                assert 10 < coverage["latitude"] < 11 and -86 < coverage["longitude"] < -85
            else:
                assert coverage["latitude"] is None and coverage["longitude"] is None
            assert all(row["latitude"] is None and row["location_source_url"] is None
                       for row in report.json()["supply"] if row["kind"] == "community")
            assert "street_address" not in json.dumps(report.json())


def test_firecrawl_branch_and_online_offer_remain_independent(engine):
    urls = [SHOP + "/branches/one", SHOP + "/products/item"]
    config = {
        "pages": [
            {"url": urls[0], "branch_external_id": "store-1", "expected_name": "Fixture Branch",
             "independent_coordinates_verified": True},
            {
                "url": urls[1],
                "category": "disposable_pad",
                "expected_name": "Fixture Pack",
                "currencies": ["CRC"],
            },
        ]
    }
    branch_json = {
        "@type": "Store",
        "name": "Fixture Branch",
        "address": {
            "addressCountry": "CR",
            "addressLocality": "Liberia",
            "addressRegion": "Guanacaste",
            "streetAddress": "Example Road",
        },
        "geo": {"latitude": 10.635, "longitude": -85.438},
    }
    product_json = {
        "@type": "Product",
        "name": "Fixture Pack",
        "offers": {"@type": "Offer", "price": "1200", "priceCurrency": "CRC"},
    }

    def send(request):
        url = json.loads(request.content)["url"]
        structured = branch_json if url == urls[0] else product_json
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {
                    "rawHtml": '<script type="application/ld+json">' + json.dumps(structured) + "</script>",
                    "metadata": {"url": url, "statusCode": 200, "creditsUsed": 1},
                },
            },
        )

    operator = Settings(
        _env_file=None, dataset_scope="live", ingestion_enabled=True, firecrawl_api_key="test"
    )
    moment = utcnow() - timedelta(minutes=1)
    with (
        Session(engine, expire_on_commit=False) as db,
        httpx.Client(transport=httpx.MockTransport(send)) as client,
    ):
        register(db, method="firecrawl", config=config)
        result = run_collection(
            db,
            operator,
            source_id="geo-fixture",
            http=client,
            preflight=lambda *_: None,
            clock=lambda: moment,
        )
        assert result["counts"] == {"inserted": 2}, result
        store = db.scalar(select(RetailerLocation))
        online = db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "live"))
        assert store.retailer_id == online.retailer_id
        assert store.latitude == 10.635 and store.street_address == "Example Road"
        assert store.administrative_area_2 is None and online.retailer_location_id is None
        assert online.availability == "unknown"
        result = run_collection(
            db,
            operator,
            source_id="geo-fixture",
            http=client,
            preflight=lambda *_: None,
            clock=lambda: moment,
        )
        assert result["counts"] == {"duplicate": 2}
