import argparse
import json
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import MAX_BYTES
from app.catalogue.ingest import import_bytes
from app.config import Settings
from app.database import make_engine
from app.models import utcnow


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate or import a catalogue CSV")
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--scope", choices=("demo", "research", "live"), required=True)
    parser.add_argument("--price-locale", choices=("es-CR", "en-US"))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        settings = Settings()
        url = settings.catalogue_import_url(args.scope)
        with args.file.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        with Session(make_engine(url)) as db, db.begin():
            report = import_bytes(
                db,
                data,
                args.source,
                args.scope,
                utcnow(),
                apply=args.apply,
                price_locale=args.price_locale,
            )
        print(json.dumps(report, ensure_ascii=False))
        return int(bool(report["errors"]))
    except ValueError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
    except (OSError, SQLAlchemyError):
        print(json.dumps({"error": "Import aborted. Check the file, database connection and migrations."}))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
