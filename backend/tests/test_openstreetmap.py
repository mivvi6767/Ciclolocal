from datetime import timedelta
from hashlib import md5

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalogue.models import CollectorLease, OSMGeocodingCache, RetailerLocation, RetailListing
from app.config import Settings
from app.main import create_app
from app.models import utcnow
from app.osm import LICENSE, apply_snapshot, bounded_overpass, download_extract, public_feature
from app.services.openstreetmap import NominatimProvider, configured

LIBERIA = (10.6352, -85.4378)


def feature(id_, tags, offset=0):
    return public_feature("CR", "node", id_, tags, LIBERIA[0] + offset, LIBERIA[1])


def test_osm_retirement_and_independent_public_evidence(engine, settings):
    initial = utcnow() - timedelta(days=2)
    current = initial + timedelta(days=1)
    pharmacy = feature(1, {"amenity": "pharmacy", "name": "Mapped pharmacy", "addr:city": "Liberia"})
    community = feature(2, {"office": "ngo", "name": "Mapped organization"}, 0.007)
    retired = feature(3, {"shop": "convenience"}, 0.009)
    outside = feature(4, {"shop": "supermarket"}, 0.1)
    live = settings.model_copy(update={"dataset_scope": "live"})
    with Session(engine) as db, db.begin():
        assert apply_snapshot(db, "CR", initial, [pharmacy, community, retired, outside], complete=True)["upserted"] == 4
        assert apply_snapshot(db, "CR", current, [pharmacy], complete=False)["retired"] == 0
        assert apply_snapshot(db, "CR", current, [pharmacy, community, outside], complete=True)["retired"] == 1
        assert apply_snapshot(db, "CR", initial, [retired], complete=True)["ignored_older_snapshot"]
        assert apply_snapshot(db, "CR", current, [pharmacy, community, outside], complete=True)["upserted"] == 3
        assert db.scalar(select(func.count()).select_from(RetailerLocation).where(RetailerLocation.osm_id == 1)) == 1
        assert db.scalar(select(func.count()).select_from(RetailListing).where(RetailListing.dataset_scope == "live")) == 0

    with TestClient(create_app(live)) as api:
        body = {"country": "CR", "center_latitude": LIBERIA[0], "center_longitude": LIBERIA[1], "radius_km": 2}
        response = api.post("/api/v1/retailer-locations/search", json=body)
        assert response.status_code == 200
        result = response.json()
        assert result["branches"] == []
        assert [place["kind"] for place in result["mapped_places"]] == ["pharmacy", "community"]
        assert result["mapped_places"][0]["distance_km"] == 0
        assert 0.7 < result["mapped_places"][1]["distance_km"] < 0.9
        assert result["osm_attribution"]["license_url"] == LICENSE
        assert "stock" not in result["mapped_places"][0]
        community_only = api.post("/api/v1/retailer-locations/search", json={**body, "mapped_kind": "community"})
        assert [place["osm_id"] for place in community_only.json()["mapped_places"]] == [2]
        assert api.post("/api/v1/retailer-locations/search", json={**body, "country": "PA"}).json()["mapped_places"] == []
        filtered = api.post("/api/v1/retailer-locations/search", json={**body, "locality": "Liberia"}).json()
        assert [place["osm_id"] for place in filtered["mapped_places"]] == [1]
        assert api.get("/api/v1/products?country=CR").json()["listings"] == []
        export = api.get("/api/v1/retailer-locations/osm-export?country=CR")
        assert export.headers["content-type"].startswith("application/geo+json")
        data = export.json()
        assert data["license"] == LICENSE
        assert [row["id"] for row in data["features"]] == ["node/1", "node/2", "node/4"]
        assert data["features"][0]["geometry"]["coordinates"] == [LIBERIA[1], LIBERIA[0]]

    with TestClient(create_app(settings)) as demo:
        assert demo.get("/api/v1/retailer-locations/osm-export?country=CR").status_code == 403


