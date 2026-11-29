"""Validate and import a reviewed factual manifest into the prototype catalogue."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import REQUIRED, CsvRow, decode_row
from app.catalogue.ingest import Batch
from app.catalogue.models import AvailabilityObservation, CommunityProgram, PrototypePage, Source
from app.catalogue.normalize import as_utc, key
from app.config import Settings
from app.database import make_engine
from app.geography import BranchEvidence
from app.ingestion.registry import COUNTRY_CURRENCIES
from app.models import utcnow
from app.schemas import Category, CentralCountry
from app.services.plans import insert_once


class ManifestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Offer(ManifestModel):
    values: CsvRow
    published_orderable: bool | None = None


class Programme(ManifestModel):
    name: str = Field(min_length=1, max_length=200)
    organization: str = Field(min_length=1, max_length=200)
    published_locality: str | None = Field(default=None, max_length=200)
    activity_date: AwareDatetime | None = None
    historical: bool = False
    products: list[Category] = Field(default_factory=list)


class Page(ManifestModel):
    country: CentralCountry
    url: str = Field(max_length=1000)
    evidence_url: str = Field(max_length=1000)
    origin: str = Field(max_length=1000)
    attribution: str = Field(min_length=1, max_length=200)
    observed_at: AwareDatetime
    robots_url: str = Field(max_length=1000)
    terms_urls: list[str] = Field(default_factory=list, max_length=3)
    offers: list[Offer] = Field(default_factory=list, max_length=100)
    locations: list[BranchEvidence] = Field(default_factory=list, max_length=20)
    programme: Programme | None = None


class Manifest(ManifestModel):
    pages: list[Page] = Field(min_length=1, max_length=600)


def checked_origin(page):
    urls = [page.origin, page.url, page.evidence_url, page.robots_url, *page.terms_urls,
            *(location.location_source_url for location in page.locations)]
    parts = [urlsplit(url) for url in urls]
    host = parts[0].hostname
    if (not host or any(part.scheme != "https" or part.netloc != host or part.fragment for part in parts)
        or parts[0].path != "/" or parts[0].query or parts[3].path != "/robots.txt"):
        raise ValueError("Manifest URLs require a common public HTTPS publisher")
    return host


def csv_value(value):
    if value is None:
        return ""
    if isinstance(value, (dict, bool, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def validated_offer(offer, page, source_id):
    values = offer.values
    if (values.dataset_scope != "preview" or values.country_code != page.country or values.source_url != page.url
        or values.currency not in COUNTRY_CURRENCIES[page.country] or values.observed_at != page.observed_at
        or not values.price_amount or values.price_amount <= 0 or values.retailer_website != page.origin):
        raise ValueError("Offer evidence disagrees with its reviewed page")
    values = values.model_copy(update={"source_id": source_id})
    raw = {**dict.fromkeys(REQUIRED, ""), **{k: csv_value(v) for k, v in values.model_dump(mode="json").items()}}
    return decode_row(raw, source_id, "preview", None), raw


def reviewed_source(db, page, host, now):
    source_id = "preview-" + key("firecrawl-site", page.country, host)[:56]
    source = db.get(Source, ("preview", source_id), with_for_update=True)
    if not source:
        source = Source(dataset_scope="preview", id=source_id, name=page.attribution, homepage=page.origin,
                        acquisition_method="manual_csv", permission_status="pending", allowed_uses=["preview"],
                        country_code=page.country, attribution=page.attribution, enabled=False,
                        commercial_reuse_status="unreviewed")
        db.add(source)
        db.flush()
    if source.permission_status == "rejected" or source.collection_status == "restricted" or "preview" not in source.allowed_uses:
        raise ValueError("Source is held by a prior restriction")
    source.collection_status = "permitted"
    source.collection_checked_at = now
    source.collection_evidence = {"basis": "reviewed_public_catalogue", "robots_url": page.robots_url,
                                  "terms_urls": page.terms_urls}
    source.terms_url = next(iter(page.terms_urls), None)
    source.last_success_at = max(page.observed_at, as_utc(source.last_success_at) or page.observed_at)
    return source_id


def import_manifest(db, manifest, now):
    counts = {"offer_rows": 0, "new_price_observations": 0, "programmes": 0, "new_locations": 0}
    batch = None
    current_source = None
    sources = set()
    for page in sorted(manifest.pages, key=lambda item: (item.country, item.origin, item.url)):
        if (page.observed_at > now or bool(page.offers) == bool(page.programme)
            or (page.locations and not page.offers)):
            raise ValueError("A dated reviewed page must contain offers or one programme")
        host = checked_origin(page)
        source_key = (page.country, host)
        if current_source != source_key:
            if batch is not None:
                batch.write(db)
            batch = None
            current_source = source_key
            source_id = reviewed_source(db, page, host, now)
            sources.add(source_id)
            evidence_pages = {record.id: record for record in db.scalars(select(PrototypePage).where(
                PrototypePage.dataset_scope == "preview", PrototypePage.source_id == source_id
            ))}
        kind = "product" if page.offers else "community"
        id_ = key("prototype-page", source_id, page.url, kind)
        existing = evidence_pages.get(id_)
        if existing and existing.collected_at and as_utc(existing.collected_at) > page.observed_at:
            raise ValueError("Manifest observation predates existing page evidence")
        facts = {**((existing.facts or {}) if existing else {}), "collection_evidence_url": page.evidence_url,
                 "collection_method": "reviewed_public_catalogue"}
        if page.offers:
            if batch is None:
                batch = Batch(db, source_id, "preview", now)
            for location in page.locations:
                if location.country_code != page.country or location.location_verified_at > now:
                    raise ValueError("Retailer location evidence disagrees with its reviewed page")
                source = db.get(Source, ("preview", source_id))
                counts["new_locations"] += batch.record_branch(source, location)
            variants = dict(facts.get("variants", {}))
            for offer in page.offers:
                row, raw = validated_offer(offer, page, source_id)
                counts["new_price_observations"] += batch.record(row, raw)
                counts["offer_rows"] += 1
                variants[row.external_id] = {"published_orderable": offer.published_orderable}
                if offer.published_orderable is not None and not row.availability_observed_at:
                    listing_id = key("listing", source_id, key("preview-retailer", source_id), row.external_id)
                    batch.add(AvailabilityObservation, {
                        "id": key("orderability", listing_id, page.observed_at), "listing_id": listing_id,
                        "source_id": source_id, "observed_at": page.observed_at, "ingestion_at": now,
                        "stock_units": None, "availability": "orderable" if offer.published_orderable else "not_orderable",
                    })
            facts["variants"] = variants
        else:
            programme = page.programme
            insert_once(db, CommunityProgram, {
                "dataset_scope": "preview", "id": key("preview-community", id_), "source_id": source_id,
                "name": programme.name, "organization": programme.organization, "country": page.country,
                "source_url": page.url, "access_type": "unknown", "status": "pending",
                "details": {"products": programme.products, "published_locality": programme.published_locality,
                            "historical": programme.historical, "activity_date": programme.activity_date.isoformat()
                            if programme.activity_date else None},
            }, ["dataset_scope", "id"])
            counts["programmes"] += 1
        if existing is None:
            existing = PrototypePage(id=id_, dataset_scope="preview", source_id=source_id, url=page.url,
                                     kind=kind, discovered_at=page.observed_at)
            db.add(existing)
            evidence_pages[id_] = existing
        existing.status, existing.checked_at, existing.facts = "collected", now, facts
        existing.collected_at = existing.collected_at or page.observed_at
        if page.offers:
            existing.price_checked_at = page.observed_at
            if any(offer.published_orderable is not None or offer.values.availability_observed_at for offer in page.offers):
                existing.stock_checked_at = page.observed_at
    if batch is not None:
        batch.write(db)
    db.flush()
    return {**counts, "sources": len(sources)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    engine = None
    try:
        manifest = Manifest.model_validate_json(args.manifest.read_text(encoding="utf-8-sig"))
        engine = make_engine(Settings(dataset_scope="live").catalogue_import_url("live"))
        with Session(engine) as db:
            result = import_manifest(db, manifest, utcnow())
            db.commit() if args.apply else db.rollback()
        print(json.dumps({"status": "applied" if args.apply else "validated", **result}))
        return 0
    except (OSError, ValidationError, ValueError, SQLAlchemyError) as exc:
        detail = (str(exc) if type(exc) is ValueError else getattr(getattr(getattr(exc, "orig", None), "diag", None),
                                                                 "constraint_name", None))
        print(json.dumps({"status": "rejected", "error": type(exc).__name__, "detail": detail}))
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
