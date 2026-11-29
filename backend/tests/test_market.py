import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.mock import MockProvider
from app.ai.provider import Completion
from app.catalogue.models import PackVariant, PriceObservation, Retailer, RetailListing
from app.main import create_app
from app.market.import_research import import_snapshot
from app.market.research import MarketResearch
from app.models import DemandSignal, utcnow
from app.services.demand import prune, publish

PREFIX = "/api/v1"
CLOSED = "2025-08"
AFTER_CLOSE = datetime(2025, 9, 1, 12, tzinfo=UTC)


def auth(token):
    return {"Authorization": "Bearer " + token, "Accept-Language": "en"}


def role(api, name="business"):
    return auth(api.post(PREFIX + "/demo/session", json={"role": name}).json()["token"])


def market(api, headers, **params):
    response = api.get(PREFIX + "/analytics/overview", headers=headers, params=params)
    assert response.status_code == 200, response.json()
    return response.json()


def plan(api, session, **changes):
    created = api.post(
        PREFIX + "/plans",
        headers=session,
        json={
            "client_request_id": str(uuid4()),
            "preferences": {
                "region_id": "sample-santa-cruz",
                "category": "disposable_pad",
                "cost_basis": "one_pack",
                "budget_crc": 300,
                **changes,
            },
        },
    )
    assert created.status_code == 201
    return created.json()


def contribute(api, saved, consent=True):
    return api.post(
        PREFIX + "/demand",
        headers=auth(saved["token"]),
        json={"plan_id": saved["id"], "consent": consent},
    )


def test_market_counts_and_filters_use_released_rows_and_supply_evidence(api):
    operator = role(api)
    overview = market(api, operator)
    assert overview["metrics"]["requests"] == sum(row["requests"] for row in overview["trends"])
    assert overview["metrics"]["requests"] == sum(row["requests"] for row in overview["geography"])
    assert overview["opportunities"] and overview["metrics"]["listings"]
    assert all(row["stock_units"] is None for row in overview["supply"] if row["kind"] == "retailer")
    assert all(row["scope"] == "branch" for row in overview["supply"] if row["stock"] == "confirmed")
    assert len({row["currency"] for row in overview["budgets"]}) == 2
    subset = market(api, operator, region="sample-santa-cruz", category="disposable_pad")
    assert subset["metrics"]["requests"] < overview["metrics"]["requests"]
    match = subset["metrics"]
    assert match["known_outcomes"] == match["suitable"] + match["without_suitable"]
    assert match["unmatched_rate"] == round(100 * match["without_suitable"] / match["known_outcomes"], 1)
    assert match["match_rate"] == round(
        100 * match["suitable"] / (match["suitable"] + match["without_suitable"]), 1
    )
    assert all(row["category"] == "disposable_pad" for row in subset["prices"])
    one_month = market(api, operator, start=subset["filters"]["end"], end=subset["filters"]["end"])
    assert len(one_month["trends"]) == 1
    guatemala = market(api, operator, country="GT")
    assert guatemala["metrics"]["requests"] and guatemala["metrics"]["listings"] is None
    assert guatemala["outcomes"] == {"limited_coverage": guatemala["metrics"]["requests"]}
    belize = market(api, operator, country="BZ")
    assert belize["metrics"]["requests"] is None
    live = market(api, operator, mode="live")
    assert live["metrics"]["requests"] is None and not live["supply"] and live["supply_limited"]
    assert api.get(PREFIX + "/analytics/overview", headers=role(api, "consumer")).status_code == 403


