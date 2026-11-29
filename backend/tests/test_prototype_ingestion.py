import json
from datetime import timedelta
from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalogue.identity_models import CatalogueAIDecision
from app.catalogue.models import (
    AvailabilityObservation,
    CommunityProgram,
    PriceObservation,
    PrototypePage,
    RetailListing,
    Source,
)
from app.ingestion.firecrawl import FetchError, ScrapedPage
from app.ingestion.populate import regional_plan
from app.ingestion.prototype import candidate_url, record_discovery, run_prototype
from app.ingestion.prototype_access import eligible_page, inspect_site
from app.ingestion.prototype_facts import extract_products
from app.main import create_app
from app.models import utcnow

PRODUCT = "https://retailer.com.bz/products/sanitary-pads"
COMMUNITY = "https://community.org.bz/services/menstrual-products"


def product_html(price="12.50", stock="InStock"):
    return f"""<script type="application/ld+json">{{
      "@type": "Product", "name": "Sanitary Pads 10 units", "brand": {{"name": "Fixture Brand"}},
      "sku": "fixture-123", "offers": {{"@type": "Offer", "price": "{price}", "priceCurrency": "BZD",
      "availability": "https://schema.org/{stock}", "seller": {{"@type": "Store", "name": "Fixture Store",
      "address": {{"@type": "PostalAddress", "streetAddress": "Fixture Road", "addressLocality": "Belize City", "addressCountry": "BZ"}}
      }}}}}}</script>"""


def community_html():
    return """<script type="application/ld+json">{
      "@type": "Event", "name": "Menstrual products support event", "startDate": "2026-08-01", "endDate": "2026-08-02",
      "organizer": {"@type": "NGO", "name": "Fixture Organization"}, "location": {"@type": "Place",
      "address": {"@type": "PostalAddress", "addressLocality": "Belize City", "addressCountry": "BZ"}}
      }</script>"""


def mock_read(_client, url, **_kwargs):
    if url.endswith("/robots.txt"):
        return 200, "User-agent: *\nDisallow: /private*\n"
    if url.endswith("/"):
        return 200, '<a href="/terms">Terms of use</a>'
    return 200, "Publisher terms and contact information."


def read_policy(client, url):
    result = inspect_site(client, url, mock_read)
    result.delay = 0
    return result


def access(client, url, policy):
    eligible_page(client, url, policy, read=mock_read)


def test_prototype_ingests_from_zero_and_isolates_projection_and_refreshes(engine, settings):
    live = settings.model_copy(update={"dataset_scope": "live", "ingestion_mode": "prototype",
        "prototype_catalogue_enabled": True, "ingestion_enabled": True, "firecrawl_api_key": SecretStr("fixture")})
    now = utcnow() - timedelta(days=10)

    def search(_client, _key, query, _deadline, *, country):
        assert country == "BZ"
        if "charity" in query:
            return [{"url": COMMUNITY, "title": "Menstrual products support"}], 2
        return [{"url": PRODUCT, "title": "Sanitary pads 10 units"}], 2

    fields = dict(country="BZ", max_queries=2, max_pages=2, search=search, policy_check=read_policy, page_check=access)
    with Session(engine, expire_on_commit=False) as db:
        assert db.scalar(select(func.count()).select_from(Source).where(Source.dataset_scope == "preview")) == 0
        result = run_prototype(db, live, job="all", clock=lambda: now, **fields,
            fetch=lambda _client, _key, url, *_args, **_kwargs: ScrapedPage(product_html() if url == PRODUCT else community_html(), 1))
        assert result["products_imported"] == 1
        assert result["community_records"] == 1
        assert result["reported_credits"] == 6 and result["estimated_credits"] == 8
        assert db.scalar(select(PrototypePage).where(PrototypePage.url == PRODUCT)).facts["sku"] == "fixture-123"
        assert db.scalar(select(CommunityProgram).where(CommunityProgram.dataset_scope == "preview")).status == "pending"
        offer = db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "preview"))
        assert offer.publication_status == "staged" and offer.retailer_location_id is None

        later = now + timedelta(days=9)
        result = run_prototype(db, live, job="availability", clock=lambda: later, **fields,
            fetch=lambda *_args, **_kwargs: ScrapedPage(product_html("15.00", "OutOfStock"), 1))
        assert result["pages_scraped"] == 1
        assert db.scalar(select(func.count()).select_from(PriceObservation).where(PriceObservation.dataset_scope == "preview")) == 1
        assert db.scalar(select(func.count()).select_from(AvailabilityObservation).where(
            AvailabilityObservation.dataset_scope == "preview")) == 2

    with TestClient(create_app(live)) as preview:
        result = preview.get("/api/v1/products?country=BZ").json()
        assert result["is_prototype"] and len(result["listings"]) == 1
        item = result["listings"][0]
        assert item["requires_review"] and item["price_amount"] == "12.5000" and item["stock_units"] is None
        assert item["published_online_availability"] == "out_of_stock"
        group = preview.get("/api/v1/products?country=BZ&group_by_product=true&limit=1").json()["products"][0]
        assert group["variants"][0]["offers"][0]["id"] == item["id"]
        history = preview.get(f"/api/v1/listings/{item['id']}/price-history")
        assert history.status_code == 200 and len(history.json()) == 1
        grounded = preview.post("/api/v1/guide", json={
            "message": "Where can I buy disposable pads with 15 BZD?", "country": "BZ",
        }).json()
        assert grounded["search_status"] == "grounded"
        assert grounded["ai_status"] == "provider_unavailable"
        assert grounded["recommendations"]["products"][0]["product"]["representative"]["id"] == item["id"]
        assert grounded["community_programs"] == []
        nearby = preview.post("/api/v1/guide", json={"message": "Where can I get free products near me?", "country": "BZ"}).json()
        assert nearby["search_status"] == "needs_location"
        guide = preview.post("/api/v1/guide", json={"message": "How do I use pads?", "country": "BZ"}).json()
        assert guide["catalogue_examples"][0]["id"] == item["id"]
        directory = preview.get("/api/v1/community-resources?country=BZ").json()
        assert directory["programs"] == [] and directory["suggested_programs"][0]["historical"] is True
        token = preview.post("/api/v1/sessions", json={"role": "consumer"}).json()["token"]

    commercial = live.model_copy(update={"ingestion_mode": "production"})
    with TestClient(create_app(commercial)) as production:
        assert production.get("/api/v1/products?country=BZ").json()["listings"] == []
        assert production.get(f"/api/v1/listings/{item['id']}/price-history").status_code == 404
        assert production.get("/api/v1/community-resources?country=BZ").json()["suggested_programs"] == []
        blocked = production.post("/api/v1/plans", headers={"Authorization": "Bearer " + token},
            json={"client_request_id": "97e33791-feef-4dba-8d9a-a978c1a01340",
                  "preferences": {"access_area": {"country": "BZ"}}})
        assert blocked.status_code == 403


