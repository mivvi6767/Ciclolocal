import csv
import io
from hashlib import sha256
from zipfile import ZipFile

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue.import_research import run_import, snapshot
from app.catalogue.models import CommunityProgram, ImportBatch, PriceObservation, Retailer, Source
from app.catalogue.normalize import key
from app.models import utcnow


def test_research_archive_dry_run_and_replay(engine):
    url = "https://publisher.example/catalogue"
    product_url = "https://publisher.example/cup"
    source = "preview-" + key("firecrawl-site", "GT", "publisher.example")[:56]
    retailer = key("preview-retailer", source)
    offer = {
        "import_key": "reviewed", "source_id": "catalogue", "retailer_key": "retailer", "country_code": "GT",
        "currency": "GTQ", "price_kind": "listed", "observation_date": "", "retrieved_on": "2026-11-28",
        "source_url": url, "brand": "Example", "category": "menstrual_cup", "pack_quantity": "",
        "variant_label": "", "price_amount": "100.00",
    }
    reference = {"country_code": "GT", "source_url": url}
    rows = {
        "product_offers": [offer, {**offer, "import_key": "hold", "price_kind": "from"}],
        "retailers": [{**reference, "retailer_key": "retailer"}],
        "sources": [{**reference, "source_id": "catalogue"}],
        "community_resources": [{**reference, "resource_key": "programme", "programme_name": "A programme",
                                 "organization": "Example", "service_area": ""}],
        "additional_source_leads": [reference],
    }
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for file, records in rows.items():
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
            archive.writestr(f"{file}.csv", output.getvalue())
    data = buffer.getvalue()
    review = {"sha256": sha256(data).hexdigest(), "sources": {}, "programmes": {},
              "offers": {"reviewed": {"source": "catalogue", "url": product_url, "name": "Example Cup"}}}

    with Session(engine) as db:
        db.add(Source(dataset_scope="preview", id=source, name="Publisher", country_code="GT", allowed_uses=["preview"],
                      acquisition_method="manual_csv", permission_status="pending", collection_status="permitted"))
        db.flush()
        db.add(Retailer(dataset_scope="preview", id=retailer, source_id=source, display_name="Publisher",
                        channel="online", website="https://publisher.example/"))
        db.commit()

        with pytest.raises(ValueError, match="checksum"):
            run_import(db, data, {**review, "sha256": "wrong"}, utcnow())
        dry_run = run_import(db, data, review, utcnow())
        assert dry_run["after"]["offers"] == 1
        assert dry_run["counts"]["non_exact_price"] == 1
        db.rollback()
        assert snapshot(db)["offers"] == 0
        assert db.get(ImportBatch, ("preview", dry_run["batch_id"])) is None

        first = run_import(db, data, review, utcnow())
        db.commit()
        replay = run_import(db, data, review, utcnow())
        db.commit()
        assert first["counts"]["imported_offer"] == replay["counts"]["already_imported"] == 1
        assert first["after"] == replay["before"] == replay["after"]
        price = db.scalars(select(PriceObservation).where(PriceObservation.dataset_scope == "preview")).one()
        assert price.observed_at is None
        assert price.original_values["external_research"]["import_key"] == "reviewed"
        programme = db.scalars(select(CommunityProgram).where(CommunityProgram.dataset_scope == "preview")).one()
        assert programme.status == "pending" and programme.verified_at is None
        audit = db.get(ImportBatch, ("preview", first["batch_id"]))
        assert len(audit.rejected_rows) == 6