def test_regional_demo_fills_all_views_without_live_records(settings, engine):
    provider = MockProvider('{"answer":"In this sample: [research_1]","next_action":"Check the reference period."}')
    settings = settings.model_copy(update={"market_regional_demo": True})
    with TestClient(create_app(settings, provider)) as api:
        operator = role(api)
        for country in ("BZ", "CR", "GT", "HN", "NI", "PA", "SV"):
            data = market(api, operator, country=country)
            assert data["metrics"]["requests"] >= 10 and data["metrics"]["verified_stock_listings"] > 0
            assert data["trends"] and data["affordability_gaps"] and data["opportunities"]
            assert data["geographic_coverage"] and data["assortment"]
            assert any(row["history"] and len(row["current_offers"]) >= 2 for row in data["comparable_prices"])
            assert all(row["is_sample"] and row["country"] == country for row in data["supply"] + data["research"])
            assert {row["kind"] for row in data["research"]} == {
                "indicator", "trade", "finding", "supplier", "programme", "procurement", "wholesale", "material",
            }
        response = api.post(PREFIX + "/analytics/assistant", headers=operator, json={
            "filters": {"mode": "demo", "country": "BZ"},
            "question": "What can you tell me about the population in Belize?",
        }).json()
        assert response["ai_status"] == "assisted" and "Fictional demonstration" in response["basis"]
        assert response["research_sources"] and all(row["is_sample"] for row in response["research_sources"])
        live = market(api, operator, mode="live", country="BZ")
        assert not live["supply"] and not live["research"] and live["metrics"]["requests"] is None


def test_panama_demand_answer_uses_released_counts_instead_of_stock_citations(settings, engine):
    provider = MockProvider(
        Completion('{"answer":"There were 999 requests. [requests]","next_action":"Review coverage."}',
                   "test-model", 30, 8, 38),
        Completion('{"answer":"For this sample, start with cups. [menstrual_cup] [requests]",'
                   '"next_action":"Check cup coverage before testing a small order."}', "test-model", 33, 12, 45,
                   "chatcmpl-test"),
    )
    with TestClient(create_app(settings.model_copy(update={"market_regional_demo": True}), provider)) as api:
        operator = role(api)
        payload = {"filters": {"mode": "demo", "country": "PA"}, "question": "Which products are most requested?"}
        overview = market(api, operator, country="PA")
        path = PREFIX + "/analytics/assistant"
        reviewed = api.post(path, headers=operator, json=payload).json()
        assert reviewed["ai_status"] == "unavailable" and reviewed["mode"] == "reviewed"
        assert reviewed["ai_usage"]["total_tokens"] == 38 and "999" not in reviewed["text"]
        assert "Menstrual cups" in reviewed["text"] and f'{overview["metrics"]["requests"]:,}' in reviewed["text"]
        assert f'{overview["outcomes"]["outside_budget"]:,}' in reviewed["text"]
        assert "delivery costs" in reviewed["next_action"]
        expected = sorted(overview["categories"], key=lambda row: (-row["requests"], row["id"]))[:3]
        assert reviewed["demand_sources"] == [
            {"category": row["id"], "requests": row["requests"]} for row in expected
        ]
        assert reviewed["sources"] == reviewed["source_ids"] == []
        assisted = api.post(path, headers=operator, json=payload).json()
        assert assisted["ai_status"] == "assisted"
        assert assisted["text"].startswith("For this sample, start with cups.")
        assert "522 requests" in assisted["text"] and "[menstrual_cup]" not in assisted["text"]
        assert assisted["next_action"].startswith("Check cup coverage")
        assert assisted["ai_usage"] == {"model": "test-model", "input_tokens": 33, "output_tokens": 12, "total_tokens": 45,
                                        "completion_id": "chatcmpl-test"}
        messages, _ = provider.calls[-1]
        assert messages[0]["role"] == "system" and "[fact_key]" in messages[0]["content"]
        assert json.loads(messages[1]["content"])["intent"] == "demand"
        assert assisted["demand_sources"] == reviewed["demand_sources"] and not assisted["sources"]
        spanish = api.post(path, headers={**operator, "Accept-Language": "es"}, json={
            **payload, "question": "¿Qué productos se solicitan más?", "assist": False,
        }).json()
        assert "Copas menstruales" in spanish["text"] and "1.530" in spanish["text"]


