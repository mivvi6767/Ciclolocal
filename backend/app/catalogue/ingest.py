import hashlib
from collections import defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from types import SimpleNamespace

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.catalogue.csv_rows import CsvRow, Scope, decode_row, read_rows
from app.catalogue.models import (
    AvailabilityObservation,
    DuplicateCandidate,
    ImportBatch,
    PackVariant,
    PriceObservation,
    Product,
    Retailer,
    RetailerLocation,
    RetailListing,
    Source,
)
from app.catalogue.normalize import as_utc, key, normalized, product_identity, variant_identity
from app.geography import BranchEvidence, same_location
from app.models import utcnow
from app.services.plans import insert_once

MODELS = (Product, PackVariant, Retailer, RetailerLocation, RetailListing, PriceObservation, AvailabilityObservation, DuplicateCandidate)
PRICE_FIELDS = (
    "currency",
    "price_crc",
    "price_type",
    "observed_at",
    "promotion_expires_at",
    "conditions",
    "tax_included",
    "shipping_included",
    "mandatory_fee_crc",
    "delivery_fee_crc",
    "supersedes_id",
    "price_amount",
    "mandatory_fee_amount",
    "delivery_fee_amount",
)
STOCK_FIELDS = ("stock_units", "availability", "availability_observed_at")


def columns(row, fields):
    return {name: getattr(row, name) for name in fields}


def stored(db, model, scope):
    return {
        item.id: columns(item, model.__table__.columns.keys())
        for item in db.scalars(select(model).where(model.dataset_scope == scope))
    }


