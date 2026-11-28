import argparse

from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_engine
from app.models import utcnow
from app.schemas import Period
from app.services.demand import publish


def main():
    parser = argparse.ArgumentParser(description="Publish a closed month of fictional demand aggregates.")
    parser.add_argument("period", help="YYYY-MM in America/Costa_Rica")
    args = parser.parse_args()
    settings = Settings()
    if not settings.demo_mode or not settings.db_url:
        raise SystemExit("Set DEMO_MODE=true and DATABASE_URL before publishing")
    period = TypeAdapter(Period).validate_python(args.period)
    with Session(make_engine(settings.db_url)) as db:
        published = publish(db, period, utcnow())
    print("Reporting period published." if published else "Reporting period is already sealed.")


if __name__ == "__main__":
    main()
