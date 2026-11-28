from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import CatalogRecord, DemandSignal, SavedPlan, utcnow
from app.seed import seed
from app.services.demand import publish

PREFIX = "/api/v1"
SANTA_CRUZ = "sample-santa-cruz"
CONSUMER = {"region_id": SANTA_CRUZ, "product_preference": "disposable", "budget_crc": 2000, "quantity": 8}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def role(api, name):
    response = api.post(f"{PREFIX}/demo/session", json={"role": name})
    assert response.status_code == 201, response.json()
    return auth(response.json()["token"])


def saved_consumer(api, headers, prefs=CONSUMER, key=None):
    payload = {"client_request_id": key or str(uuid4()), "preferences": prefs}
    response = api.post(f"{PREFIX}/plans", json=payload, headers=headers)
    assert response.status_code == 201, response.json()
    return response.json()


def test_health_unready_and_seed_idempotency(api, engine):
    assert api.get("/health").json() == {"status": "ok"}
    assert api.get("/ready").json() == {"status": "ready"}
    with TestClient(
        create_app(api.app.state.settings.model_copy(update={"database_url": None}))
    ) as unconfigured:
        assert unconfigured.get("/health").status_code == 200
        assert unconfigured.get("/ready").status_code == 503
    with Session(engine) as db:
        before = db.scalar(select(func.count()).select_from(CatalogRecord))
        seed(db, utcnow())
        after = db.scalar(select(func.count()).select_from(CatalogRecord))
    assert before == after


def test_consumer_pack_affordability_preference_and_unknown(api):
    normal = api.post(f"{PREFIX}/recommendations", json=CONSUMER).json()
    assert normal["outcome"] == "matched"
    assert len(normal["matches"]) == 1
    assert normal["matches"][0]["total_crc"] == 1750
    assert any("stock_outdated" in item["reasons"] for item in normal["over_budget"])
    assert all(item["listing"]["category"] == "disposable_pad" for item in normal["matches"])
    two_packs = api.post(f"{PREFIX}/recommendations", json={**CONSUMER, "quantity": 9}).json()
    assert two_packs["outcome"] == "unmatched"
    assert any(
        option["packs_required"] == 2 and option["total_crc"] == 3500 for option in two_packs["over_budget"]
    )

    unknown = api.post(f"{PREFIX}/recommendations", json={**CONSUMER, "region_id": "sample-nicoya"}).json()
    assert unknown["outcome"] == "uncertain"
    assert not unknown["matches"]
    assert unknown["verify_first"][0]["total_crc"] is None
    assert unknown["verify_first"][0]["stock_status"] == "unknown"

    no_match = api.post(f"{PREFIX}/recommendations", json={**CONSUMER, "budget_crc": 300}).json()
    assert no_match["outcome"] == "unmatched" and no_match["community"]
    assert no_match["community"][0]["total_crc"] is None
    assert "reusable_pad" in no_match["alternatives"]


def test_reusable_needs_care_and_travel_constraints(api):
    criteria = {**CONSUMER, "product_preference": "reusable", "budget_crc": 4000, "quantity": 4}
    unknown = api.post(f"{PREFIX}/recommendations", json=criteria).json()
    assert unknown["matches"] == []
    assert "care_unknown" in unknown["verify_first"][0]["reasons"]
    supported = api.post(f"{PREFIX}/recommendations", json={**criteria, "care_access": "yes"}).json()
    assert supported["matches"][0]["listing"]["category"] == "reusable_pad"
    unavailable = api.post(f"{PREFIX}/recommendations", json={**criteria, "care_access": "no"}).json()
    assert unavailable["matches"] == []
    delivery_only = api.post(
        f"{PREFIX}/recommendations",
        json={
            **criteria,
            "care_access": "yes",
            "pickup": "delivery_only",
        },
    ).json()
    assert delivery_only["matches"] == []


def test_plan_scope_and_idempotency(api, engine):
    consumer = role(api, "consumer")
    business = role(api, "business")
    key = str(uuid4())
    first = saved_consumer(api, consumer, key=key)
    assert first == saved_consumer(api, consumer, key=key)
    plan_url = f"{PREFIX}/plans/{first['id']}"
    assert api.get(plan_url).status_code == 401
    assert api.get(plan_url, headers=consumer).status_code == 404
    assert api.get(plan_url, headers=business).status_code == 404
    assert api.get(plan_url, headers=auth(first["token"])).json()["preferences"]["budget_crc"] == 2000
    assert (
        api.get(f"{PREFIX}/production-plans/{first['id']}", headers=auth(first["token"])).status_code == 404
    )
    assert (
        api.post(
            f"{PREFIX}/plans",
            headers=business,
            json={"client_request_id": key, "preferences": CONSUMER},
        ).status_code
        == 403
    )
    assert (
        api.post(
            f"{PREFIX}/plans",
            headers=consumer,
            json={
                "client_request_id": key,
                "preferences": {**CONSUMER, "budget_crc": 300},
            },
        ).status_code
        == 409
    )
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(SavedPlan)) == 1
        assert db.scalar(select(func.count()).select_from(DemandSignal)) == 0