def test_regional_plan_and_safe_candidate_urls(engine):
    assert candidate_url("https://walmart.com.gt/toallas%20femeninas/p?srsltid=tracking") == (
        "https://walmart.com.gt/toallas%20femeninas/p"
    )
    with Session(engine) as db:
        plan = regional_plan(db, utcnow())
    assert len(plan) == 56
    assert {code for code, kind, _ in plan[:7] if kind == "product"} == {"BZ", "CR", "GT", "HN", "NI", "PA", "SV"}
    assert {code for code, kind, _ in plan if kind == "community"} == {"BZ", "CR", "GT", "HN", "NI", "PA", "SV"}


def test_collection_extracts_multiple_verified_offers_from_one_page(engine, settings):
    live = settings.model_copy(update={"dataset_scope": "live", "ingestion_mode": "prototype",
        "prototype_catalogue_enabled": True, "ingestion_enabled": True, "firecrawl_api_key": SecretStr("fixture")})
    landing = "https://retailer.com.bz/menstrual-products"
    html = '<script type="application/ld+json">' + json.dumps({"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "item": {"@type": "Product", "name": title, "url": url,
         "brand": "Fixture", "offers": {"@type": "Offer", "price": "9.99", "priceCurrency": "BZD", "url": url}}}
        for title, url in (("Sanitary pads", PRODUCT), ("Menstrual cup", "https://retailer.com.bz/products/menstrual-cup"),
                           ("Menstrual disc", "https://other.com.bz/products/disc"),
                           ("Tampons", "https://retailer.com.bz/private/products/tampons"))
    ]}) + "</script>"
    with Session(engine, expire_on_commit=False) as db:
        result = run_prototype(db, live, job="all", max_pages=1, max_credits=4, policy_check=read_policy,
            page_check=access, plan_override=[("BZ", "product", "regional fixture")],
            search=lambda *_args, **_kwargs: ([{"url": landing, "title": "Menstrual products"}], 2),
            fetch=lambda *_args, **_kwargs: ScrapedPage(html, 1))
        assert result["listings_imported"] == 2 and result["pages_scraped"] == 1
        evidence = db.scalar(select(PrototypePage).where(PrototypePage.url == PRODUCT))
        assert evidence.facts["collection_evidence_url"] == landing
    with TestClient(create_app(live)) as api:
        grouped = api.get("/api/v1/products?country=BZ&group_by_product=true").json()
        assert len(grouped["products"]) == 2
        assert {row["source_url"] for row in grouped["listings"]} == {PRODUCT, "https://retailer.com.bz/products/menstrual-cup"}


