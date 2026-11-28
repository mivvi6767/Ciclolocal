"""Review community records or read private inquiries using authorized PostgreSQL access."""

import argparse
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.models import CommunityProgram, PartnershipInquiry, Source
from app.config import Settings
from app.database import make_engine
from app.routers.community import Resource


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--review-program", type=Path)
    action.add_argument("--withdraw-program")
    action.add_argument("--inquiries", action="store_true")
    parser.add_argument("--source")
    args = parser.parse_args()
    if args.review_program and not args.source:
        parser.error("Specify the approved --source for the program")
    engine = None
    try:
        engine = make_engine(Settings().catalogue_import_url("live"))
        with Session(engine) as db, db.begin():
            if args.inquiries:
                query = select(PartnershipInquiry).order_by(PartnershipInquiry.created_at.desc()).limit(50)
                for row in db.scalars(query):
                    print(
                        json.dumps(
                            {column.key: getattr(row, column.key) for column in row.__table__.columns},
                            ensure_ascii=False,
                            default=str,
                        )
                    )
            elif args.withdraw_program:
                row = db.get(CommunityProgram, ("live", args.withdraw_program), with_for_update=True)
                if row is None:
                    raise ValueError("Unknown program")
                row.status = "withdrawn"
            else:
                with args.review_program.open("rb") as file:
                    data = file.read(16_001)
                if len(data) > 16_000:
                    raise ValueError("Review file exceeds its size limit")
                reviewed = Resource.model_validate_json(data)
                source = db.get(Source, ("live", args.source), with_for_update=True)
                if (
                    not source
                    or source.permission_status != "approved"
                    or "live" not in source.allowed_uses
                    or source.country_code != reviewed.country
                    or not source.reviewed_at
                    or source.acquisition_method not in ("manual_csv", "licensed_file", "authorized_api")
                ):
                    raise ValueError("Program requires a manually reviewed source")
                row = db.get(CommunityProgram, ("live", reviewed.id), with_for_update=True)
                values = reviewed.model_dump(exclude={"id"})
                if row is None:
                    db.add(
                        CommunityProgram(
                            dataset_scope="live",
                            id=reviewed.id,
                            source_id=source.id,
                            status="published",
                            **values,
                        )
                    )
                elif row.source_id != source.id or row.country != reviewed.country:
                    raise ValueError("A program cannot change its source or country")
                else:
                    for name, value in values.items():
                        setattr(row, name, value)
                    row.status = "published"
        return 0
    except (ValueError, OSError, SQLAlchemyError):
        print("Community operation blocked. Check authorized database access and reviewed input.")
        return 1
    finally:
        if engine:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
