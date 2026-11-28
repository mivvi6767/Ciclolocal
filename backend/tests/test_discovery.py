import json
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.mock import MockProvider
from app.main import create_app
from app.models import SavedPlan

PREFIX = "/api/v1"


@pytest.mark.parametrize(
    ("country", "query", "id_"),
    [
        ("BZ", "Belmopan", "3582672"),
        ("GT", "Guatemala", "3598132"),
        ("HN", "Tegucigalpa", "3600949"),
        ("SV", "San Salvador", "3583361"),
        ("NI", "Managua", "3617763"),
        ("CR", "San Jose", "3621849"),
        ("PA", "Panama", "3703443"),
    ],
)
def test_public_locations_cover_all_central_american_countries(api, country, query, id_):
    reply = api.post(PREFIX + "/localities/search", json={"country": country, "query": query})
    assert reply.status_code == 200
    place = reply.json()[0]
    assert place["country"] == country and place["id"] == id_
    assert set(place) == {"id", "name", "division", "country"}


def recommendations(api, area, **preferences):
    response = api.post(
        PREFIX + "/recommendations",
        json={"access_area": area, "cost_basis": "one_pack", **preferences},
    )
    assert response.status_code == 200
    return response.json()


def test_radius_covers_only_nearby_fictional_offers_and_respects_specific_categories(api):
    area = {"country": "CR", "query": "Santa Cruz, Guanacaste", "radius_km": 30}
    result = recommendations(
        api, area, category="tampon", budget_input={"amount": "10.00", "currency": "USD"}
    )
    assert set(result["coverage"]["sample_regions"]) == {
        "sample-santa-cruz",
        "sample-nicoya",
        "sample-tamarindo",
    }
    assert result["coverage"]["anchor_region"] == "sample-santa-cruz"
    assert result["matches"] and result["cost_basis"] == "one_pack"
    assert all(
        row["listing"]["category"] == "tampon" and row["packs_required"] == 1 for row in result["matches"]
    )
    budget = result["budget_estimate"]
    assert Decimal(budget["amount_crc"]) == Decimal("4433.10")
    assert budget["reference_date"] == "2026-11-27"
    assert recommendations(api, {"country": "CR", "query": "San Jose"})["coverage"]["status"] == "ambiguous"
    assert (
        recommendations(api, {"country": "CR", "query": "NoSuchPublicPlace"})["coverage"]["status"]
        == "unverified"
    )
    assert recommendations(api, {"country": "CR"})["coverage"]["status"] == "country"
    outside = recommendations(api, {"country": "GT", "locality_id": "3598132", "radius_km": 80})
    assert outside["coverage"]["status"] == "resolved" and not outside["coverage"]["sample_regions"]
    assert not any(outside[group] for group in ("matches", "verify_first", "over_budget", "community"))
    dimensions = api.post(
        PREFIX + "/recommendations", json={"access_area": {"country": "CR", "radius_km": 20}}
    )
    assert dimensions.status_code == 422


def test_regional_catalogue_filters_and_supports_profile_currency(api):
    result = api.get(
        PREFIX + "/products",
        params={"country": "CR", "locality_id": "6619864", "budget_amount": "4", "budget_currency": "USD"},
    )
    assert result.status_code == 200
    catalog = result.json()
    assert catalog["coverage"]["sample_regions"] == ["sample-tamarindo"]
    assert catalog["budget_estimate"]["currency"] == "USD"
    assert catalog["listings"]
    assert all(
        row["region_id"] == "sample-tamarindo" and row["price_crc"] <= 1773.24 for row in catalog["listings"]
    )
    external = api.get(PREFIX + "/products", params={"country": "NI", "locality_id": "3617763"})
    assert external.status_code == 200 and external.json()["listings"] == []
    assert api.get(PREFIX + "/products", params={"budget_amount": "10"}).status_code == 422
    assert api.get(PREFIX + "/products", params={"country": "CR", "radius_km": 20}).status_code == 422


