"""Validate and import a reviewed, source-attributed country evidence snapshot."""

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.normalize import key
from app.config import Settings
from app.database import make_engine

from .research import MarketResearch, MarketResearchRecord


def import_snapshot(db: Session, rows: list[MarketResearch], today: date):
    staged = {}
    for row in rows:
        if row.is_sample:
            raise ValueError("Fictional evidence cannot enter the live market research table")
        identity = key("market-research", row.country, row.kind, row.code, row.reference_period, str(row.source_url))
        if identity in staged or row.observed_on > today:
            raise ValueError("Snapshot contains duplicate identities or future observations")
        staged[identity] = row
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(217901010)"))
    previous = {
        item.id: item for item in db.scalars(
            select(MarketResearchRecord).where(MarketResearchRecord.country.in_({row.country for row in rows}))
        )
    }
    counts = Counter(inserted=0, updated=0, unchanged=0, older=0)
    for identity, row in staged.items():
        old = previous.get(identity)
        payload = row.model_dump(mode="json")
        if old is None:
            db.add(MarketResearchRecord(id=identity, country=row.country, kind=row.kind, data=payload))
            counts["inserted"] += 1
        elif row.observed_on < date.fromisoformat(old.data["observed_on"]):
            counts["older"] += 1
        elif old.data == payload:
            counts["unchanged"] += 1
        else:
            old.data = payload
            counts["updated"] += 1
    db.flush()
    return dict(counts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    engine = None
    try:
        if args.snapshot.stat().st_size > 8_000_000:
            raise ValueError("Snapshot exceeds the size limit")
        rows = TypeAdapter(list[MarketResearch]).validate_json(args.snapshot.read_text(encoding="utf-8-sig"))
        if not rows:
            raise ValueError("Snapshot is empty")
        engine = make_engine(Settings(dataset_scope="live").catalogue_import_url("live"))
        with Session(engine) as db:
            counts = import_snapshot(db, rows, date.today())
            db.commit() if args.apply else db.rollback()
        print(json.dumps({"status": "applied" if args.apply else "validated", **counts}))
        return 0
    except (OSError, ValidationError, ValueError, SQLAlchemyError) as exc:
        detail = str(exc) if type(exc) is ValueError else None
        if isinstance(exc, ValidationError):
            detail = exc.errors(include_input=False, include_context=False, include_url=False)[:10]
        print(json.dumps({"status": "rejected", "error": type(exc).__name__, "detail": detail}))
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