class Batch:
    def __init__(self, db: Session, source: str, scope: Scope, now: datetime):
        self.scope = scope
        self.source = source
        self.now = now
        self.values = {model: stored(db, model, scope) for model in MODELS}
        self.pending = defaultdict(dict)
        self.patches = defaultdict(dict)
        self.products = {row["identity"]: row for row in self.values[Product].values()}
        self.variants = {row["identity"]: row for row in self.values[PackVariant].values()}
        self.gtins = {row["gtin"]: row for row in self.values[PackVariant].values() if row["gtin"]}
        self.external = {
            (row["source_id"], row["retailer_id"], row["external_id"]): row
            for row in self.values[RetailListing].values()
        }
        self.corrections = {
            row["supersedes_id"]: row["id"]
            for row in self.values[PriceObservation].values()
            if row["supersedes_id"]
        }
        self.undated = {
            (
                record["listing_id"],
                original.get("row_identity", "").strip() or original["external_id"].strip(),
            ): record["id"]
            for record in self.values[PriceObservation].values()
            if record["observed_at"] is None
            and not record["external_observation_id"]
            and "external_id" in (original := record["original_values"])
        }

    def add(self, model, record):
        id_ = record["id"]
        if id_ not in self.values[model]:
            record["dataset_scope"] = self.scope
            self.pending[model][id_] = self.values[model][id_] = record

    def change(self, model, record, patch):
        id_ = record["id"]
        record.update(patch)
        if id_ not in self.pending[model]:
            self.patches[model].setdefault(id_, {}).update(patch)

    def locate(self, retailer_id, country, external_id, evidence=None):
        branches = self.values[RetailerLocation].values()
        existing = next((branch for branch in branches if branch["retailer_id"] == retailer_id
                        and branch["external_location_id"] == external_id), None)
        if evidence and evidence.google_place_id:
            conflict = any(branch["retailer_id"] == retailer_id
                           and branch["google_place_id"] == evidence.google_place_id
                           and branch is not existing for branch in branches)
            if conflict:
                raise ValueError("A branch already uses this verified place identifier")
        if existing:
            if existing["country_code"] != country or (
                evidence and not same_location(SimpleNamespace(**existing), evidence)
            ):
                raise ValueError("Conflicting branch evidence requires review")
            return existing
        if evidence is None:
            raise ValueError("Unknown independently verified branch")
        return {**evidence.model_dump(), "id": key("retailer-location", retailer_id, external_id),
                "retailer_id": retailer_id, "created_at": self.now, "updated_at": self.now}

    def save_branch(self, branch, evidence):
        self.add(RetailerLocation, branch)
        verified = as_utc(branch["location_verified_at"])
        if not evidence or (verified and verified >= evidence.location_verified_at):
            return
        patch = {name: value for name, value in evidence.model_dump().items()
                 if value is not None and branch.get(name) is None}
        if branch["latitude"] is None or evidence.latitude is not None:
            patch.update(location_verified_at=evidence.location_verified_at,
                         location_source_url=evidence.location_source_url)
        if patch:
            patch["updated_at"] = self.now
            self.change(RetailerLocation, branch, patch)

    def record_branch(self, source, evidence: BranchEvidence) -> bool:
        retailer_id = key("preview-retailer", self.source) if self.scope == "preview" else key("retailer", self.source, normalized(source.name))
        retailer = self.values[Retailer].get(retailer_id) or {
            "id": retailer_id, "source_id": self.source, "display_name": source.name,
            "website": source.homepage, "channel": "online",
        }
        branch = self.locate(retailer_id, evidence.country_code, evidence.external_location_id, evidence)
        fresh = branch["id"] not in self.values[RetailerLocation]
        self.add(Retailer, retailer)
        self.save_branch(branch, evidence)
        return fresh

    def record(self, row: CsvRow, raw: dict) -> bool:
        product_key = product_identity(
            row.product_name_es,
            row.brand,
            row.category,
            row.reusable,
            row.absorbency,
            row.size,
            row.wings,
        )
        product = self.products.get(product_key) or {
            **columns(
                row,
                (
                    "category",
                    "brand",
                    "manufacturer",
                    "reusable",
                    "absorbency",
                    "wings",
                    "size",
                    "description_ref",
                ),
            ),
            "id": product_key,
            "identity": product_key,
            "name_es": row.product_name_es,
            "name_en": row.product_name_en,
        }
        variant_key = variant_identity(
            product["id"], row.variant_label, row.pack_quantity, row.unit_kind, row.size
        )
        barcode_pack = self.gtins.get(row.gtin) if row.gtin else None
        if barcode_pack and barcode_pack["identity"] != variant_key:
            raise ValueError("GTIN identifies a different product or pack and requires review")
        variant = (
            barcode_pack
            or self.variants.get(variant_key)
            or {
                **columns(row, ("pack_quantity", "unit_kind", "gtin", "size")),
                "id": variant_key,
                "identity": variant_key,
                "product_id": product["id"],
                "label": row.variant_label,
            }
        )
        if row.gtin and variant["gtin"] not in (None, row.gtin):
            raise ValueError("Pack has a different registered GTIN and requires review")

        channel = row.channel or ("retail" if row.access_type == "retail" else "ngo")
        retailer_id = key("preview-retailer", self.source) if self.scope == "preview" else key("retailer", self.source, normalized(row.retailer))
        retailer = self.values[Retailer].get(retailer_id) or {
            "id": retailer_id,
            "source_id": self.source,
            "display_name": row.retailer,
            "website": row.retailer_website,
            "channel": channel,
        }
        if retailer["channel"] != channel:
            raise ValueError("Retailer channel differs from the registered retailer")

        branch = self.locate(retailer_id, row.country_code, row.branch_external_id, row.branch_location) \
            if row.branch_external_id else None
        if branch and row.locality_id and branch["locality_id"] not in (None, row.locality_id):
            raise ValueError("The listing locality disagrees with the documented branch")
        external = (self.source, retailer_id, row.external_id)
        listing = self.external.get(external) or {
            **columns(
                row,
                (
                    "region_id",
                    "locality_id",
                    "coverage_scope",
                    "access_type",
                    "store_reference",
                    "source_url",
                    "pickup_notes",
                    "access_conditions",
                    "delivery",
                    *STOCK_FIELDS,
                ),
            ),
            "id": key("listing", *external),
            "variant_id": variant["id"],
            "source_id": self.source,
            "retailer_id": retailer_id,
            "retailer_location_id": branch["id"] if branch else None,
            "external_id": row.external_id,
            "country_code": row.country_code,
            "location": {
                "es": row.store_reference or row.retailer,
                "en": row.store_reference or row.retailer,
            },
            "pickup": row.pickup if row.pickup is not None else (False if channel == "online" else None),
            "publication_status": "published" if self.scope == "demo" or (
                self.scope == "live" and row.access_type == "retail"
            ) else "staged",
        }
        if branch and listing["retailer_location_id"] not in (None, branch["id"]):
            old_branch = self.values[RetailerLocation].get(listing["retailer_location_id"])
            if not old_branch or old_branch["external_location_id"] is not None or not (
                row.branch_location and same_location(SimpleNamespace(**old_branch), row.branch_location)
                and normalized(old_branch["branch_name"]) == normalized(row.branch_location.branch_name or row.store_reference)
            ):
                raise ValueError("An existing offer identifies a different branch")
        if listing["variant_id"] != variant["id"] or any(
            listing[field] != getattr(row, field)
            for field in ("region_id", "access_type", "store_reference", "locality_id", "coverage_scope", "country_code")
        ):
            raise ValueError(
                "External listing ID already refers to a different pack, location or access channel"
            )

        price = columns(row, PRICE_FIELDS if self.scope in ("live", "preview") else PRICE_FIELDS[:-3])
        identity = row.external_observation_id or key(
            "dated-content", price, row.row_identity if not row.observed_at else None
        )
        observation_id = key("observation", *external, identity)
        undated_key = None
        if row.observed_at is None and not row.external_observation_id:
            undated_key = (listing["id"], row.row_identity or row.external_id)
            observation_id = self.undated.get(undated_key, observation_id)
        previous = self.values[PriceObservation].get(observation_id)
        if previous and any(
            (as_utc(previous[field]) if isinstance(previous[field], datetime) else previous[field]) != value
            for field, value in price.items()
        ):
            raise ValueError("Observation ID already exists with different contents. Use a correction")
        if row.supersedes_id:
            original = self.values[PriceObservation].get(row.supersedes_id)
            if (
                not original
                or original["listing_id"] != listing["id"]
                or original["source_id"] != self.source
            ):
                raise ValueError("Correction must reference an observation from the same listing and source")
            if self.corrections.get(row.supersedes_id) not in (None, observation_id):
                raise ValueError("Observation already has a correction")
            if original["observed_at"] and (
                row.observed_at is None or as_utc(original["observed_at"]) > row.observed_at
            ):
                raise ValueError("Correction observation date must be at least as recent as the original")

        stock_date = as_utc(listing["availability_observed_at"])
        new_stock_date = row.availability_observed_at
        if (
            new_stock_date
            and new_stock_date == stock_date
            and any(listing[field] != getattr(row, field) for field in ("stock_units", "availability"))
        ):
            raise ValueError("Conflicting stock values share the same observation date")

        if any(date and date > self.now for date in (row.observed_at, new_stock_date)):
            raise ValueError("Observation dates cannot be in the future")
        history = None
        if self.scope in ("live", "preview") and new_stock_date:
            id_ = key("availability", listing["id"], new_stock_date)
            availability = {"availability": row.availability, "stock_units": row.stock_units}
            stored_availability = self.values[AvailabilityObservation].get(id_)
            if stored_availability and any(stored_availability[name] != value for name, value in availability.items()):
                raise ValueError("Conflicting historical availability at the same observation date")
            history = {"id": id_, "listing_id": listing["id"], "source_id": self.source,
                       "observed_at": new_stock_date, "ingestion_at": self.now, **availability}
        self.add(Product, product)
        self.products[product_key] = product
        self.add(PackVariant, variant)
        self.variants[variant_key] = variant
        if row.gtin:
            self.gtins[row.gtin] = variant
            if not variant["gtin"]:
                self.change(PackVariant, variant, {"gtin": row.gtin})
        self.add(Retailer, retailer)
        if branch:
            self.save_branch(branch, row.branch_location)
        self.add(RetailListing, listing)
        self.external[external] = listing
        if history:
            self.add(AvailabilityObservation, history)

        patch = {
            field: getattr(row, field)
            for field in ("source_url", "pickup_notes", "access_conditions", "pickup", "delivery")
            if getattr(row, field) is not None and listing[field] is None
        }
        if branch and listing["retailer_location_id"] != branch["id"]:
            patch["retailer_location_id"] = branch["id"]
        if new_stock_date and (stock_date is None or new_stock_date > stock_date) and (
            self.scope not in ("live", "preview") or row.availability != "unknown"
        ):
            patch.update(columns(row, STOCK_FIELDS))
        if patch:
            self.change(RetailListing, listing, patch)
        self.review_similar(product)
        if previous:
            return False
        self.add(
            PriceObservation,
            {
                **price,
                "id": observation_id,
                "listing_id": listing["id"],
                "source_id": self.source,
                "import_key": observation_id,
                "external_observation_id": row.external_observation_id,
                "original_price_text": raw.get("price_amount") or raw.get("price_crc") or None,
                "original_values": raw,
                "ingestion_at": self.now,
            },
        )
        if row.supersedes_id:
            self.corrections[row.supersedes_id] = observation_id
        if undated_key:
            self.undated[undated_key] = observation_id
        return True

    def review_similar(self, product):
        brand = normalized(product["brand"])
        if not brand or product["id"] not in self.pending[Product]:
            return
        for other in self.products.values():
            if (
                other["id"] == product["id"]
                or other["category"] != product["category"]
                or normalized(other["brand"]) != brand
            ):
                continue
            a, b = normalized(product["name_es"]), normalized(other["name_es"])
            if a == b or SequenceMatcher(None, a, b).ratio() < 0.85:
                continue
            ids = sorted((product["id"], other["id"]))
            self.add(
                DuplicateCandidate,
                {
                    "id": key("review", *ids),
                    "product_id": ids[0],
                    "candidate_id": ids[1],
                    "reason": "Similar name within an exact brand and category",
                    "status": "pending",
                },
            )

    def write(self, db):
        for model in MODELS:
            groups = defaultdict(list)
            for record in self.pending[model].values():
                groups[tuple(sorted(record))].append(record)
            for records in groups.values():
                for start in range(0, len(records), 100):
                    insert_once(db, model, records[start:start + 100], ["dataset_scope", "id"])
            for id_, patch in self.patches[model].items():
                db.execute(
                    update(model).where(model.dataset_scope == self.scope, model.id == id_).values(**patch)
                )


