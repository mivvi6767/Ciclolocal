"""Populate the regional prototype catalogue within one Firecrawl budget."""

import argparse
import asyncio
import json
from collections import Counter
from datetime import timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.identity_models import CatalogueAIDecision, ProductMembership, VariantMembership
from app.catalogue.models import CommunityProgram, IngestionRun, PackVariant, Retailer, RetailListing
from app.catalogue.normalize import key
from app.config import Settings
from app.database import make_engine
from app.ingestion.prototype import SEARCH_COST, run_prototype
from app.ingestion.prototype_facts import COUNTRY_INFO
from app.ingestion.semantic import process_work
from app.models import utcnow

USAGE_URL = "https://api.firecrawl.dev/v2/team/credit-usage"


def remaining_credits(client, secret):
    response = client.get(USAGE_URL, headers={"Authorization": f"Bearer {secret}"})
    response.raise_for_status()
    payload = response.json()
    data = payload.get("data") if isinstance(payload, dict) and payload.get("success") is True else None
    amount = data.get("remainingCredits") if isinstance(data, dict) else None
    if type(amount) is not int or amount < 0:
        raise ValueError("invalid_credit_balance")
    return amount


def regional_plan(db, now):
    used = set()
    country_attempts = Counter()
    actions = db.scalars(select(IngestionRun.items).where(
        IngestionRun.started_at >= now - timedelta(days=7),
        IngestionRun.operation.in_(("prototype-all", "prototype-discover", "prototype-community")),
    ))
    for batch in actions:
        for item in batch:
            if item.get("status") == "search_complete":
                used.add(item.get("query_key"))
                country_attempts[item.get("country"), item.get("kind")] += 1
    rounds = []
    for kind, phrases in (
        ("product", ("toallas sanitarias tampones protectores diarios supermercado farmacia precio",
                     "sanitary pads tampons pantyliners pharmacy supermarket shop price")),
        ("community", ("programa entrega productos menstruales donación ONG fundación",
                       "menstrual product distribution programme charity nonprofit")),
        ("product", ("copa menstrual disco menstrual toallas reutilizables ropa interior menstrual tienda precio",
                     "menstrual cups discs reusable pads period underwear shop price")),
        ("product", ("farmacia toallas femeninas tampones protectores comprar catálogo",
                     "menstrual care catalog pharmacy disposable pads tampons pantyliners buy")),
    ):
        queries = []
        for country, (en, es, city) in COUNTRY_INFO.items():
            primary, secondary = (1, 0) if country == "BZ" else (0, 1)
            for language in (primary, secondary):
                name = (es, en)[language]
                query = f"{name} {city} {phrases[language]}"
                if key(country, kind, query) not in used:
                    queries.append((language != primary, country_attempts[country, kind], country, kind, query))
        rounds.append(sorted(queries))
    primary = [[entry[2:] for entry in batch if not entry[0]] for batch in rounds]
    secondary = [[entry[2:] for entry in batch if entry[0]] for batch in rounds]
    return [entry for batch in primary + secondary for entry in batch]


def preview_counts(db):
    product = select(RetailListing.country_code, func.count()).where(RetailListing.dataset_scope == "preview")
    identities = select(func.count(func.distinct(func.coalesce(ProductMembership.canonical_id, PackVariant.product_id)))) \
        .join_from(RetailListing, PackVariant, (RetailListing.dataset_scope == PackVariant.dataset_scope)
                   & (RetailListing.variant_id == PackVariant.id)).outerjoin(ProductMembership,
             (ProductMembership.dataset_scope == PackVariant.dataset_scope) & (ProductMembership.id == PackVariant.product_id))
    def count(model):
        return db.scalar(select(func.count()).select_from(model).where(model.dataset_scope == "preview"))
    return {
        "offers_by_country": dict(db.execute(product.group_by(RetailListing.country_code)).all()),
        "offers": count(RetailListing), "unique_products": db.scalar(identities.where(RetailListing.dataset_scope == "preview")),
        "retailers_with_offers": db.scalar(select(func.count(func.distinct(RetailListing.retailer_id)))
                                           .where(RetailListing.dataset_scope == "preview")),
        "discovered_retailer_sources": count(Retailer),
        "community_programs": count(CommunityProgram),
        "product_links": count(ProductMembership), "variant_links": count(VariantMembership),
        "pending_semantic": db.scalar(select(func.count()).select_from(CatalogueAIDecision).where(
            CatalogueAIDecision.dataset_scope == "preview", CatalogueAIDecision.status == "pending_provider")),
    }