def test_unrecognized_market_question_returns_clarification_without_evidence_or_ai(settings, engine):
    provider = MockProvider()
    with TestClient(create_app(settings.model_copy(update={"market_regional_demo": True}), provider)) as api:
        operator = role(api)
        path = PREFIX + "/analytics/assistant"
        filters = {"mode": "demo", "country": "PA"}
        assert market(api, operator, country="PA")["metrics"]["requests"] > 0
        cases = [
            ("klsakslak", "en", True, "Rephrase your question"),
            ("What is the weather in Panama?", "en", False, "Rephrase your question"),
            ("¿Cómo uso una copa menstrual?", "es", True, "Reformula tu pregunta"),
        ]
        for question, locale, assist, guidance in cases:
            response = api.post(path, headers={**operator, "Accept-Language": locale}, json={
                "filters": filters, "question": question, "assist": assist,
            })
            assert response.status_code == 200
            result = response.json()
            assert result["ai_status"] == "needs_clarification" and result["text"].startswith(guidance)
            assert not any(result[field] for field in (
                "basis", "next_action", "sources", "research_sources", "demand_sources", "ai_usage",
            ))
        assert not provider.calls


def test_market_question_selects_area_and_returns_grouped_sample_pins(api, settings, engine):
    operator = role(api)
    data = api.post(PREFIX + "/analytics/assistant", headers=operator, json={
        "filters": {"mode": "demo", "country": "CR", "administrative_area_1": "San José"},
        "question": "Where can I find pads in Santa Cruze?",
        "assist": False,
    }).json()
    assert data["filters"]["region"] == "sample-santa-cruz"
    assert "Guanacaste" in data["filters"]["administrative_area_1"] and "Santa Cruz" in data["basis"]
    assert data["filters"]["category"] == "disposable_pad" and data["sources"]
    assert not data["demand_sources"]
    overview = market(api, operator, region="sample-santa-cruz")
    assert overview["map_frame"]["zoom"] == 12
    assert all(row["latitude"] is None for row in overview["supply"])
    with TestClient(create_app(settings.model_copy(update={"market_regional_demo": True}))) as regional:
        listings = market(regional, role(regional), country="PA")["supply"]
        positions = {}
        for row in listings:
            if row["latitude"] is not None:
                assert row["is_sample"] and row["position_approximate"]
                point = (row["latitude"], row["longitude"])
                assert positions.setdefault(row["retailer_location_id"], point) == point
        assert len(positions) == 4


def test_live_read_uses_only_approved_snapshot_and_masks_stale_stock(settings, engine, tmp_path):
    filename = tmp_path / "market.json"
    today = utcnow().date().isoformat()
    stock_date = (utcnow().date() - timedelta(days=60)).isoformat()
    common = {
        "country": "CR",
        "is_sample": False,
        "source": "Controlled test source",
        "source_url": "https://example.org/observation",
        "observed_at": today,
        "name": {"en": "Controlled test outlet", "es": "Comercio de prueba"},
    }
    content = {
        "publication_approved": True,
        "reviewed_on": today,
        "cohorts": [
            {
                "country": "CR",
                "region": {"id": "cr-test", "name": "Test area"},
                "category": "tampon",
                "period": CLOSED,
                "requests": 10,
                "outcomes": {"limited_coverage": 10},
                "basis": "sealed_live",
            }
        ],
        "supply": [
            {**common, "id": "test-live-location", "kind": "retailer", "scope": "branch"},
            {
                **common,
                "id": "test-live-stock",
                "kind": "listing",
                "category": "tampon",
                "scope": "branch",
                "stock": "confirmed",
                "stock_observed_at": stock_date,
                "stock_units": 18,
                "availability": "in_stock",
                "price": "2000",
                "currency": "CRC",
                "unit": "pack",
                "pack_quantity": 12,
                "unit_kind": "tampon",
            },
        ],
    }
    filename.write_text(json.dumps(content), encoding="utf-8")
    with TestClient(create_app(settings.model_copy(update={"market_live_snapshot": filename}))) as api:
        business = role(api)
        live = market(api, business, mode="live")
        assert live["metrics"]["requests"] == 10 and live["metrics"]["listings"] == 1
        assert live["metrics"]["verified_stock_listings"] == 0
        assert live["supply"][1]["stock"] == "outdated" and live["supply"][1]["stock_units"] is None
        assert all(not row["is_sample"] for row in live["supply"])
        assert all(row["is_sample"] for row in market(api, business)["supply"])
        content["cohorts"] = []
        filename.write_text(json.dumps(content), encoding="utf-8")
        supply_only = market(api, business, mode="live")
        assert supply_only["metrics"]["requests"] is None and supply_only["metrics"]["listings"] == 1
        content["supply"][0]["is_sample"] = True
        filename.write_text(json.dumps(content), encoding="utf-8")
        result = api.get(PREFIX + "/analytics/overview", headers=business, params={"mode": "live"})
        assert result.status_code == 503