def test_product_group_preserves_publisher_variants_and_currency(engine, settings):
    source = SimpleNamespace(id="preview-fixture", country_code="BZ", homepage="https://retailer.com.bz/", name="Store")
    markup = '<script type="application/ld+json">' + json.dumps({"@type": "ProductGroup", "url": PRODUCT,
        "name": "Sanitary pads", "brand": "Fixture", "hasVariant": [
            {"@type": "Product", "name": "Sanitary pads - " + size, "offers": {"@type": "Offer",
              "price": "9.99", "priceCurrency": "BZD", "url": PRODUCT + "?variant=" + str(index),
              "availability": "https://schema.org/" + status}}
            for index, (size, status) in enumerate([("Large", "InStock"), ("Small", "OutOfStock")], 1)
        ]}) + "</script>"
    rows = extract_products(markup, source, PRODUCT, utcnow())
    assert len({entry[0].external_id for entry in rows}) == 2
    assert [(entry[0].variant_label, entry[0].currency, entry[2]["published_orderable"]) for entry in rows] == [
        ("Large", "BZD", True), ("Small", "BZD", False),
    ]
    live = settings.model_copy(update={"dataset_scope": "live", "ingestion_enabled": True,
                                      "firecrawl_api_key": SecretStr("fixture")})
    with Session(engine, expire_on_commit=False) as db:
        result = run_prototype(db, live, job="all", max_pages=1, max_credits=4, policy_check=read_policy,
            page_check=access, plan_override=[("BZ", "product", "variant fixture")],
            search=lambda *_args, **_kwargs: ([{"url": PRODUCT, "title": "Sanitary pads"}], 2),
            fetch=lambda *_args, **_kwargs: ScrapedPage(markup, 1))
        assert result["listings_imported"] == 2
        availability = db.scalar(select(func.count()).select_from(AvailabilityObservation)
                                 .where(AvailabilityObservation.dataset_scope == "preview"))
        assert availability == 2


def test_material_leads_are_internal_and_idempotent(engine):
    hits = [{"url": "https://fabric.example.bz/catalogue", "title": "Recycled cotton fabric supplier"}]
    with Session(engine) as db:
        _, count, _ = record_discovery(db, "BZ", "materials", hits, utcnow)
        assert count == 1
        _, count, _ = record_discovery(db, "BZ", "materials", hits, utcnow)
        assert count == 0
        work = db.scalar(select(CatalogueAIDecision).where(CatalogueAIDecision.dataset_scope == "preview"))
        assert work.status == "pending_provider"
        assert work.evidence["record"]["purpose"] == "material_supplier_discovery"
        assert db.scalar(select(func.count()).select_from(RetailListing).where(RetailListing.dataset_scope == "preview")) == 0
        assert db.scalar(select(func.count()).select_from(PrototypePage)) == 0


def test_shopify_embedded_variants_preserve_currency_and_online_orderability():
    variants = [
        {"id": 11, "title": "Option A", "price": 1250, "sku": "sku-a", "available": True},
        {"id": 12, "title": "Option B", "price": 1600, "sku": "sku-b", "available": False},
    ]
    markup = (
        '<meta property="og:type" content="product"><meta property="og:price:currency" content="BZD">'
        '<script type="application/json" id="ProductJson-product-template">'
        + json.dumps({"handle": "sanitary-pads", "title": "Sanitary Pads 10 units", "variants": variants})
        + "</script>"
    )
    source = SimpleNamespace(id="preview-fixture", country_code="BZ", homepage="https://retailer.com.bz/", name="Store")
    first, second = extract_products(markup, source, PRODUCT, utcnow())
    assert (str(first[0].price_amount), str(second[0].price_amount)) == ("12.5", "16")
    assert first[0].external_id != second[0].external_id
    assert first[0].availability == second[0].availability == "unknown"
    assert first[2]["published_orderable"] is True and second[2]["published_orderable"] is False


def test_published_restrictions_and_wildcard_robots_override():
    def restricted(_client, url, **kwargs):
        if url.endswith("/terms"):
            return 200, "You may not use automated robots to scrape this website."
        return mock_read(_client, url, **kwargs)

    site = inspect_site(None, PRODUCT, restricted)
    assert site.reason == "terms_restrict_collection" and site.reuse == "restricted"
    allowed = read_policy(None, PRODUCT)
    try:
        access(None, "https://retailer.com.bz/private-product", allowed)
    except FetchError as error:
        assert str(error) == "robots_disallowed"
    else:
        raise AssertionError("robots wildcard rule must reject the product")
