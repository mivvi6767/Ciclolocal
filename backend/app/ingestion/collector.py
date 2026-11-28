"""Durable budget, acquisition audit and transactional catalogue writes."""

from datetime import UTC, datetime, timedelta
from random import uniform
from time import monotonic, sleep
from uuid import uuid4

import httpx
from sqlalchemy import case, delete, func, or_, select

from app.catalogue.ingest import Batch
from app.catalogue.models import CollectorLease, IngestionRun, Source
from app.catalogue.normalize import key
from app.ingestion.firecrawl import FetchError, check_origin, normalized_branch, normalized_offer, scrape
from app.ingestion.registry import ApprovedBranchPage, valid_config
from app.models import utcnow
from app.services.plans import insert_record

LOCK = "live-firecrawl"
DEADLINE = 480
LEASE = timedelta(minutes=15)


def acquire(db, owner, now):
    statement = insert_record(db, CollectorLease, {"id": LOCK, "owner": owner, "expires_at": now + LEASE})
    acquired = db.execute(
        statement.on_conflict_do_update(
            index_elements=["id"],
            set_={"owner": owner, "expires_at": now + LEASE},
            where=CollectorLease.expires_at <= now,
        ).returning(CollectorLease.id)
    ).scalar()
    db.commit()
    return acquired


def debit(db, run, settings, now, *, cost_per_call=None) -> bool:
    reported = func.coalesce(IngestionRun.reported_credits, 0)
    cost = case((reported > IngestionRun.estimated_credits, reported), else_=IngestionRun.estimated_credits)
    start_day = datetime(now.year, now.month, now.day, tzinfo=UTC)
    if run.started_at.date() != now.date():
        return False
    lease = db.get(CollectorLease, LOCK, populate_existing=True)
    if not lease or lease.owner != run.id or lease.expires_at.replace(tzinfo=UTC) <= now:
        return False
    start_month = start_day.replace(day=1)
    per_call = cost_per_call or settings.ingestion_credits_per_call
    for start, cap in (
        (start_day, settings.ingestion_daily_credits),
        (start_month, settings.ingestion_monthly_credits),
    ):
        used = db.scalar(select(func.sum(cost)).where(IngestionRun.started_at >= start)) or 0
        if used + per_call > cap:
            return False
    run.estimated_credits += per_call
    db.commit()
    return True


def planned(db, source_id: str | None, now):
    statement = select(Source).where(Source.dataset_scope == "live", Source.enabled.is_(True))
    if source_id:
        statement = statement.where(Source.id == source_id)
    else:
        statement = statement.where(or_(Source.next_due_at.is_(None), Source.next_due_at <= now))
    return [
        (source, config)
        for source in db.scalars(statement.order_by(Source.next_due_at, Source.id))
        if (config := valid_config(source))
    ]


def audit(db, run, item, status, reported=None):
    run.items = [*run.items, {**item, "status": status}]
    run.counts = {**run.counts, status: run.counts.get(status, 0) + 1}
    if reported is not None:
        run.reported_credits = (run.reported_credits or 0) + reported
    db.commit()