def test_consent_retry_withdraw_and_monthly_privacy(api, engine):
    consumer = role(api, "consumer")
    business = role(api, "business")
    report_url = f"{PREFIX}/analytics/demand"
    baseline = api.get(report_url, headers=business).json()
    assert api.get(report_url, headers=consumer).status_code == 403
    target = next(
        group
        for group in baseline["groups"]
        if group["region_id"] == SANTA_CRUZ and group["category"] == "disposable_pad"
    )
    assert target["requests"] >= 10
    small = next(
        group
        for group in baseline["groups"]
        if group["region_id"] == "sample-liberia" and group["category"] == "reusable_pad"
    )
    assert small["status"] == "suppressed" and small["requests"] is None
    month = "2025-08"
    ids = []
    for _ in range(10):
        consumer = role(api, "consumer")
        plan = saved_consumer(api, consumer, prefs={**CONSUMER, "budget_crc": 300})
        body = {"plan_id": plan["id"], "consent": True}
        headers = auth(plan["token"])
        if not ids:
            declined = api.post(f"{PREFIX}/demand", headers=headers, json={**body, "consent": False})
            assert declined.status_code == 422
            assert api.post(f"{PREFIX}/demand", headers=consumer, json=body).status_code == 404
        response = api.post(f"{PREFIX}/demand", headers=headers, json=body)
        assert response.status_code == 201
        receipt = response.json()
        assert api.post(f"{PREFIX}/demand", headers=headers, json=body).json() == receipt
        ids.append((receipt["id"], headers, plan["id"]))
    assert api.get(report_url, headers=business).json() == baseline

    with Session(engine) as db:
        for signal in db.scalars(select(DemandSignal)):
            signal.period = month
            signal.consent_at = datetime(2025, 8, 15, tzinfo=UTC)
        db.commit()

        assert all(
            group["status"] == "suppressed"
            for group in api.get(
                report_url,
                headers=business,
                params={"period": month},
            ).json()["groups"]
        )
        assert publish(db, month, datetime(2025, 9, 2, tzinfo=UTC))
        assert not publish(db, month, datetime(2025, 9, 2, tzinfo=UTC))

    published = api.get(report_url, headers=business, params={"period": month}).json()
    row = next(
        group
        for group in published["groups"]
        if group["region_id"] == SANTA_CRUZ and group["category"] == "disposable_pad"
    )
    assert row["unmatched"] == row["requests"] == row["known_outcomes"] == 10
    signal, owner, plan_id = ids[0]
    assert api.delete(f"{PREFIX}/demand/{signal}", headers=business).status_code == 404
    assert api.delete(f"{PREFIX}/demand/{signal}", headers=owner).status_code == 204
    assert api.delete(f"{PREFIX}/demand/{signal}", headers=owner).status_code == 204
    assert api.get(f"{PREFIX}/plans/{plan_id}", headers=owner).json()["demand_id"] is None
    assert api.get(report_url, headers=business, params={"period": month}).json() == published


def test_material_units_unknown_cost_and_plan_persistence(api):
    business = role(api, "business")
    period = api.get(f"{PREFIX}/analytics/demand", headers=business).json()["period"]
    body = {
        "opportunity": {
            "region_id": SANTA_CRUZ,
            "category": "disposable_pad",
            "period": period,
            "production_quantity": 100,
        },
        "material_role": "absorbent_core",
        "quantity": "5000",
        "unit": "g",
        "budget_crc": 12000,
    }
    assert api.get(f"{PREFIX}/materials", headers=role(api, "consumer")).status_code == 403
    response = api.post(f"{PREFIX}/sourcing", headers=business, json=body)
    assert response.status_code == 200, response.json()
    result = response.json()
    eligible = {item["lot"]["id"]: item for item in result["eligible"]}
    assert "sample-unknown-mix" not in eligible
    assert "sample-rejected-textile" not in eligible
    assert "sample-stale-cotton" not in eligible
    assert eligible["sample-surplus-roll"]["estimated_cost_crc"] is None
    offcuts = eligible["sample-cotton-offcuts"]
    assert float(offcuts["quantity"]) == 25000
    assert float(offcuts["unit_price_crc"]) == 1.8
    assert float(offcuts["estimated_cost_crc"]) == 11500
    assert offcuts["budget_status"] == "within"
    plan_endpoint = f"{PREFIX}/production-plans"
    payload = {**body, "client_request_id": str(uuid4()), "lot_ids": ["sample-cotton-offcuts"]}
    assert (
        api.post(
            plan_endpoint,
            headers=business,
            json={
                **payload,
                "lot_ids": ["sample-rejected-textile"],
            },
        ).status_code
        == 422
    )
    created = api.post(plan_endpoint, headers=business, json=payload)
    assert created.status_code == 201, created.json()
    plan = created.json()
    assert api.post(plan_endpoint, headers=business, json=payload).json() == plan
    assert api.get(f"{plan_endpoint}/{plan['id']}", headers=business).status_code == 404
    reopened = api.get(f"{plan_endpoint}/{plan['id']}", headers=auth(plan["token"])).json()
    assert reopened["lot_ids"] == ["sample-cotton-offcuts"] and float(reopened["estimated_cost_crc"]) == 11500
    bundle = api.post(
        plan_endpoint,
        headers=business,
        json={
            **payload,
            "client_request_id": str(uuid4()),
            "lot_ids": ["sample-cotton-offcuts", "sample-new-cotton"],
        },
    ).json()
    assert float(bundle["estimated_cost_crc"]) == 15750


def test_cors_and_localized_validation(api):
    invalid = api.post(
        f"{PREFIX}/recommendations",
        headers={"Accept-Language": "en"},
        json={
            **CONSUMER,
            "budget_crc": -1,
            "medical_notes": "not collected",
        },
    )
    assert invalid.json() == {
        "error": {"code": "invalid_input", "message": "Check the information you entered."}
    }
    big = api.post(f"{PREFIX}/chat", json={"message": "x" * 17_000})
    assert big.status_code == 413 and big.json()["error"]["code"] == "too_large"
    assert (
        api.get(f"{PREFIX}/products", headers={"Origin": "http://localhost:8081"}).headers[
            "access-control-allow-origin"
        ]
        == "http://localhost:8081"
    )
    assert (
        "access-control-allow-origin"
        not in api.get(
            f"{PREFIX}/products",
            headers={"Origin": "https://example.invalid"},
        ).headers
    )