def test_saved_plan_keeps_public_locality_id_and_supports_equivalent_retry(api, engine):
    session = api.post(PREFIX + "/demo/session", json={"role": "consumer"}).json()["token"]
    headers = {"Authorization": f"Bearer {session}"}
    input_ = {
        "client_request_id": str(uuid4()),
        "preferences": {
            "access_area": {"country": "CR", "query": "Santa Cruz, Guanacaste", "radius_km": 30},
            "cost_basis": "one_pack",
        },
    }
    created = api.post(PREFIX + "/plans", json=input_, headers=headers)
    assert created.status_code == 201
    plan = created.json()
    input_["preferences"]["access_area"] = {"country": "CR", "locality_id": "3621607", "radius_km": 30}
    retry = api.post(PREFIX + "/plans", json=input_, headers=headers)
    assert retry.status_code == 201 and retry.json()["id"] == plan["id"]
    with Session(engine) as db:
        preferences = db.get(SavedPlan, plan["id"]).data["preferences"]["access_area"]
        assert preferences["query"] is None and preferences["locality_id"] == "3621607"
    plan_headers = {"Authorization": "Bearer " + plan["token"]}
    assert (
        api.post(
            PREFIX + "/demand", headers=plan_headers, json={"plan_id": plan["id"], "consent": True}
        ).status_code
        == 201
    )

    input_["client_request_id"] = str(uuid4())
    input_["preferences"]["access_area"] = {"country": "GT", "locality_id": "3598132"}
    outside = api.post(PREFIX + "/plans", json=input_, headers=headers)
    assert outside.status_code == 201
    saved = outside.json()
    demand = api.post(
        PREFIX + "/demand",
        headers={"Authorization": "Bearer " + saved["token"]},
        json={"plan_id": saved["id"], "consent": True},
    )
    assert demand.status_code == 422

    input_["client_request_id"] = str(uuid4())
    input_["preferences"]["access_area"] = {"country": "CR", "query": "San Jose"}
    assert api.post(PREFIX + "/plans", json=input_, headers=headers).status_code == 422


def test_education_in_both_languages_with_product_context_and_health_referral(api):
    path = PREFIX + "/guide"
    first = api.post(path, json={"message": "¿Cómo limpio una copa menstrual?"}).json()
    assert first["mode"] == "guidance" and first["product_context"] == "menstrual_cup"
    assert first["cards"][0]["title"] == "Limpiar una copa menstrual"
    next_ = api.post(
        path,
        json={"message": "How do I use it?", "product_context": first["product_context"]},
        headers={"Accept-Language": "en"},
    ).json()
    assert next_["cards"][0]["title"] == "Using a menstrual cup"
    washing = api.post(
        path, json={"message": "What can I use if I have no clean water?"}, headers={"Accept-Language": "en"}
    ).json()
    assert washing["cards"][0]["title"] == "When washing is difficult"
    health = api.post(path, json={"message": "Tengo dolor intenso y fiebre"}).json()
    assert len(health["cards"]) == 1 and health["product_context"] is None
    assert health["cards"][0]["source"]["url"].startswith("https://")


def test_guide_provider_only_receives_fixed_topics_and_cannot_invent_advice(settings):
    mock = MockProvider('{"ids":["tampon-use"]}', '{"ids":["invented"]}')
    question = {"message": "How do I use a tampon? Private marker ABCD."}
    with TestClient(create_app(settings, mock)) as api:
        assisted = api.post(PREFIX + "/guide", json=question).json()
        fallback = api.post(PREFIX + "/guide", json=question).json()
        api.post(PREFIX + "/guide", json={"message": "I fainted"})
    assert assisted["mode"] == "assisted"
    assert fallback["mode"] == "guidance" and assisted["cards"][0] == fallback["cards"][0]
    assert len(mock.calls) == 2
    payload = json.loads(mock.calls[0][0][1]["content"])
    assert set(payload) == {"topic", "product", "options"}
    assert payload["product"] == "tampon" and "ABCD" not in json.dumps(mock.calls)