def run_collection(
    db,
    settings,
    *,
    source_id=None,
    max_pages=None,
    mode="apply",
    http=None,
    preflight=check_origin,
    pause=sleep,
    clock=utcnow,
):
    if mode != "offline" and not settings.ingestion_enabled:
        return {"status": "disabled"}
    if mode != "offline" and not settings.firecrawl_api_key.get_secret_value():
        return {"status": "missing_firecrawl_key"}
    if settings.catalogue_scope != "live":
        return {"status": "live_scope_required"}
    limit = min(max_pages or settings.ingestion_max_pages, settings.ingestion_max_pages)
    if mode == "offline":
        targets = planned(db, source_id, clock())
        count = min(limit, sum(min(len(config.pages), config.max_pages) for _, config in targets))
        return {
            "status": "planned" if count else "no_eligible_sources",
            "pages": count,
            "estimated_credits": 0,
        }

    owner = str(uuid4())
    now = clock()
    if not acquire(db, owner, now):
        return {"status": "overlap"}
    client = http or httpx.Client(timeout=httpx.Timeout(18, connect=4), trust_env=False)
    deadline = monotonic() + DEADLINE
    run = None
    try:
        targets = planned(db, source_id, now)
        if not targets:
            return {"status": "no_eligible_sources"}
        run = IngestionRun(
            id=owner,
            source_id=source_id,
            started_at=now,
            status="running",
            estimated_credits=0,
            counts={},
            items=[],
        )
        db.add(run)
        db.commit()
        remaining = limit
        stopped = None
        for source, config in targets:
            pages = config.pages[: config.max_pages]
            successes = 0
            for page in pages:
                if not remaining or stopped:
                    break
                remaining -= 1
                outcome, credits = collect_page(
                    db, run, settings, source, page, config, mode, client, deadline, preflight, pause, clock
                )
                audit(
                    db,
                    run,
                    {"id": key("page", page.url), "source": source.id, "url": page.url},
                    outcome,
                    credits,
                )
                successes += outcome in ("inserted", "duplicate", "validated")
                if outcome in ("credit_cap", "deadline"):
                    stopped = outcome
            if mode == "apply" and successes == len(pages):
                source.last_success_at = clock()
                source.next_due_at = source.last_success_at + timedelta(days=config.interval_days)
                db.commit()
            if not remaining or stopped:
                break
        run.status = stopped or (
            "complete"
            if run.items
            and all(item["status"] in ("inserted", "duplicate", "validated") for item in run.items)
            else "partial"
        )
        run.finished_at = clock()
        db.commit()
        return {
            "id": owner,
            "status": run.status,
            "counts": run.counts,
            "estimated_credits": run.estimated_credits,
            "reported_credits": run.reported_credits,
        }
    except Exception:
        db.rollback()
        if run is not None and db.get(IngestionRun, owner) is not None:
            run.status = "aborted"
            run.finished_at = clock()
            db.commit()
        raise
    finally:
        if http is None:
            client.close()
        db.execute(delete(CollectorLease).where(CollectorLease.id == LOCK, CollectorLease.owner == owner))
        db.commit()


def collect_page(db, run, settings, source, page, config, mode, client, deadline, preflight, pause, clock):
    response = None
    for attempt in range(2):
        if monotonic() >= deadline:
            return "deadline", None
        try:
            preflight(client, page.url)
            if not debit(db, run, settings, clock()):
                return "credit_cap", None
            response = scrape(
                client,
                settings.firecrawl_api_key.get_secret_value(),
                page.url,
                {item.url for item in config.pages},
                deadline=deadline,
            )
            break
        except FetchError as error:
            if not error.retry or attempt == 1:
                return str(error), None
            delay = error.wait or uniform(0.3, 1.3)
            if monotonic() + delay >= deadline:
                return "deadline", None
            pause(delay)
    observed = clock()
    try:
        branch = normalized_branch(response, source, page, observed) if isinstance(page, ApprovedBranchPage) else None
        offer = normalized_offer(response, source, page, observed) if branch is None else None
        try:
            with db.begin_nested():
                current = db.scalar(
                    select(Source)
                    .where(Source.id == source.id, Source.dataset_scope == "live")
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                if not current or not current.enabled or valid_config(current) != config:
                    return "source_changed", response.credits
                batch = Batch(db, source.id, "live", clock())
                inserted = batch.record_branch(current, branch) if branch else batch.record(*offer)
                if mode == "apply":
                    batch.write(db)
        except ValueError:
            return "identity_requires_review", response.credits
    except ValueError as error:
        return str(error), response.credits
    return ("validated" if mode != "apply" else "inserted" if inserted else "duplicate"), response.credits
