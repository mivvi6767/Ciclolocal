"""Operator-only commands for the live catalogue. No public collector endpoint."""

import argparse
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.models import IngestionRun, Source
from app.catalogue.query import ProductQuery, catalogue_listings
from app.config import Settings
from app.database import make_engine
from app.ingestion.collector import run_collection
from app.ingestion.prototype import JOBS, run_prototype
from app.ingestion.registry import (
    COUNTRY_CURRENCIES,
    ReviewedSource,
    register_candidates,
    review_source,
    valid_config,
)
from app.models import utcnow


def args_for(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source")
    parser.add_argument("--job", choices=JOBS)
    parser.add_argument("--country", choices=COUNTRY_CURRENCIES)
    parser.add_argument("--max-queries", type=int, choices=range(1, 21), metavar="1..20")
    parser.add_argument("--max-credits", type=int, choices=range(1, 1001), metavar="1..1000")
    parser.add_argument("--max-pages", type=int, choices=range(1, 101), metavar="1..100")
    parser.add_argument("--refresh-preview-page", help="Recheck prices for one previously collected preview page ID.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--network-dry-run", action="store_true")
    mode.add_argument("--register-candidates", action="store_true")
    mode.add_argument("--review-source", type=Path)
    mode.add_argument("--enable", action="store_true")
    mode.add_argument("--disable", action="store_true")
    mode.add_argument("--revoke", action="store_true")
    mode.add_argument("--sources", action="store_true")
    mode.add_argument("--history", action="store_true")
    mode.add_argument("--stale", action="store_true")
    args = parser.parse_args(argv)
    if args.refresh_preview_page and (args.job != "prices" or not args.country or args.max_pages not in (1, None)):
        parser.error("--refresh-preview-page requires --job prices, --country, and at most one page")
    if (args.enable or args.disable or args.revoke) and not args.source:
        parser.error("Specify --source")
    return args


def operate(db, settings, args):
    now = utcnow()
    if args.register_candidates:
        register_candidates(db)
    elif args.review_source:
        with args.review_source.open("rb") as file:
            payload = file.read(24_001)
        if len(payload) > 24_000:
            raise ValueError("Review file exceeds its size limit")
        review_source(db, ReviewedSource.model_validate_json(payload), now)
    elif args.enable or args.disable or args.revoke:
        scope = "preview" if args.revoke and args.source.startswith("preview-") else "live"
        source = db.get(Source, (scope, args.source), with_for_update=True)
        if not source or (args.enable and not valid_config(source)):
            raise ValueError("Source is missing a reviewed acquisition configuration")
        source.enabled = args.enable
        if args.revoke:
            source.permission_status = "rejected"
            source.allowed_uses = []
        if args.enable:
            if valid_config(source).max_pages > settings.ingestion_max_pages:
                raise ValueError("Source page cap exceeds the scheduled global cap")
            source.next_due_at = now
    elif args.sources:
        rows = db.scalars(select(Source).where(Source.dataset_scope.in_(("live", "preview"))).order_by(Source.id)).all()
        return {
            "status": "ok",
            "sources": [
                {
                    "id": row.id,
                    "country": row.country_code,
                    "scope": row.dataset_scope,
                    "acquisition_method": row.acquisition_method,
                    "collection_status": row.collection_status,
                    "commercial_reuse_status": row.commercial_reuse_status,
                    "permission": row.permission_status,
                    "enabled": row.enabled,
                    "last_success_at": row.last_success_at,
                    "next_due_at": row.next_due_at,
                }
                for row in rows
                if not args.source or row.id == args.source
            ],
        }
    elif args.history:
        rows = db.scalars(select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(20)).all()
        return {
            "status": "ok",
            "runs": [
                {
                    "id": row.id,
                    "status": row.status,
                    "operation": row.operation,
                    "counts": row.counts,
                    "started_at": row.started_at,
                    "finished_at": row.finished_at,
                    "items": row.items,
                    "estimated_credits": row.estimated_credits,
                    "reported_credits": row.reported_credits,
                }
                for row in rows
            ],
        }
    elif args.stale:
        rows = catalogue_listings(db, now, settings.stale_days, ProductQuery(), scope="live")
        return {
            "status": "ok",
            "listings": [
                {"id": row.id, "price_status": row.price_status, "observed_at": row.price_observed_at}
                for row in rows
                if row.price_status != "current" or row.stock_observation_status == "stale"
            ][:100],
        }
    else:
        if settings.ingestion_mode == "prototype":
            if args.network_dry_run or args.source:
                raise ValueError("Use dry-run or a bounded prototype job. Use production mode for reviewed-source commands.")
            return run_prototype(db, settings, job=args.job or "all", country=args.country,
                                 max_queries=args.max_queries, max_pages=args.max_pages,
                                 max_credits=args.max_credits, offline=args.dry_run,
                                 refresh_page=args.refresh_preview_page)
        if args.job or args.country or args.max_queries or args.max_credits:
            raise ValueError("Prototype job controls require prototype mode")
        mode = "offline" if args.dry_run else "network" if args.network_dry_run else "apply"
        return run_collection(db, settings, source_id=args.source, max_pages=args.max_pages, mode=mode)
    db.commit()
    return {"status": "ok"}


def main(argv=None):
    args = args_for(argv)
    engine = None
    try:
        settings = Settings()
        engine = make_engine(settings.catalogue_import_url("live"))
        with Session(engine, expire_on_commit=False) as db:
            result = operate(db, settings, args)
        print(json.dumps(result, ensure_ascii=False, default=str))
        return int(result["status"] not in {"ok", "planned", "complete", "no_eligible_sources", "no_work"})
    except (OSError, ValueError, SQLAlchemyError):
        print(
            json.dumps(
                {
                    "status": "blocked",
                    "reason": "Check live scope, database, migration and reviewed configuration.",
                }
            )
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