def test_one_discovery_event_for_retries_across_manual_and_guide_plans(api, engine):
    session = role(api, "consumer")
    first = plan(api, session)
    assert first["result"]["discovery_outcome"] == "outside_budget"
    assert contribute(api, first, False).status_code == 422
    guide = api.post(PREFIX + "/guide", json={"message": "How do I use a pad?"})
    assert guide.status_code == 200
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(DemandSignal)) == 0
    a = contribute(api, first).json()
    second = plan(api, session, discovery_channel="assistant")
    b = contribute(api, second).json()
    assert a == b
    with Session(engine) as db:
        event = db.get(DemandSignal, a["id"])
        assert event.market["budget_band"] == "low" and "budget_crc" not in event.market
        assert event.market["channel"] == "manual"
        assert db.scalar(select(func.count()).select_from(DemandSignal)) == 1
    foreign = plan(api, role(api, "consumer"))
    assert api.delete(PREFIX + "/demand/" + a["id"], headers=auth(foreign["token"])).status_code == 404
    assert api.delete(PREFIX + "/demand/" + a["id"], headers=auth(second["token"])).status_code == 204


def test_sealing_hides_small_cells_and_incomplete_partitions(api, engine):
    business = role(api)
    receipts = [
        contribute(api, plan(api, role(api, "consumer"), discovery_channel="assistant")).json()["id"]
        for _ in range(10)
    ]
    withheld = [
        contribute(api, plan(api, role(api, "consumer"), region_id="sample-liberia")).json()["id"]
        for _ in range(9)
    ]
    with Session(engine) as db:
        for id_ in [*receipts, *withheld]:
            event = db.get(DemandSignal, id_)
            event.period = CLOSED
            event.consent_at = datetime(2025, 8, 12, tzinfo=UTC)
            if id_ == receipts[-1]:
                event.market = {**event.market, "outcome": "availability_unknown"}
        db.commit()
        assert market(api, business, start=CLOSED, end=CLOSED)["metrics"]["requests"] is None
        assert publish(db, CLOSED, AFTER_CLOSE)
        assert not publish(db, CLOSED, AFTER_CLOSE)
    result = market(api, business, start=CLOSED, end=CLOSED)
    assert result["release_bases"] == ["sealed_demo"]
    assert result["metrics"]["requests"] == 10 and result["outcomes"] is None
    assert result["metrics"]["without_suitable"] is None and len(result["geography"]) == 1
    assert result["budgets"][0]["requests"] == 10
    export = api.get(PREFIX + "/analytics/export", headers=business, params={"start": CLOSED, "end": CLOSED})
    assert export.status_code == 200 and "text/csv" in export.headers["Content-Type"]
    assert ",overview,,requests,10," in export.text
    assert ",outcome," not in export.text
    assert not any(id_ in export.text for id_ in [*receipts, *withheld])
    with Session(engine) as db:
        assert prune(db, AFTER_CLOSE + timedelta(days=181)) == len(receipts) + len(withheld)
    assert market(api, business, start=CLOSED, end=CLOSED) == result


