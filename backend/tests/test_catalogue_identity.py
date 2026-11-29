import asyncio
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue.grouping import group_listings
from app.catalogue.identity_models import CatalogueAIDecision, ProductMembership, VariantMembership
from app.catalogue.models import PackVariant, Product, PrototypePage, Retailer, RetailListing, Source
from app.ingestion.semantic import process_work
from app.models import utcnow
from app.schemas import Listing


class StructuredProvider:
    def __init__(self, relationship, mode="prompt_json"):
        self.relationship = relationship
        self.mode = mode

    async def complete(self, messages, mode):
        assert mode == self.mode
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
    source_id = "preview-fixture"
    url = "https://publisher.example/kit"
    db.add(Source(dataset_scope="preview", id=source_id, name="Retailer", acquisition_method="manual_csv",
                  country_code="CR", permission_status="pending", collection_status="permitted", allowed_uses=["preview"]))
    db.flush()
    db.add(Retailer(dataset_scope="preview", id="shop", source_id=source_id, display_name="Retailer", channel="online"))
    db.add(PrototypePage(dataset_scope="preview", id="page", source_id=source_id, url=url,
                         kind="product", status="collected", discovered_at=utcnow()))
    db.flush()
    for id_, label, count in (("alpha", "3-pack", 3), ("beta", "3-pack" if quantity == 3 else "5-pack", quantity)):
        names = ("Kit de toallas mixtas lavables", "Reusable mixed cloth pad kit")
        db.add(Product(dataset_scope="preview", id=id_, identity=id_, name_es=names[id_ == "beta"],
                       name_en=names[1], category="menstrual_kit", brand="Fixture Brand", reusable=True))
        db.flush()
        db.add(PackVariant(dataset_scope="preview", id=id_, identity=id_, product_id=id_, label=label,
                           pack_quantity=count, unit_kind="kit"))
        db.flush()
        db.add(RetailListing(dataset_scope="preview", id=id_, source_id=source_id, external_id=id_,
                             retailer_id="shop", variant_id=id_, country_code="CR", source_url=url,
                             availability="unknown", access_type="retail", location={}, publication_status="staged"))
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


def test_semantic_retries_provider_failure_for_new_model_and_skips_held_queue(engine, settings):
    with Session(engine, expire_on_commit=False) as db:
        records(db, 3)
        asyncio.run(process_work(db, settings, "preview", 10))
        match = db.scalar(select(CatalogueAIDecision).where(CatalogueAIDecision.stage == "match"))
        match.status, match.model, match.attempts = "review", "old-model", 3
        match.decision = {"code": "provider_unavailable"}
        source = db.get(Source, ("preview", "preview-fixture"))
        source.collection_status = "restricted"
        db.commit()

        provider = StructuredProvider("same_variant", mode="json_object")
        glm = settings.model_copy(update={"ai_model": "glm", "ai_structured_output": "json_object"})
        held = asyncio.run(process_work(db, glm, "preview", 1, stage="match", provider=provider))
        assert held["processed"] == {}
        assert match.attempts == 3

        source.collection_status = "permitted"
        db.commit()
        processed = asyncio.run(process_work(db, glm, "preview", 1, stage="match", provider=provider))
        assert processed["processed"] == {"linked": 1}
        assert match.model == "glm" and match.attempts == 1