def test_nominatim_only_on_submission_with_shared_cache_and_rate_limit(engine, settings):
    live = settings.model_copy(update={"dataset_scope": "live", "location_provider": "osm"})
    calls = []

    def reply(request):
        calls.append(request.url)
        return httpx.Response(200, json=[{
            "name": "Liberia", "address": {"country_code": "cr"}, "addresstype": "city",
            "lat": str(LIBERIA[0]), "lon": str(LIBERIA[1]),
        }])

    app = create_app(live)
    with TestClient(app) as api:
        upstream = httpx.AsyncClient(transport=httpx.MockTransport(reply))
        app.state.osm_places = NominatimProvider("https://nominatim.invalid/search", upstream)
        try:
            for query in ("Li", "Liber", "Liberia"):
                assert api.post("/api/v1/localities/search", json={"country": "CR", "query": query}).is_success
            assert calls == []
            assert api.post("/api/v1/localities/submit", json={"country": "CR", "query": "12 Calle 1"}).is_success
            assert calls == []
            body = {"country": "CR", "query": "Liberia"}
            result = api.post("/api/v1/localities/submit", json=body).json()
            assert result["provider"] == "osm" and result["locality"]["id"] == "3623076"
            assert result["attribution_url"] == "https://www.openstreetmap.org/copyright"
            assert api.post("/api/v1/localities/submit", json=body).json() == result
            with Session(engine) as db:
                db.get(CollectorLease, "osm-nominatim").expires_at = utcnow() + timedelta(seconds=10)
                db.commit()
            assert api.post("/api/v1/localities/submit", json={"country": "CR", "query": "Nicoya"}).json()["provider"] == "local"
            assert len(calls) == 1 and calls[0].params["countrycodes"] == "cr"
            result = api.post("/api/v1/recommendations", json={"access_area": body}).json()
            assert result["coverage"]["location_provider"] == "osm"
            with Session(engine) as db:
                cached = db.scalar(select(OSMGeocodingCache))
                assert len(cached.id) == 64 and cached.result == result["coverage"]["locality"]
        finally:
            api.portal.call(upstream.aclose)


def test_download_uses_dated_same_origin_extract_and_checks_integrity(tmp_path):
    contents = b"fixture extract"
    checksum = md5(contents, usedforsecurity=False).hexdigest()

    def reply(request):
        if request.url.path.endswith(".md5"):
            return httpx.Response(200, text=f"{checksum}  belize-latest.osm.pbf")
        if request.url.path.endswith("-latest.osm.pbf"):
            return httpx.Response(307, headers={"Location": "/central-america/belize/belize-261127.osm.pbf"})
        return httpx.Response(200, content=contents)

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert download_extract(client, "BZ", tmp_path).read_bytes() == contents

    def redirected(_):
        return httpx.Response(307, headers={"Location": "https://example.invalid/data"})

    with httpx.Client(transport=httpx.MockTransport(redirected)) as client:
        with pytest.raises(ValueError, match="Unexpected Geofabrik download redirect"):
            download_extract(client, "BZ", tmp_path)


def test_overpass_limits_privacy_and_source_switch():
    calls = []

    def reply(request):
        calls.append(request.url.params["data"])
        return httpx.Response(200, json={
            "osm3s": {"timestamp_osm_base": "2026-11-27T13:00:00Z"},
            "elements": [
                {"type": "node", "id": 1, "lat": LIBERIA[0], "lon": LIBERIA[1], "tags": {"amenity": "pharmacy"}},
                {"type": "node", "id": 2, "lat": LIBERIA[0], "lon": LIBERIA[1],
                 "tags": {"office": "ngo", "access": "private"}},
                {"type": "node", "id": 3, "lat": LIBERIA[0], "lon": LIBERIA[1],
                 "tags": {"amenity": "pharmacy", "addr:country": "PA"}},
            ],
        })

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        url = "https://overpass.invalid/api/interpreter"
        with pytest.raises(ValueError):
            bounded_overpass(client, url, "CR", *LIBERIA, 25)
        with pytest.raises(ValueError):
            bounded_overpass(client, url, "CR", float("nan"), LIBERIA[1], 1)
        assert calls == []
        _, rows = bounded_overpass(client, url, "CR", *LIBERIA, 1)
        assert len(rows) == 1 and rows[0]["osm_id"] == 1
        assert "out center 100" in calls[0] and "around:1000" in calls[0]
    settings = Settings(_env_file=None, dataset_scope="live", location_provider="osm", google_places_enabled=False,
                        osm_user_agent="CicloLocal (test operator)", osm_allow_public_nominatim=False,
                        osm_nominatim_url="https://nominatim.openstreetmap.org/search")
    assert not configured(settings)
    assert not configured(settings.model_copy(update={"osm_nominatim_url": "https://["}))
    assert configured(settings.model_copy(update={"osm_allow_public_nominatim": True}))
