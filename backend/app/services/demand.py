import calendar
import hmac
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.catalogue.normalize import normalized
from app.errors import ApiError
from app.models import CatalogRecord, DemandRelease, DemandSignal, SavedPlan
from app.schemas import DemandBucket, DemandReport, Opportunity, Preferences, Recommendations
from app.services.matching import CATEGORIES
from app.services.plans import digest, insert_record, local_month, plan_data
from app.services.search_evidence import classify

MINIMUM_COHORT = 10
RETAIN_DAYS = 180
REGIONS = ("sample-santa-cruz", "sample-nicoya", "sample-liberia", "sample-tamarindo")
CATEGORIES_IN_REPORT = (
    "disposable_pad",
    "reusable_pad",
    "tampon",
    "menstrual_cup",
    "menstrual_disc",
    "period_underwear",
    "pantyliner",
    "other",
    "either",
    "unsure",
)


BUDGET_BREAKS = {
    "CRC": (2500, 5000),
    "USD": (5, 10),
    "BZD": (10, 20),
    "GTQ": (40, 80),
    "HNL": (130, 260),
    "NIO": (180, 360),
    "PAB": (5, 10),
    "MXN": (100, 200),
    "CAD": (7, 14),
    "EUR": (5, 10),
}


def budget_range(currency: str, amount: Decimal) -> str:
    first, second = BUDGET_BREAKS[currency]
    if amount == 0:
        return "free"
    if amount < first:
        return "low"
    return "medium" if amount < second else "high"


def event_scope(plan: SavedPlan) -> dict | None:
    preferences = Preferences.model_validate(plan.data["preferences"])
    result = Recommendations.model_validate(plan.data["result"])
    coverage = result.coverage
    region = coverage.anchor_region if coverage else preferences.region_id
    country, label = coverage.country if coverage else "CR", None
    if region not in REGIONS:
        if not (coverage and coverage.locality and coverage.locality.division):
            return None
        label = coverage.locality.division
        area = re.sub(r"[^a-z0-9]+", "-", normalized(label)).strip("-")[:53].rstrip("-")
        if not area:
            return None
        region = country.lower() + "-" + area
    if preferences.categories:
        category = preferences.categories[0] if len(preferences.categories) == 1 else "either"
    else:
        category = preferences.category or CATEGORIES.get(
            preferences.product_preference, preferences.product_preference
        )
    categories = preferences.categories or ([preferences.category] if preferences.category else [])
    if not categories and category not in {"either", "unsure"}:
        categories = [category]
    budget = preferences.budget_input
    amount = budget.amount if budget else preferences.budget_crc
    currency = budget.currency if budget else "CRC"
    band = budget_range(currency, amount) if amount is not None else None
    if preferences.free_only:
        band = "free"
    return {
        "mode": "demo",
        "country": country,
        "region_id": region,
        "region_label": label,
        "category": category,
        "categories": categories,
        "budget_currency": currency if band else None,
        "budget_band": band,
        "outcome": result.discovery_outcome or classify(result),
        "eligible_matches": len(result.matches),
        "channel": preferences.discovery_channel or "manual",
    }


def event_key(plan: SavedPlan, scope: dict) -> str:
    identity = [
        scope[field]
        for field in ("country", "region_id", "category", "categories", "budget_currency", "budget_band")
    ]
    return digest(json.dumps([plan.owner_id, local_month(plan_data(plan)["created_at"]), identity]))


def receipt_for_plan(db: Session, plan: SavedPlan) -> str | None:
    existing = db.scalar(select(DemandSignal.id).where(DemandSignal.plan_id == plan.id))
    scope = event_scope(plan) if not existing else None
    if scope:
        return db.scalar(select(DemandSignal.id).where(DemandSignal.event_key == event_key(plan, scope)))
    return existing


def contribute(db: Session, plan: SavedPlan, now: datetime) -> str:
    existing = receipt_for_plan(db, plan)
    if existing:
        return existing
    scope = event_scope(plan)
    if scope is None:
        raise ApiError("invalid_input", 422)
    key = event_key(plan, scope)
    outcome = plan.data["result"]["outcome"]
    insert = insert_record(
        db,
        DemandSignal,
        {
            "id": str(uuid4()),
            "plan_id": plan.id,
            "region_id": scope["region_id"],
            "category": scope["category"],
            "quantity": plan.data["preferences"].get("quantity"),
            "matched": None if outcome == "uncertain" else outcome == "matched",
            "period": local_month(now),
            "consent_at": now,
            "event_key": key,
            "market": scope,
        },
    )
    db.execute(insert.on_conflict_do_nothing())
    signal_id = db.scalar(select(DemandSignal.id).where(DemandSignal.event_key == key))
    db.commit()
    return signal_id