def test_report_persistence_ownership_and_assistant_bounds(settings, engine):
    mock = MockProvider(
        '{"answer":"[gap_1]","next_action":"Check eligible distribution options."}',
        '{"answer":"[invented]","next_action":"Check coverage."}',
    )
    with TestClient(create_app(settings, mock)) as api:
        owner, other = role(api), role(api)
        evidence = market(api, owner)
        opportunity = evidence["opportunities"][0]
        request = {
            "filters": evidence["filters"],
            "client_request_id": str(uuid4()),
            "purpose": "opportunity",
            "opportunity_id": opportunity["id"],
        }
        response = api.post(PREFIX + "/reports", json=request, headers=owner)
        assert response.status_code == 201
        saved = response.json()
        assert api.post(PREFIX + "/reports", json=request, headers=owner).json() == saved
        assert api.get(PREFIX + "/reports", headers=other).json() == []
        assert api.get(PREFIX + "/reports", headers=owner).json()[0]["id"] == saved["id"]
        route = PREFIX + "/reports/" + saved["id"]
        assert api.get(route, headers=other).status_code == 404
        assert api.get(route, headers=auth(saved["token"])).json()["snapshot"] == saved["snapshot"]
        question = {
            "filters": {"mode": "demo"},
            "question": "Which areas have unmet requests? Private marker F1D2.",
        }
        immediate = api.post(PREFIX + "/analytics/assistant", json={**question, "assist": False}, headers=owner).json()
        assert immediate["mode"] == "reviewed" and immediate["ai_status"] == "ready"
        assert "observed barrier" in immediate["text"] and not mock.calls
        empty = api.post(PREFIX + "/analytics/assistant", json={
            **question, "filters": {"mode": "live"},
        }, headers=owner).json()
        assert empty["ai_status"] == "no_evidence" and not mock.calls
        answer = api.post(PREFIX + "/analytics/assistant", json=question, headers=owner).json()
        assert answer["mode"] == "assisted" and answer["ai_status"] == "assisted"
        assert "observed barrier" in answer["text"]
        assert "F1D2" not in json.dumps(mock.calls)
        answer = api.post(PREFIX + "/analytics/assistant", json=question, headers=owner).json()
        assert answer["mode"] == "reviewed"


def test_exact_variant_prices_history_and_report_export(api, engine):
    headers = role(api)
    now = utcnow()
    with Session(engine) as db:
        listing = db.scalars(select(RetailListing).join(
            PackVariant, (PackVariant.dataset_scope == RetailListing.dataset_scope)
            & (PackVariant.id == RetailListing.variant_id)
        ).where(RetailListing.dataset_scope == "demo", RetailListing.access_type == "retail",
                PackVariant.pack_quantity > 1).order_by(RetailListing.id)).first()
        row = {column.name: getattr(listing, column.name) for column in RetailListing.__table__.columns}
        db.add(Retailer(dataset_scope="demo", id="price-test-shop", source_id=listing.source_id,
                        display_name="Comparable Shop", channel="retail"))
        db.flush()
        db.add(RetailListing(**{**row, "id": "price-test-offer", "external_id": "price-test-external",
                                "retailer_id": "price-test-shop"}))
        db.flush()
        for id_, offer, price, observed in [
            ("competitive-a", listing.id, 3000, now),
            ("competitive-b", "price-test-offer", 2000, now),
            ("competitive-old", "price-test-offer", 1900, now - timedelta(days=5)),
        ]:
            db.add(PriceObservation(dataset_scope="demo", id=id_, import_key=id_, listing_id=offer,
                                    source_id=listing.source_id, currency="CRC", price_crc=price,
                                    price_type="regular", observed_at=observed, ingestion_at=now, original_values={}))
        db.commit()

    evidence = market(api, headers)
    group = next(row for row in evidence["comparable_prices"]
                 if any(offer["listing_id"] == "price-test-offer" for offer in row["current_offers"]))
    assert group["currency"] == "CRC" and group["minimum"] == "2000"
    assert group["median"] == "2500" and group["maximum"] == "3000"
    assert any(offer["price"] == "1900" for offer in group["history"])
    assert evidence["metrics"]["distinct_products"] > 0
    assert any(item["retailer"] == "Comparable Shop" for item in evidence["assortment"])
    assert all(row["requests"] >= 10 for row in evidence["median_budget_bands"])

    answer = api.post(PREFIX + "/analytics/assistant", headers=headers, json={
        "filters": evidence["filters"], "question": "Which retailer has the lowest comparable prices?",
    }).json()
    assert "Comparable Shop" in answer["text"] and "2000" in answer["text"]
    assert answer["mode"] == "reviewed" and len(answer["source_ids"]) >= 2
    highest = api.post(PREFIX + "/analytics/assistant", headers=headers, json={
        "filters": evidence["filters"], "question": "Which retailer has the highest price?",
    }).json()
    assert "highest observed price" in highest["text"] and "3000" in highest["text"]
    saved = api.post(PREFIX + "/reports", headers=headers, json={
        "filters": evidence["filters"], "purpose": "pricing", "client_request_id": str(uuid4()),
    })
    assert saved.status_code == 201
    saved = saved.json()
    path = PREFIX + "/reports/" + saved["id"] + "/export"
    assert api.get(path, headers=role(api)).status_code == 404
    exported = api.get(path, headers=auth(saved["token"]))
    assert exported.status_code == 200
    assert f",price,{group['id']},median,2500,CRC" in exported.text


