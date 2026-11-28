import calendar
from collections import defaultdict
from datetime import datetime
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import CatalogRecord, DemandRelease, DemandSignal, SavedPlan
from app.schemas import DemandBucket, DemandReport, Opportunity, Preferences
from app.services.matching import CATEGORIES
from app.services.plans import authorized_plan, insert_once, insert_record, local_month

MINIMUM_COHORT = 10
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


def contribute(db: Session, plan: SavedPlan, now: datetime) -> str:
    preferences = Preferences.model_validate(plan.data["preferences"])
    coverage = plan.data["result"].get("coverage") or {}
    region = coverage.get("anchor_region") if preferences.access_area else preferences.region_id
    if region not in REGIONS:
        raise ApiError("invalid_input", 422)
    if preferences.categories:
        category = preferences.categories[0] if len(preferences.categories) == 1 else "either"
    else:
        category = preferences.category or CATEGORIES.get(
            preferences.product_preference, preferences.product_preference
        )
    outcome = plan.data["result"]["outcome"]
    insert = insert_record(
        db,
        DemandSignal,
        {
            "id": str(uuid4()),
            "plan_id": plan.id,
            "region_id": region,
            "category": category,
            "quantity": preferences.quantity,
            "matched": None if outcome == "uncertain" else outcome == "matched",
            "period": local_month(now),
            "consent_at": now,
        },
    )
    statement = insert.on_conflict_do_update(
        index_elements=["plan_id"],
        set_={"plan_id": insert.excluded.plan_id},
    ).returning(DemandSignal.id)
    signal_id = db.execute(statement).scalar_one()
    db.commit()
    return signal_id


def withdraw(db: Session, signal_id: str, token: str) -> None:
    signal = db.get(DemandSignal, signal_id)
    if signal:
        authorized_plan(db, signal.plan_id, token, "consumer")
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
        counts = aggregate.setdefault(key, dict(requests=0, unmatched=0, matched=0, known_outcomes=0))
        for name in counts:
            counts[name] += group[name]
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


def publish(db: Session, period: str, now: datetime) -> bool:
    if period >= local_month(now):
        raise ValueError("Only closed calendar months can be released")
    if db.get(DemandRelease, period):
        return False

    by_group = defaultdict(list)
    statement = select(DemandSignal).where(DemandSignal.period == period)
    for signal in db.scalars(statement):
        by_group[(signal.region_id, signal.category)].append(signal.matched)
    groups = [
        dict(
            region_id=region,
            category=category,
            requests=len(outcomes),
            matched=outcomes.count(True),
            unmatched=outcomes.count(False),
            known_outcomes=sum(outcome is not None for outcome in outcomes),
        )
        for (region, category), outcomes in sorted(by_group.items())
        if len(outcomes) >= MINIMUM_COHORT
    ]
    insert_once(db, DemandRelease, {"period": period, "groups": groups}, ["period"])
    db.commit()
    return True