def withdraw(db: Session, signal_id: str, token: str) -> None:
    signal = db.get(DemandSignal, signal_id)
    if signal:
        plan = db.scalar(
            select(SavedPlan).where(SavedPlan.token_hash == digest(token), SavedPlan.kind == "consumer")
        )
        if plan is None or not hmac.compare_digest(receipt_for_plan(db, plan) or "", signal_id):
            raise ApiError("not_found", 404)
        db.execute(delete(DemandSignal).where(DemandSignal.id == signal_id))
        db.commit()


def report(db: Session, period: str | None, now: datetime) -> DemandReport:
    baseline = {
        record.id: record.data
        for record in db.scalars(select(CatalogRecord).where(CatalogRecord.kind == "demand_baseline"))
    }
    published = {release.period: release.groups for release in db.scalars(select(DemandRelease))}
    periods = sorted({*baseline, *published, local_month(now)}, reverse=True)
    period = period or (max(baseline) if baseline else periods[0])
    aggregate = {}
    for group in [*baseline.get(period, {}).get("groups", []), *published.get(period, [])]:
        key = (group["region_id"], group["category"])
        if group["requests"] < MINIMUM_COHORT:
            continue
        aggregate[key] = {
            name: group[name] for name in ("requests", "unmatched", "matched", "known_outcomes")
        }
    groups = [
        DemandBucket(
            region_id=region,
            category=category,
            period=period,
            status="reported" if (region, category) in aggregate else "suppressed",
            **aggregate.get((region, category), {}),
        )
        for region in REGIONS
        for category in CATEGORIES_IN_REPORT
    ]
    year, month = map(int, period.split("-"))
    coverage = "none"
    if period in published:
        coverage = "published_sample"
    elif period in baseline:
        coverage = "synthetic_baseline"
    return DemandReport(
        period=period,
        periods=periods,
        start_date=f"{period}-01",
        end_date=f"{period}-{calendar.monthrange(year, month)[1]}",
        minimum_cohort=MINIMUM_COHORT,
        coverage=coverage,
        groups=groups,
    )


def ensure_opportunity(db: Session, opportunity: Opportunity, now: datetime) -> None:
    data = report(db, opportunity.period, now)
    if not any(
        group.region_id == opportunity.region_id
        and group.category == opportunity.category
        and group.status == "reported"
        for group in data.groups
    ):
        raise ApiError("opportunity_unavailable", 422)


def safe_partition(counts) -> bool:
    return all(count == 0 or count >= MINIMUM_COHORT for count in counts)


def group_release(region: str, category: str, signals: list[DemandSignal]) -> dict:
    market = [signal.market or {} for signal in signals]
    detailed = Counter(item.get("outcome", "unknown") for item in market)
    outcomes = Counter(signal.matched for signal in signals)
    breakdown = dict(detailed) if safe_partition(detailed.values()) else None
    budget = Counter((item.get("budget_currency") or "", item.get("budget_band") or "") for item in market)
    return dict(
        region_id=region,
        category=category,
        requests=len(signals),
        matched=outcomes[True] if breakdown is not None and safe_partition(outcomes.values()) else None,
        unmatched=outcomes[False] if breakdown is not None and safe_partition(outcomes.values()) else None,
        known_outcomes=outcomes[True] + outcomes[False]
        if breakdown is not None and safe_partition(outcomes.values())
        else None,
        country=market[0].get("country", "CR"),
        region_label=market[0].get("region_label"),
        outcomes=breakdown,
        budgets=[
            dict(currency=currency, band=band, requests=count)
            for (currency, band), count in sorted(budget.items())
            if currency
        ]
        if safe_partition(budget.values())
        else [],
    )


def publish(db: Session, period: str, now: datetime) -> bool:
    if period >= local_month(now):
        raise ValueError("Only closed calendar months can be released")
    if db.get(DemandRelease, period):
        return False

    by_group = defaultdict(dict)
    statement = (
        select(DemandSignal, SavedPlan.owner_id)
        .join(SavedPlan, SavedPlan.id == DemandSignal.plan_id)
        .where(DemandSignal.period == period)
        .order_by(DemandSignal.consent_at.desc(), DemandSignal.id)
    )
    for signal, owner_id in db.execute(statement):
        by_group[(signal.region_id, signal.category)].setdefault(owner_id, signal)
    groups = [
        group_release(region, category, list(signals.values()))
        for (region, category), signals in sorted(by_group.items())
        if len(signals) >= MINIMUM_COHORT
    ]
    statement = insert_record(db, DemandRelease, {"period": period, "groups": groups})
    released = db.execute(statement.on_conflict_do_nothing(index_elements=["period"])).rowcount
    db.commit()
    return released == 1


def prune(db: Session, now: datetime) -> int:
    expired = delete(DemandSignal).where(DemandSignal.consent_at < now - timedelta(days=RETAIN_DAYS))
    count = db.execute(expired).rowcount
    db.commit()
    return count
