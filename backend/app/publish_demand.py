import argparse

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_engine
from app.models import utcnow
from app.schemas import Period
from app.services.demand import prune, publish


def main():
    parser = argparse.ArgumentParser(description="Publish a closed month of fictional demand aggregates.")
    parser.add_argument("period", nargs="?", help="YYYY-MM in America/Costa_Rica")
    parser.add_argument(
        "--prune", action="store_true", help="Delete individual consented requests older than retention"
    )
    args = parser.parse_args()
    settings = Settings()
    if settings.catalogue_scope != "demo" or not settings.db_url:
        raise SystemExit("Set DATASET_SCOPE=demo and DATABASE_URL before publishing")
    if bool(args.period) == args.prune:
        parser.error("Select one closed period or --prune")
    with Session(make_engine(settings.db_url)) as db:
        if args.prune:
            print(f"Expired individual requests removed: {prune(db, utcnow())}")
            return
        period = TypeAdapter(Period).validate_python(args.period)
        published = publish(db, period, utcnow())
    print("Reporting period published." if published else "Reporting period is already sealed.")


if __name__ == "__main__":
    main()