def populate(db, settings, args, client):
    before = preview_counts(db)
    now = utcnow()
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    runs = db.execute(select(IngestionRun.started_at, IngestionRun.estimated_credits, IngestionRun.reported_credits)
                      .where(IngestionRun.started_at >= day.replace(day=1))).all()
    spent = [(started.date(), max(reserved, reported or 0)) for started, reserved, reported in runs]
    budget = max(0, min(args.max_credits,
                        settings.ingestion_daily_credits - sum(credits for date, credits in spent if date == day.date()),
                        settings.ingestion_monthly_credits - sum(credits for _, credits in spent)))
    plan = regional_plan(db, now)
    if args.dry_run:
        return {"status": "planned", "local_budget": budget, "before": before, "planned_countries": list(COUNTRY_INFO),
                "untried_queries": len(plan)}
    secret = settings.firecrawl_api_key.get_secret_value().strip()
    if not settings.ingestion_enabled or not secret:
        return {"status": "disabled" if not settings.ingestion_enabled else "missing_firecrawl_key", "before": before}
    try:
        balance = remaining_credits(client, secret)
    except (httpx.HTTPError, ValueError):
        return {"status": "credit_balance_unavailable", "before": before}
    budget = min(balance, budget)
    if budget < min(SEARCH_COST, settings.ingestion_credits_per_call):
        return {"status": "budget_exhausted", "balance_before": balance, "before": before}
    # Include a programme search when affordable and leave about half the credits for evidence checks.
    search_budget = max(0, min(args.max_queries, (budget + 1) // (SEARCH_COST + 1),
                              (budget - settings.ingestion_credits_per_call) // SEARCH_COST))
    products = [entry for entry in plan if entry[1] == "product"]
    programs = [entry for entry in plan if entry[1] == "community"]
    if args.search_only or budget < settings.ingestion_credits_per_call:
        search_budget = min(args.max_queries, budget // SEARCH_COST)
    chosen = products[:search_budget]
    if search_budget >= 2 and programs:
        chosen = chosen[:search_budget - 1] + programs[:1]
    chosen += programs[:max(0, search_budget - len(chosen))]
    result = run_prototype(db, settings, job="discover" if args.search_only else "all", max_queries=max(1, search_budget),
                           max_pages=args.max_pages, max_credits=budget, plan_override=chosen, http=client)
    semantic = None
    if result["status"] in ("complete", "no_work") and not args.search_only:
        ai_settings = settings.model_copy(update={"ai_max_retries": 0})
        try:
            semantic = asyncio.run(process_work(db, ai_settings, "preview", args.ai_calls))
        except SQLAlchemyError:
            db.rollback()
            semantic = {"status": "pending", "reason": "semantic_database_error"}
    return {"status": result["status"], "balance_before": balance, "effective_budget": budget,
            "before": before, "after": preview_counts(db), "collection": result, "semantic": semantic}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-credits", type=int, choices=range(1, 1001), default=30, metavar="1..1000")
    parser.add_argument("--max-queries", type=int, choices=range(1, 21), default=20, metavar="1..20")
    parser.add_argument("--max-pages", type=int, choices=range(1, 31), default=10, metavar="1..30")
    parser.add_argument("--ai-calls", type=int, choices=range(1, 11), default=3, metavar="1..10")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--search-only", action="store_true", help="Stage discovery leads without scraping any page.")
    args = parser.parse_args(argv)
    settings = Settings(dataset_scope="live", ingestion_mode="prototype")
    engine = make_engine(settings.catalogue_import_url("live"))
    try:
        with Session(engine, expire_on_commit=False) as db, httpx.Client(timeout=httpx.Timeout(18, connect=5), trust_env=False) as client:
            report = populate(db, settings, args, client)
    except (SQLAlchemyError, ValueError):
        report = {"status": "blocked", "reason": "Check database connectivity and the Alembic schema."}
    finally:
        engine.dispose()
    print(json.dumps(report, ensure_ascii=True))
    return int(report["status"] not in ("planned", "complete", "no_work"))


if __name__ == "__main__":
    raise SystemExit(main())
