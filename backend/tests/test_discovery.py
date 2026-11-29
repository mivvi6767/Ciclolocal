import json
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.mock import MockProvider
from app.main import create_app
from app.models import DemandSignal, SavedPlan
from app.services import discovery

PREFIX = "/api/v1"


def test_private_reverse_lookup_is_country_scoped_and_returns_a_public_locality(api):
    place = discovery.gazetteer()["CR"]["3621607"]
    coords = {"latitude": round(place.latitude, 2), "longitude": round(place.longitude, 2)}
    response = api.post(PREFIX + "/localities/reverse", json={"country": "CR", **coords})
    assert response.status_code == 200
    assert response.json()["id"] == "3621607"
    assert set(response.json()) == {"id", "name", "division", "country"}
    assert response.headers["cache-control"] == "no-store"
    assert api.post(PREFIX + "/localities/reverse", json={"country": "BZ", **coords}).json() is None
    assert (
        api.post(PREFIX + "/localities/reverse", json={"country": "CR", **coords, "latitude": 99}).status_code
        == 422
    )


def test_multi_category_discovery_union_and_free_filter(api):
    area = {"country": "CR", "query": "Santa Cruz, Guanacaste", "radius_km": 50}
    selected = ["tampon", "disposable_pad"]
    result = recommendations(
        api, area, categories=selected, budget_input={"amount": "4500", "currency": "CRC"}
    )
    assert {option["listing"]["category"] for option in result["matches"]} == set(selected)
    response = api.get(PREFIX + "/products", params=[("categories", item) for item in selected])
    assert {row["category"] for row in response.json()["listings"]} == set(selected)
    assert (
        api.get(PREFIX + "/products", params={"category": "tampon", "categories": selected}).status_code
        == 422
    )

    free = recommendations(api, area, free_only=True, budget_input={"amount": "0", "currency": "USD"})
    no_budget = recommendations(api, area)
    assert free["free_only"] is True and free["budget_estimate"]["amount_crc"] == "0"
    assert any(row["total_crc"] > 0 for row in no_budget["verify_first"] if row["total_crc"] is not None)
    assert not free["over_budget"]
    assert free["community"] or free["verify_first"] or free["matches"]
    assert all(
        row["total_crc"] == 0 for group in ("matches", "verify_first", "community") for row in free[group]
    )
    free_catalogue = api.get(PREFIX + "/products", params={"free_only": "true"}).json()["listings"]
    assert free_catalogue and all(row["price_crc"] == 0 for row in free_catalogue)


def test_multi_category_plan_retry_and_consent_stay_canonical(api, engine):
    session = api.post(PREFIX + "/demo/session", json={"role": "consumer"}).json()["token"]
    request = {
        "client_request_id": str(uuid4()),
        "preferences": {
            "access_area": {"country": "CR", "locality_id": "3621607", "radius_km": 25},
            "cost_basis": "one_pack",
            "categories": ["tampon", "disposable_pad"],
        },
    }
    header = {"Authorization": "Bearer " + session}
    saved = api.post(PREFIX + "/plans", json=request, headers=header).json()
    request["preferences"]["categories"].reverse()
    retry = api.post(PREFIX + "/plans", json=request, headers=header)
    assert retry.status_code == 201 and retry.json()["id"] == saved["id"]
    receipt = api.post(
        PREFIX + "/demand",
        headers={"Authorization": "Bearer " + saved["token"]},
        json={"plan_id": saved["id"], "consent": True},
    )
    assert receipt.status_code == 201
    with Session(engine) as db:
        signal = db.get(DemandSignal, receipt.json()["id"])
        assert signal.region_id == "sample-santa-cruz" and signal.category == "either"
        assert saved["preferences"]["categories"] == ["disposable_pad", "tampon"]


def test_display_currency_is_independent_of_budget_and_preserves_original_currency(api, monkeypatch):
    area = {"country": "CR", "locality_id": "3621607"}
    budget = {"amount": "2000", "currency": "CRC"}
    initial = recommendations(api, area, display_currency="USD", budget_input=budget)
    assert initial["budget_estimate"]["currency"] == "CRC"
    assert initial["display_price"]["currency"] == "USD"
    assert Decimal(initial["display_price"]["rate_from_crc"]) > 0
    assert all(item["listing"]["currency"] == "CRC" for item in initial["matches"])
    assert initial["matches"] == recommendations(api, area, budget_input=budget)["matches"]

    monkeypatch.setattr(discovery, "rates", lambda: {})
    fallback = recommendations(
        api, area, budget_input={"amount": "5", "currency": "USD"}, display_currency="USD"
    )
    assert fallback["budget_conversion_unavailable"] and fallback["budget_estimate"] is None
    assert fallback["display_price"]["rate_from_crc"] is None
    assert any(item["listing"]["price_crc"] for item in fallback["verify_first"])
    result = api.get(PREFIX + "/products", params={"budget_amount": "5", "budget_currency": "USD"}).json()
    assert result["budget_conversion_unavailable"] and result["listings"]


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
    assert demand.status_code == 201
    assert saved["result"]["discovery_outcome"] == "limited_coverage"
    with Session(engine) as db:
        signal = db.get(DemandSignal, demand.json()["id"])
        assert signal.region_id == "gt-guatemala" and signal.market["outcome"] == "limited_coverage"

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


def test_grounded_guide_selects_only_verified_next_checks():
    import asyncio

    from app.ai.assistant import RateLimit
    from app.ai.education import focused_offer
    from app.schemas import Listing, LocalText, ProductOption, Recommendations

    listing = Listing.model_construct(
        name=LocalText(en="Eligible pad", es="Toalla del catálogo"),
        category="reusable_pad", source="Reviewed retailer",
        source_url="https://example.org/offer", delivery_fee_amount=None,
    )
    option = ProductOption.model_construct(listing=listing, stock_status="unknown")
    result = Recommendations.model_construct(matches=[], verify_first=[option])
    provider = MockProvider("stock", "Invent an offer")
    note = asyncio.run(focused_offer(result, "es", provider, RateLimit(), 12))
    assert note.source.url == listing.source_url and note.title == listing.name.es
    assert "gastos de entrega" in note.body and "existencias" in note.body
    assert listing.name.es not in json.dumps(provider.calls)
    assert asyncio.run(focused_offer(result, "en", provider, RateLimit(), 12)) is None
