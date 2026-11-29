import asyncio
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue.grouping import group_listings
from app.catalogue.identity_models import CatalogueAIDecision, ProductMembership, VariantMembership
from app.catalogue.models import PackVariant, Product
from app.ingestion.semantic import process_work
from app.schemas import Listing


class StructuredProvider:
    def __init__(self, relationship):
        self.relationship = relationship

    async def complete(self, messages, mode):
        assert mode == "prompt_json"
        assert "untrusted" in messages[0]["content"]
        evidence = json.loads(messages[1]["content"])["evidence"]
        if "left" not in evidence:
            return json.dumps({"confidence": 1, "reason": "Category in evidence", "evidence_fields": ["record.category"],
                               "relevant": True, "category": evidence["record"]["category"], "attributes": {},
                               "inconsistencies": [], "name_es": None, "name_en": None})
        return json.dumps({"relationship": self.relationship, "confidence": 0.99, "reason": "Published variant evidence",
                           "evidence_fields": [side + "." + field for side in ("left", "right") for field in
                                               ("brand", "category", "label", "pack_quantity", "unit_kind")]})


def records(db, quantity):
    for id_, label, count in (("alpha", "3-pack", 3), ("beta", "3-pack" if quantity == 3 else "5-pack", quantity)):
        names = ("Kit de toallas mixtas lavables", "Reusable mixed cloth pad kit")
        db.add(Product(dataset_scope="preview", id=id_, identity=id_, name_es=names[id_ == "beta"],
                       name_en=names[1], category="menstrual_kit", brand="Fixture Brand", reusable=True))
        db.flush()
        db.add(PackVariant(dataset_scope="preview", id=id_, identity=id_, product_id=id_, label=label,
                           pack_quantity=count, unit_kind="kit"))
    db.commit()


def test_semantic_preview_and_transactional_memberships_retain_original_records(engine, settings):
    with Session(engine, expire_on_commit=False) as db:
        records(db, 3)
        provider = StructuredProvider("same_variant")
        unavailable = asyncio.run(process_work(db, settings, "preview", 10))
        assert unavailable["status"] == "pending_provider"
        dry = asyncio.run(process_work(db, settings, "preview", 10, provider=provider, dry_run=True))
        assert next(row for row in dry["proposals"] if row["stage"] == "match")["status"] == "link_variant"
        assert db.get(ProductMembership, ("preview", "beta")) is None
        applied = asyncio.run(process_work(db, settings, "preview", 10, provider=provider))
        assert applied["processed"] == {"assessed": 2, "linked": 1}
        assert db.get(ProductMembership, ("preview", "beta")).canonical_id == "alpha"
        assert db.get(VariantMembership, ("preview", "beta")).canonical_id == "alpha"
        assert db.get(Product, ("preview", "beta")) and db.get(PackVariant, ("preview", "beta"))
        assert asyncio.run(process_work(db, settings, "preview", 10, provider=provider))["processed"] == {}


def test_guard_rejects_pack_conflict_and_keeps_distinct_variants(engine, settings):
    with Session(engine, expire_on_commit=False) as db:
        records(db, 5)
        incorrect = StructuredProvider("same_variant")
        dry = asyncio.run(process_work(db, settings, "preview", 10, provider=incorrect, dry_run=True))
        assert any(row["status"] == "conflict" for row in dry["proposals"])
        correct = StructuredProvider("different_variant")
        applied = asyncio.run(process_work(db, settings, "preview", 10, provider=correct))
        assert applied["processed"]["linked"] == 1
        assert db.get(ProductMembership, ("preview", "beta")).canonical_id == "alpha"
        assert db.get(VariantMembership, ("preview", "beta")) is None
        decision = db.scalar(select(CatalogueAIDecision).where(CatalogueAIDecision.stage == "match"))
        assert decision.decision["relationship"] == "different_variant"


def test_grouped_product_keeps_variants_and_multiple_retailers(api):
    payload = api.get("/api/v1/products").json()
    offer = Listing.model_validate(payload["listings"][0])
    original = offer.model_copy(update={"canonical_variant_id": "original", "variant_id": "original"})
    another_store = original.model_copy(update={"id": "store-b", "retailer_name": "Another retailer"})
    large_pack = original.model_copy(update={"id": "offer-c", "variant_id": "large", "canonical_variant_id": "large"})
    group = group_listings([original, another_store, large_pack])
    assert len(group) == 1
    assert [len(variant.offers) for variant in group[0].variants] == [2, 1]