def import_bytes(
    db: Session,
    data: bytes,
    source: str,
    scope: Scope,
    now: datetime,
    *,
    apply: bool = False,
    price_locale: str | None = None,
) -> dict:
    checksum = hashlib.sha256(data).hexdigest()
    id_ = key("batch", source, scope, checksum, price_locale)
    counts = {"accepted": 0, "rejected": 0, "duplicates": 0}
    report = {"id": id_, "checksum": checksum, "counts": counts, "errors": [], "applied": False}
    statement = select(Source).where(Source.dataset_scope == scope, Source.id == source)
    operator_source = db.scalar(statement.with_for_update() if apply else statement)
    if (
        not operator_source
        or operator_source.permission_status != "approved"
        or scope not in operator_source.allowed_uses
        or (operator_source.acquisition_method == "fictional") != (scope == "demo")
    ):
        raise ValueError("Source is not approved for the requested import scope")

    batch = Batch(db, source, scope, now)
    for index, raw in read_rows(data):
        try:
            if None in raw or any(v is None for v in raw.values()):
                raise ValueError("CSV column count differs from the header")
            row = decode_row(raw, source, scope, price_locale)
            if scope == "live" and (
                operator_source.acquisition_method not in ("manual_csv", "licensed_file", "authorized_api")
                or operator_source.country_code != row.country_code
                or not operator_source.reviewed_at
                or not operator_source.attribution
            ):
                raise ValueError("Live CSV requires reviewed file/API permission for the source country")
            if batch.record(row, raw):
                counts["accepted"] += 1
            else:
                counts["duplicates"] += 1
        except ValueError as exc:
            counts["rejected"] += 1
            report["errors"].append({"row": index, "error": str(exc)})
    if apply and not counts["rejected"] and counts["accepted"] + counts["duplicates"] > 0:
        batch.write(db)
        insert_once(
            db,
            ImportBatch,
            {
                "dataset_scope": scope,
                "id": id_,
                "source_id": source,
                "checksum": checksum,
                "started_at": now,
                "finished_at": utcnow(),
                "status": "applied",
                "counts": counts,
                "rejected_rows": [],
            },
            ["dataset_scope", "id"],
        )
        report["applied"] = True
    return report
