"""Plan or run bounded retailer discovery for a particular area."""

import argparse
import json

from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_engine
from app.ingestion.prototype import run_prototype

COUNTRIES = {
    "BZ": "Belize", "CR": "Costa Rica", "GT": "Guatemala", "HN": "Honduras",
    "NI": "Nicaragua", "PA": "Panama", "SV": "El Salvador",
}


def area_queries(country, area):
    terms = (
        ('"sanitary pads" pharmacy supermarket', '"menstrual cup" retailer', '"period products" shop')
        if country == "BZ" else
        ('"toallas sanitarias" farmacia supermercado', '"copa menstrual" tienda', '"productos menstruales" comprar')
    )
    return [(country, "product", f'{term} "{area}" {COUNTRIES[country]}') for term in terms]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--country", required=True, choices=sorted(COUNTRIES))
    parser.add_argument("--area", required=True)
    parser.add_argument("--job", choices=("discover", "all", "collect", "products"), default="discover")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Show the plan without a network or database call (default)")
    mode.add_argument("--execute", action="store_true", help="Run the prototype job with the configured limits")
    parser.add_argument("--max-queries", type=int, choices=range(1, 4), default=3)
    parser.add_argument("--max-pages", type=int, choices=range(1, 31), default=6)
    parser.add_argument("--max-credits", type=int, choices=range(1, 1001), metavar="1..1000", default=12)
    args = parser.parse_args()
    area = " ".join(args.area.split())
    if not 2 <= len(area) <= 100 or '"' in area:
        parser.error("Provide an area name of 2–100 characters without double quotes")
    plan = area_queries(args.country, area)[:args.max_queries]
    if not args.execute:
        print(json.dumps({"status": "planned", "queries": plan, "remote_requests": 0}, ensure_ascii=True))
        return
    settings = Settings()
    if settings.catalogue_scope != "live" or settings.ingestion_mode != "prototype":
        parser.error("Execution requires live runtime scope with prototype ingestion")
    if not settings.ingestion_enabled or not settings.firecrawl_api_key.get_secret_value().strip():
        parser.error("Execution requires enabled ingestion and configured Firecrawl credentials")
    engine = make_engine(settings.db_url)
    if engine is None:
        parser.error("Execution requires the configured database")
    try:
        with Session(engine, expire_on_commit=False) as db:
            result = run_prototype(db, settings, job=args.job, country=args.country, max_queries=args.max_queries,
                                   max_pages=args.max_pages, max_credits=args.max_credits, plan_override=plan)
        print(json.dumps(result, default=str))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
