"""Import the reviewed external research ZIP into the isolated prototype catalogue."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import MAX_BYTES, MAX_ROWS, REQUIRED, decode_row, verify_url
from app.catalogue.ingest import Batch
from app.catalogue.models import (
    CommunityProgram,
    ImportBatch,
    PackVariant,
    PriceObservation,
    Product,
    PrototypePage,
    Retailer,
    RetailListing,
    Source,
)
from app.catalogue.normalize import CATEGORY_DETAILS, key
from app.catalogue.query import ProductQuery, listing_rows
from app.config import Settings
from app.database import make_engine
from app.ingestion.registry import COUNTRY_CURRENCIES
from app.models import utcnow
from app.services.plans import insert_once

SCOPE = "preview"
AUDIT_SOURCE = "preview-external-research"
FILES = {
    "product_offers": "import_key", "retailers": "retailer_key", "sources": "source_id",
    "community_resources": "resource_key", "additional_source_leads": None,
}


def read_archive(data):
    result = {}
    with ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        for name, identifier in FILES.items():
            paths = [path for path in names if path in (name + ".csv", "research_data/" + name + ".csv")]
            if len(paths) != 1 or archive.getinfo(paths[0]).file_size > MAX_BYTES:
                raise ValueError(f"Missing, duplicated or oversized CSV: {name}")
            reader = csv.DictReader(io.StringIO(archive.read(paths[0]).decode("utf-8-sig"), newline=""), strict=True)
            header = reader.fieldnames or []
            rows = list(reader)
            if (len(header) != len(set(header)) or len(rows) > MAX_ROWS
                or any(None in row or None in row.values() for row in rows)):
                raise ValueError(f"Malformed research CSV: {name}")
            for row in rows:
                if row["country_code"] not in COUNTRY_CURRENCIES:
                    raise ValueError(f"Invalid country in {name}")
                for field in ("source_url", "product_url", "website_url"):
                    verify_url(row.get(field), SCOPE)
                if not row["source_url"]:
                    raise ValueError(f"Missing source URL in {name}")
                if "retrieved_on" in row:
                    date.fromisoformat(row["retrieved_on"])
            result[name] = {row[identifier]: row for row in rows} if identifier else rows
            if len(result[name]) != len(rows) or identifier and "" in result[name]:
                raise ValueError(f"Missing or repeated research identifier: {name}")
    return result


def private_source(db, source_id, name, country=None, origin=None):
    insert_once(db, Source, {
        "dataset_scope": SCOPE, "id": source_id, "name": name, "country_code": country,
        "homepage": origin, "acquisition_method": "manual_csv", "permission_status": "pending",
        "allowed_uses": [], "enabled": False, "collection_status": "held",
    }, ["dataset_scope", "id"])


def permitted_source(db, row, url):
    verify_url(url, SCOPE)
    host = urlsplit(url).hostname
    if host != urlsplit(row["source_url"]).hostname:
        raise ValueError("Reviewed product URL and catalogue must use the same publisher")
    source_id = "preview-" + key("firecrawl-site", row["country_code"], host)[:56]
    source = db.get(Source, (SCOPE, source_id), with_for_update=True)
    if (not source or source.permission_status == "rejected" or source.collection_status != "permitted"
        or SCOPE not in source.allowed_uses or source.country_code != row["country_code"]):
        raise ValueError("An approved prototype source review is required before import")
    return source


def offer_values(source, retailer, row, url, name):
    external_id = (key("source-url", url) if url != row["source_url"] else
                   key("indexed-catalogue-item", url, row["import_key"]))
    category = "pantyliner" if row["category"] == "reusable_pantyliner" else row["category"]
    _, unit = CATEGORY_DETAILS[category]
    values = {
        **dict.fromkeys(REQUIRED, ""), "source_id": source.id, "dataset_scope": SCOPE,
        "country_code": row["country_code"], "currency": row["currency"],
        "access_type": "retail", "coverage_scope": "online", "channel": retailer["channel"],
        "retailer": retailer["display_name"], "retailer_website": retailer["website"] or "",
        "source_url": url, "external_id": external_id, "product_name_es": name,
        "brand": row["brand"], "category": category, "unit_kind": unit,
        "reusable": "true" if row["category"] == "reusable_pantyliner" else "",
        "variant_label": row["variant_label"], "pack_quantity": row["pack_quantity"],
        "price_amount": row["price_amount"], "price_type": "regular", "availability": "unknown",
        "external_observation_id": "external-research:" + row["import_key"],
    }
    return decode_row(values, source.id, SCOPE, None), values


def import_offer(db, source, batch, row, decision, now):
    url = decision["url"]
    retailer = batch.values[Retailer].get(key("preview-retailer", source.id))
    if not retailer:
        raise ValueError("Reviewed source requires its existing retailer")
    matches = [offer for offer in batch.values[RetailListing].values()
               if offer["source_id"] == source.id and offer["source_url"] == url]
    name = decision.get("name")
    if not name:
        if len(matches) != 1:
            raise ValueError(f"Reviewed exact match changed: {row['import_key']}")
        listing = matches[0]
        variant = batch.values[PackVariant][listing["variant_id"]]
        product = batch.values[Product][variant["product_id"]]
        if (product["category"] != decision.get("category", row["category"])
            or (row["pack_quantity"] and int(row["pack_quantity"]) != variant["pack_quantity"])
            or (row["variant_label"] and row["variant_label"] != variant["label"])):
            raise ValueError(f"Reviewed pack or category changed: {row['import_key']}")
        if decision.get("hold"):
            return decision["hold"], listing["id"]
        amount = Decimal(row["price_amount"])
        has_same_price = any(price["listing_id"] == listing["id"] and price["currency"] == row["currency"]
                             and price["price_amount"] == amount and price["price_type"] == "regular"
                             for price in batch.values[PriceObservation].values())
        return ("matched_existing" if has_same_price else "matched_price_needs_review"), listing["id"]
    offer, values = offer_values(source, retailer, row, url, name)
    listing_id = key("listing", source.id, retailer["id"], offer.external_id)
    if any(match["id"] != listing_id for match in matches):
        return "product_page_has_other_offers", None
    record = {"external_research": row, **values}
    created = batch.record(offer, record)
    page_id = key("prototype-page", source.id, url, "product")
    insert_once(db, PrototypePage, {
        "id": page_id, "dataset_scope": SCOPE, "source_id": source.id, "url": url, "kind": "product",
        "status": "collected", "discovered_at": now, "collected_at": now,
        "facts": {"collection_method": "external_research", "collection_evidence_url": row["source_url"],
                  "research_retrieved_on": row["retrieved_on"]},
    }, ["id"])
    return ("imported_offer" if created else "already_imported"), listing_id


def import_programme(db, row, match_url):
    country, url = row["country_code"], row["source_url"]
    if match_url:
        match = db.scalars(select(CommunityProgram).where(
            CommunityProgram.dataset_scope == SCOPE, CommunityProgram.country == country,
            CommunityProgram.source_url == match_url,
        )).one()
        return "matched_programme", match.id
    parts = urlsplit(url)
    source_id = "preview-" + key("external-programme", country, parts.hostname)[:56]
    private_source(db, source_id, parts.hostname, country, f"https://{parts.netloc}/")
    id_ = key("external-research-programme", row["resource_key"])
    if db.get(CommunityProgram, (SCOPE, id_)):
        return "programme_already_imported", id_
    insert_once(db, CommunityProgram, {
        "dataset_scope": SCOPE, "id": id_, "source_id": source_id, "country": country,
        "name": row["programme_name"], "organization": row["organization"], "source_url": url,
        "status": "pending", "access_type": "unknown",
        "details": {"published_locality": row["service_area"] or None, "external_research": row},
    }, ["dataset_scope", "id"])
    return "imported_programme_lead", id_


def snapshot(db):
    rows = db.execute(listing_rows(ProductQuery(), scope=SCOPE)).all()
    counts = defaultdict(lambda: {"offers": 0, "retailers": set()})
    for offer, _, _, retailer, _ in rows:
        counts[offer.country_code]["offers"] += 1
        counts[offer.country_code]["retailers"].add(retailer.display_name)
    return {"products": len({product.id for _, _, product, _, _ in rows}), "offers": len(rows),
            "countries": {country: {"offers": counts[country]["offers"],
                                    "retailers": sorted(counts[country]["retailers"])}
                          for country in sorted(COUNTRY_CURRENCIES)}}


def run_import(db, data, review, now):
    checksum = hashlib.sha256(data).hexdigest()
    if checksum != review["sha256"]:
        raise ValueError("Archive checksum differs from the reviewed research")
    tables = read_archive(data)
    if (set(review["offers"]) - tables["product_offers"].keys()
        or set(review["programmes"]) - tables["community_resources"].keys()):
        raise ValueError("Review references unknown archive rows")
    private_source(db, AUDIT_SOURCE, "External research archive")
    db.get(Source, (SCOPE, AUDIT_SOURCE), with_for_update=True)
    before = snapshot(db)
    counts = Counter()
    audit = []
    batches = {}
    for id_, row in sorted(tables["product_offers"].items(), key=lambda item: (item[1]["source_id"], item[0])):
        source_key, country = row["source_id"], row["country_code"]
        if (country != tables["sources"][source_key]["country_code"]
            or country != tables["retailers"][row["retailer_key"]]["country_code"]
            or row["currency"] not in COUNTRY_CURRENCIES[country]):
            raise ValueError(f"Inconsistent retailer, catalogue country or currency: {id_}")
        decision = review["offers"].get(id_)
        record_id = None
        if decision:
            if (decision["source"] != source_key or source_key in review["sources"]
                or row["price_kind"] != "listed" or row["observation_date"]):
                raise ValueError(f"Invalid approved offer decision: {id_}")
            source = permitted_source(db, row, decision["url"])
            if source.id not in batches:
                batches[source.id] = Batch(db, source.id, SCOPE, now)
            reason, record_id = import_offer(db, source, batches[source.id], row, decision, now)
        else:
            reason = review["sources"].get(source_key) or (
                "undated_promotion" if row["price_kind"] == "sale" else
                "non_exact_price" if row["price_kind"] in ("from", "range") else
                "product_or_variant_requires_review")
        counts[reason] += 1
        audit.append({"type": "offer", "disposition": reason, "record_id": record_id, "record": row})
    for batch in batches.values():
        batch.write(db)
    for id_, row in tables["community_resources"].items():
        reason, record_id = import_programme(db, row, review["programmes"].get(id_))
        counts[reason] += 1
        audit.append({"type": "programme", "disposition": reason, "record_id": record_id, "record": row})
    for name in ("retailers", "sources", "additional_source_leads"):
        rows = tables[name] if name == "additional_source_leads" else tables[name].values()
        audit.extend({"type": name, "disposition": "reference_only", "record": row} for row in rows)
    db.flush()
    batch_id = key("external-research", checksum)
    insert_once(db, ImportBatch, {
        "dataset_scope": SCOPE, "id": batch_id, "source_id": AUDIT_SOURCE, "checksum": checksum,
        "started_at": now, "finished_at": utcnow(), "status": "applied",
        "counts": dict(counts), "rejected_rows": audit,
    }, ["dataset_scope", "id"])
    return {"batch_id": batch_id, "before": before, "after": snapshot(db), "counts": dict(counts),
            "input_rows": {name: len(rows) for name, rows in tables.items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    engine = None
    try:
        if args.archive.stat().st_size > MAX_BYTES:
            raise ValueError("Research archive exceeds the 2 MB limit")
        data = args.archive.read_bytes()
        review = json.loads(args.review.read_text(encoding="utf-8"))
        engine = make_engine(Settings(dataset_scope="live").catalogue_import_url("live"))
        with Session(engine) as db:
            result = run_import(db, data, review, utcnow())
            db.commit() if args.apply else db.rollback()
        print(json.dumps({"status": "applied" if args.apply else "validated", **result}))
        return 0
    except (OSError, KeyError, BadZipFile, ValueError, csv.Error, SQLAlchemyError) as exc:
        detail = (str(exc) if isinstance(exc, (ValueError, KeyError)) else
                  getattr(getattr(getattr(exc, "orig", None), "diag", None), "constraint_name", None))
        print(json.dumps({"status": "rejected", "error": type(exc).__name__, "detail": detail}))
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