def test_live_research_independent_of_supply_and_demand(settings, engine):
    dataset = Path(__file__).resolve().parents[2] / "data" / "market"
    adapter = TypeAdapter(list[MarketResearch])
    rows = [row for file in dataset.glob("2026-11-29-*.json")
            for row in adapter.validate_json(file.read_text(encoding="utf-8-sig"))]
    assert rows
    observed = max(row.observed_on for row in rows)
    with Session(engine) as db:
        assert import_snapshot(db, rows, observed)["inserted"] == len(rows)
        assert import_snapshot(db, rows, observed)["unchanged"] == len(rows)
        db.commit()

    mock = MockProvider('{"answer":"[research_1]","next_action":"Compare the source scope."}')
    live_settings = settings.model_copy(update={"dataset_scope": "live", "demo_mode": False})
    with TestClient(create_app(live_settings, mock)) as api:
        operator = auth(api.post(PREFIX + "/sessions", json={"role": "business"}).json()["token"])
        for country in ("BZ", "CR", "GT", "HN", "SV", "NI", "PA"):
            result = market(api, operator, country=country, mode="live", start="2026-11", end="2026-11")
            assert result["metrics"]["requests"] is None and not result["supply"]
            assert {row["country"] for row in result["research"]} == {country}
            assert len({row["code"] for row in result["research"] if row["kind"] == "indicator"}) >= 5
            assert not any(row["noncommercial_only"] for row in result["research"])
        question = {"filters": {"mode": "live", "country": "CR"},
                    "question": "What published population evidence does Belize have? Private marker X49."}
        reviewed = api.post(PREFIX + "/analytics/assistant", headers=operator, json={**question, "assist": False}).json()
        assert reviewed["mode"] == "reviewed" and not mock.calls
        assert "Published research" in reviewed["basis"] and "Population" in reviewed["text"]
        assert reviewed["research_sources"] and {row["country"] for row in reviewed["research_sources"]} == {"BZ"}
        assisted = api.post(PREFIX + "/analytics/assistant", headers=operator, json=question).json()
        assert assisted["ai_status"] == "assisted"
        assert "X49" not in json.dumps(mock.calls)

    with TestClient(create_app(live_settings.model_copy(update={"market_noncommercial_research": True}))) as api:
        operator = auth(api.post(PREFIX + "/sessions", json={"role": "business"}).json()["token"])
        overview = market(api, operator, country="CR", mode="live")
        month = overview["current_month"]
        assert overview["filters"]["end"] == month
        assert overview["filters"]["start"] == month[:4] + "-01"
        assert overview["research_preview"]
        future = api.get(PREFIX + "/analytics/overview", headers=operator, params={"end": "2099-12"})
        assert future.status_code == 422 and future.json()["error"]["code"] == "future_period"
        assert any(row["kind"] == "trade" and row["noncommercial_only"] for row in overview["research"])
        snapshot = api.post(PREFIX + "/reports", headers=operator, json={
            "filters": overview["filters"], "client_request_id": str(uuid4()), "purpose": "overview",
        })
        assert snapshot.status_code == 201
        assert not any(row["noncommercial_only"] for row in snapshot.json()["snapshot"]["research"])
    with TestClient(create_app(settings)) as api:
        assert not market(api, role(api), mode="demo", country="BZ")["research"]
