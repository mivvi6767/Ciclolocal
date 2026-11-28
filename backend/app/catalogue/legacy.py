from datetime import datetime

from sqlalchemy import MetaData, Table, select
from sqlalchemy.orm import Session

from app.catalogue.models import PackVariant, PriceObservation, Product, Retailer, RetailListing, Source
from app.catalogue.normalize import CATEGORY_DETAILS, key, normalized, product_identity, variant_identity
from app.models import CatalogRecord
from app.services.plans import insert_once

SAMPLE_SOURCE = "sample-seed"


def seed_source(db: Session, now: datetime, insert=insert_once) -> None:
    insert(
        db,
        Source,
        {
            "dataset_scope": "demo",
            "id": SAMPLE_SOURCE,
            "name": "CicloLocal",
            "acquisition_method": "fictional",
            "permission_status": "approved",
            "reviewed_at": now,
            "reviewer": "CicloLocal fixture maintainers",
            "allowed_uses": ["demo"],
            "attribution": "CicloLocal",
            "refresh_policy": "Explicit deterministic fictional seed",
            "notes": "Synthetic records authored for the demo.",
        },
        ["dataset_scope", "id"],
    )


def seed_listing(db: Session, row: dict, verified: datetime | None, now: datetime, insert=insert_once) -> None:
    reusable, kind = CATEGORY_DETAILS[row["category"]]
    listing_id = row["id"]
    product_id = product_identity(
        row["name"]["es"],
        None,
        row["category"],
        reusable,
        row["absorbency"],
        row["size"],
    )
    retailer_name = row["location"]["es"].split(" · ")[0]
    retailer_id = key("retailer", SAMPLE_SOURCE, normalized(retailer_name))
    variant_id = variant_identity(product_id, None, row["pack_quantity"], kind, row["size"])
    common = {"dataset_scope": "demo"}
    insert(
        db,
        Product,
        {
            **common,
            "id": product_id,
            "name_es": row["name"]["es"],
            "name_en": row["name"]["en"],
            "identity": product_id,
            "category": row["category"],
            "reusable": reusable,
            "absorbency": row["absorbency"],
            "size": row["size"],
        },
        ["dataset_scope", "id"],
    )
    insert(
        db,
        PackVariant,
        {
            **common,
            "id": variant_id,
            "product_id": product_id,
            "identity": variant_id,
            "unit_kind": kind,
            "pack_quantity": row["pack_quantity"],
            "size": row["size"],
        },
        ["dataset_scope", "id"],
    )
    insert(
        db,
        Retailer,
        {
            **common,
            "id": retailer_id,
            "source_id": SAMPLE_SOURCE,
            "display_name": retailer_name,
            "channel": "retail" if row["access_type"] == "retail" else "ngo",
        },
        ["dataset_scope", "id"],
    )
    stock = row["stock_units"]
    availability = "unknown" if stock is None else "in_stock" if stock else "out_of_stock"
    insert(
        db,
        RetailListing,
        {
            **common,
            "id": listing_id,
            "variant_id": variant_id,
            "legacy_product_id": row["product_id"],
            "retailer_id": retailer_id,
            "source_id": SAMPLE_SOURCE,
            "external_id": listing_id,
            "country_code": "CR",
            "region_id": row["region_id"],
            "location": row["location"],
            "pickup": True,
            "access_type": row["access_type"],
            "delivery": row["delivery"],
            "availability": availability,
            "access_conditions": "Confirma elegibilidad de retiro · Check pickup eligibility"
            if row["price_crc"] == 0
            else None,
            "stock_units": stock,
            "availability_observed_at": verified,
            "publication_status": "published",
        },
        ["dataset_scope", "id"],
    )
    observation_id = key("legacy-price-v1", listing_id)
    insert(
        db,
        PriceObservation,
        {
            **common,
            "id": observation_id,
            "listing_id": listing_id,
            "source_id": SAMPLE_SOURCE,
            "import_key": observation_id,
            "currency": "CRC",
            "price_crc": row["price_crc"],
            "observed_at": verified,
            "ingestion_at": now,
            "price_type": {
                "retail": "regular",
                "subsidized": "subsidized",
                "donated": "donated",
            }[row["access_type"]],
            "tax_included": True if row["price_crc"] is not None else None,
            "mandatory_fee_crc": 0,
            "original_price_text": None if row["price_crc"] is None else str(row["price_crc"]),
            "original_values": {"legacy_source": row["source"]},
        },
        ["dataset_scope", "id"],
    )


def backfill_0002(db: Session, now: datetime) -> None:
    """Translate the v0.2 JSON fixtures without updating the archived rows or plan snapshots."""
    metadata = MetaData()
    connection = db.connection()

    def insert_revision_table(session, model, values, keys):
        # Bind writes to columns present in revision 0002. Runtime ORM defaults
        # can target columns that have yet to be added on a fresh upgrade.
        table = Table(model.__tablename__, metadata, autoload_with=connection)
        insert_once(session, table, values, keys)

    seed_source(db, now, insert_revision_table)
    for row in db.scalars(select(CatalogRecord.data).where(CatalogRecord.kind == "listing")):
        date = datetime.fromisoformat(row["verified_at"]) if row["verified_at"] else None
        seed_listing(db, row, date, now, insert_revision_table)
