"""Discover, verify and collect bounded prototype evidence using Firecrawl."""

import asyncio
import json
from collections import Counter, deque
from datetime import timedelta
from time import monotonic
from urllib.parse import parse_qsl, quote, urlsplit, urlunsplit
from uuid import uuid4

import httpx
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.exc import IntegrityError

from app.catalogue.csv_rows import decode_row
from app.catalogue.ingest import Batch
from app.catalogue.models import (
    AvailabilityObservation,
    CollectorLease,
    CommunityProgram,
    IngestionRun,
    PriceObservation,
    PrototypePage,
    Retailer,
    RetailerLocation,
    RetailListing,
    Source,
)
from app.catalogue.normalize import key, normalized
from app.geography import BranchEvidence
from app.ingestion.collector import DEADLINE, LOCK, acquire, audit, debit
from app.ingestion.firecrawl import MAX_RESPONSE, FetchError, approved_url, scrape
from app.ingestion.prototype_access import eligible_page, inspect_site
from app.ingestion.prototype_facts import (
    COUNTRY_INFO,
    catalogue_links,
    catalogue_records,
    category,
    community_facts,
    extract_products,
    label,
)
from app.ingestion.semantic import discovery_queries, queue_decision
from app.models import utcnow
from app.services.plans import insert_once

SEARCH_URL = "https://api.firecrawl.dev/v2/search"
JOBS = ("all", "discover", "collect", "products", "prices", "availability", "community", "materials")
SEARCH_ONLY = {"discover", "materials"}
SEARCH_COST = 2
EXCLUDE_DOMAINS = ["amazon.com", "facebook.com", "instagram.com", "tiktok.com", "youtube.com", "pinterest.com", "academia.edu"]
RETAILER_HINTS = {
    "CR": ("site:foemicr.com/products toallas de tela", "site:ciclicaoficial.com/products copa menstrual"),
    "PA": ("site:titan.com.pa/products toallas sanitarias",),
    "GT": ("site:walmart.com.gt toallas sanitarias precio",),
}


def search_plan(job):
    product = []
    alternate = []
    community = []
    materials = []
    for code, (en, es, city) in COUNTRY_INFO.items():
        spanish = f'"toallas sanitarias" comprar precio {es}'
        english = f'"sanitary pads" buy price {en}'
        product.append((code, "product", english if code == "BZ" else spanish))
        alternate.append((code, "product",
            f"{es} {city} productos menstruales tampones tienda fabricante distribuidor mayorista"
            if code == "BZ" else f"{en} {city} menstrual products shop brand manufacturer wholesaler buy pads price"))
        materials.append((code, "materials",
            f"{en} wholesale reusable cloth recycled cotton textile supplier" if code == "BZ"
            else f"{es} {city} proveedor mayorista tela algodón textiles reciclados"))
        community.append((code, "community", (
            f"{en} menstrual products assistance charity nonprofit period kit programme"
            if code == "BZ" else f"{es} programas entrega toallas sanitarias kits menstruales donación ONG fundación"
        )))
    if job == "discover":
        return product + alternate
    if job == "community":
        return community
    if job == "materials":
        return materials
    if job == "all":
        return product + community + alternate
    return []


def query_firecrawl(client, secret, query, deadline, *, country=None):
    try:
        with client.stream(
            "POST", SEARCH_URL, headers={"Authorization": f"Bearer {secret}"},
            json={"query": query, "limit": 6, "sources": ["web"], "excludeDomains": EXCLUDE_DOMAINS,
                  "timeout": 15000, **({"country": country} if country else {})},
            follow_redirects=False,
        ) as response:
            if response.status_code in (401, 402, 403, 429):
                raise FetchError(f"search_http_{response.status_code}")
            if not response.is_success:
                raise FetchError("search_unavailable")
            content = bytearray()
            for chunk in response.iter_bytes(8192):
                content.extend(chunk)
                if len(content) > MAX_RESPONSE or monotonic() >= deadline:
                    raise FetchError("search_response_limit")
        result = json.loads(content)
        if result.get("success") is not True or not isinstance(result.get("data"), dict):
            raise FetchError("search_invalid_response")
        hits = result["data"].get("web")
        if not isinstance(hits, list):
            raise FetchError("search_invalid_response")
        credits = result.get("creditsUsed")
        return hits[:6], credits if type(credits) is int and 0 <= credits <= 1_000_000 else None
    except (ValueError, AttributeError, httpx.HTTPError, RecursionError):
        raise FetchError("search_invalid_response") from None


def candidate_url(value):
    if not isinstance(value, str):
        raise ValueError("invalid_candidate_url")
    parts = urlsplit(value)
    tracking = {"gclid", "fbclid", "srsltid", "msclkid", "gbraid", "wbraid", "_gl"}
    if any(k.casefold() not in tracking and not k.casefold().startswith("utm_")
           for k, _ in parse_qsl(parts.query, keep_blank_values=True, max_num_fields=30)):
        raise ValueError("candidate_functional_query")
    if parts.path in ("", "/"):
        raise ValueError("candidate_homepage")
    # Preserve product-selection parameters by holding those URLs for review.
    return approved_url(urlunsplit((parts.scheme, parts.netloc, quote(parts.path, safe="/%~.-_"), "", "")))


def record_discovery(db, country, kind, hits, clock):
    sources = set()
    pages = 0
    skipped = Counter()
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        try:
            url = candidate_url(hit.get("url"))
        except ValueError as exc:
            reason = str(exc)
            skipped[reason if reason in {"candidate_functional_query", "candidate_homepage"} else "unsupported_candidate_url"] += 1
            continue
        hostname = urlsplit(url).hostname
        suffix = hostname.rsplit(".", 1)[-1].upper()
        if suffix in COUNTRY_INFO and suffix != country:
            skipped["country_conflict"] += 1
            continue
        title = label(hit.get("title"))
        path = urlsplit(url).path
        if kind == "product" and (
            path.lower().endswith(".pdf") or any(segment in hostname.split(".") for segment in ("gov", "gob", "edu", "ac"))
            or not (category((title or "") + " " + path) or any(phrase in normalized((title or "") + " " + path)
                    for phrase in ("toallas y tampones", "toallas-y-tampones", "productos menstruales",
                                   "menstrual products", "feminine care", "higiene femenina")))
        ):
            skipped["not_product_page"] += 1
            continue
        if kind == "community" and not any(
            term in ((title or "") + " " + url).lower() for term in ("menstr", "period", "sanitari", "kit")
        ):
            skipped["not_community_page"] += 1
            continue
        if kind == "materials":
            if not title or not any(term in normalized(title + " " + path) for term in
                                    ("textil", "tejid", "tela", "algodon", "cotton", "fabric", "cloth", "fibre", "fiber")):
                skipped["not_material_source"] += 1
                continue
            source_id = key("material-source", country, hostname)
            evidence = {"record": {"label": title, "url": url, "country": country, "purpose": "material_supplier_discovery"}}
            pages += queue_decision(db, "preview", "source", source_id, None, evidence)
            db.flush()
            sources.add(source_id)
            continue
        source_id = "preview-" + key("firecrawl-site", country, hostname)[:56]
        origin = f"https://{hostname}/"
        insert_once(db, Source, {
            "id": source_id, "dataset_scope": "preview", "name": hostname, "country_code": country,
            "homepage": origin, "attribution": hostname, "acquisition_method": "firecrawl",
            "permission_status": "pending", "allowed_uses": ["preview"], "enabled": False,
            "collection_status": "unknown", "commercial_reuse_status": "unreviewed",
        }, ["dataset_scope", "id"])
        if kind == "product":
            insert_once(db, Retailer, {
                "id": key("preview-retailer", source_id), "dataset_scope": "preview", "source_id": source_id,
                "display_name": hostname, "website": origin, "channel": "online",
            }, ["dataset_scope", "id"])
        id_ = key("prototype-page", source_id, url, kind)
        if db.get(PrototypePage, id_) is None:
            db.add(PrototypePage(id=id_, dataset_scope="preview", source_id=source_id,
                url=url, kind=kind, status="discovered", discovered_at=clock(),
                facts={"indexed_title": title} if title else None))
            db.flush()
            pages += 1
        sources.add(source_id)
    return sources, pages, skipped


def parser_retry(page):
    facts = page.facts or {}
    revision, reason = facts.get("bulk_parser_revision"), facts.get("last_reason")
    return ((revision is None and reason in ("currency_unverified", "price_unverified"))
            or (revision == 1 and reason == "record_requires_review"))


def queue(db, job, settings, country, limit, now, refresh_page=None, bulk=False):
    statement = select(PrototypePage, Source).join(Source, (Source.dataset_scope == PrototypePage.dataset_scope)
        & (Source.id == PrototypePage.source_id)).where(PrototypePage.dataset_scope == "preview",
                                                      Source.permission_status != "rejected")
    if country:
        statement = statement.where(Source.country_code == country)
    cooldown = or_(PrototypePage.checked_at.is_(None), PrototypePage.checked_at <= now - timedelta(hours=12))
    if refresh_page:
        statement = statement.where(PrototypePage.id == refresh_page, PrototypePage.kind == "product",
                                    PrototypePage.status == "collected", Source.collection_status == "permitted")
    elif job in ("all", "collect", "products", "community"):
        if bulk:
            revision = PrototypePage.facts["bulk_parser_revision"].as_integer()
            reason = PrototypePage.facts["last_reason"].as_string()
            cooldown = or_(cooldown, and_(revision.is_(None), reason.in_(("currency_unverified", "price_unverified"))),
                           and_(revision == 1, reason == "record_requires_review"))
        statement = statement.where(PrototypePage.collected_at.is_(None), cooldown)
        if job not in ("all", "collect"):
            statement = statement.where(PrototypePage.kind == ("product" if job == "products" else "community"))
    else:
        field = PrototypePage.price_checked_at if job == "prices" else PrototypePage.stock_checked_at
        statement = statement.where(PrototypePage.kind == "product", PrototypePage.collected_at.is_not(None),
            cooldown, or_(field.is_(None), field <= now - timedelta(days=settings.prototype_refresh_days)))
    rows = db.execute(statement.order_by(PrototypePage.checked_at.asc().nulls_first(),
        PrototypePage.discovered_at, PrototypePage.id).limit(limit)).all()
    if bulk:
        rows.sort(key=lambda entry: not parser_retry(entry[0]))
    groups = {}
    for page, source in rows:
        groups.setdefault((page.kind, source.country_code), []).append((page, source))
    while any(groups.values()):
        for values in groups.values():
            if values:
                yield values.pop(0)


def verified_osm_link(db, facts, country):
    address = facts["published_address"]
    if not address.get("streetAddress") or not address.get("addressLocality"):
        return None
    for type_, id_ in facts["publisher_osm_refs"]:
        mapped = db.scalar(select(RetailerLocation).where(
            RetailerLocation.dataset_scope == "live", RetailerLocation.osm_active.is_(True),
            RetailerLocation.country_code == country, RetailerLocation.osm_type == type_, RetailerLocation.osm_id == id_,
        ))
        if (mapped and normalized(mapped.street_address) == normalized(address["streetAddress"])
            and normalized(mapped.locality) == normalized(address["addressLocality"])):
            return mapped.id
    return None


def record_program(db, page, source, html, now):
    values = community_facts(html, source, page.url, now)
    id_ = key("preview-community", page.id)
    current = db.get(CommunityProgram, ("preview", id_))
    if current:
        for name, value in values.items():
            setattr(current, name, value)
    else:
        db.add(CommunityProgram(dataset_scope="preview", id=id_, source_id=source.id, **values))


def preserve_independent_observations(db, page, source, job, raw):
    if job == "prices":
        raw.update(availability="unknown", availability_observed_at="")
    if job == "availability":
        listing = db.scalar(select(RetailListing).where(RetailListing.dataset_scope == "preview",
            RetailListing.source_id == source.id, RetailListing.source_url == page.url,
            RetailListing.external_id == raw["external_id"]))
        observation = db.scalar(select(PriceObservation).where(
            PriceObservation.dataset_scope == "preview", PriceObservation.source_id == source.id,
            PriceObservation.listing_id == (listing.id if listing else None),
        ).order_by(PriceObservation.observed_at.desc(), PriceObservation.id).limit(1))
        if not observation or observation.observed_at is None:
            raise ValueError("previous_price_missing")
        for field in ("price_amount", "currency", "price_type", "observed_at"):
            raw[field] = observation.original_values[field]
    return decode_row(raw, source.id, "preview", None)


def record_product(db, page, source, html, job, now, *, offers=None):
    offers = offers if offers is not None else extract_products(html, source, page.url, now)
    retailer_name = offers[0][0].retailer
    source.name = retailer_name
    source.attribution = retailer_name
    retailer_id = key("preview-retailer", source.id)
    if retailer := db.get(Retailer, ("preview", retailer_id)):
        retailer.display_name = retailer_name
    batch = Batch(db, source.id, "preview", now)
    inserted = 0
    variants = {}
    for row, raw, facts in offers:
        if job in ("prices", "availability"):
            row = preserve_independent_observations(db, page, source, job, raw)
        orderable = facts["published_orderable"]
        if job == "availability" and row.availability == "unknown" and orderable is None:
            continue
        inserted += int(batch.record(row, raw))
        if orderable is not None and job != "prices" and row.availability == "unknown":
            listing_id = key("listing", source.id, retailer_id, row.external_id)
            batch.add(AvailabilityObservation, {
                "id": key("orderability", listing_id, now), "listing_id": listing_id, "source_id": source.id,
                "observed_at": now, "ingestion_at": now, "stock_units": None,
                "availability": "orderable" if orderable else "not_orderable",
            })
        if job == "prices":
            orderable = (page.facts or {}).get("variants", {}).get(row.external_id, {}).get("published_orderable")
        variants[row.external_id] = {"sku": facts["sku"], "published_orderable": orderable}
    if not variants:
        raise ValueError("online_availability_unpublished")
    facts = offers[0][2]
    if match := verified_osm_link(db, facts, source.country_code):
        facts["osm_match_location_id"] = match
    page.facts = {**(page.facts or {}), **facts, "variants": variants}
    address = facts["published_address"]
    if facts["physical_seller"] and address.get("streetAddress") and address.get("addressLocality"):
        evidence = BranchEvidence(
            country_code=source.country_code,
            branch_name=retailer_name,
            external_location_id=key("publisher-address", source.id, normalized(address["streetAddress"]),
                                     normalized(address["addressLocality"])),
            administrative_area_1=address.get("addressRegion"),
            street_address=address["streetAddress"],
            locality=address["addressLocality"],
            postal_code=(address.get("postalCode") or "")[:32] or None,
            location_source_url=page.url,
            location_verified_at=now,
        )
        batch.record_branch(source, evidence)
    batch.write(db)
    return inserted


def record_product_page(db, page, source, html, job, now, policy):
    if job in ("prices", "availability"):
        inserted = record_product(db, page, source, html, job, now)
        return 1, inserted
    try:
        inserted = record_product(db, page, source, html, job, now)
        return 1, inserted
    except ValueError as error:
        if str(error) not in ("ambiguous_product", "no_structured_menstrual_product", "offer_url_mismatch"):
            raise
    total, accepted = 0, 0
    for candidate, offers in catalogue_records(html, source, page.url, now, candidate_url):
        if candidate == page.url or not policy.allowed(candidate):
            continue
        id_ = key("prototype-page", source.id, candidate, "product")
        child = db.get(PrototypePage, id_)
        if child and child.collected_at:
            continue
        try:
            with db.begin_nested():
                if child is None:
                    child = PrototypePage(id=id_, dataset_scope="preview", source_id=source.id, url=candidate,
                        kind="product", status="collected", discovered_at=now)
                    db.add(child)
                inserted = record_product(db, child, source, html, job, now, offers=offers)
                child.facts = {**child.facts, "collection_evidence_url": page.url}
                child.status = "collected"
                child.collected_at = child.price_checked_at = child.stock_checked_at = now
            total += inserted
            accepted += 1
        except (IntegrityError, ValueError):
            continue
    links = [{"url": candidate, "title": title} for candidate, title in catalogue_links(html, page.url, candidate_url).items()
             if policy.allowed(candidate)]
    linked = record_discovery(db, source.country_code, "product", links, lambda: now)[1]
    if not accepted and not links:
        raise ValueError("no_structured_menstrual_product")
    page.facts = {**(page.facts or {}), "catalogue_landing": True, "new_product_links": linked}
    return accepted, total


def collect(
    db, run, settings, client, job, pages, clock, deadline, credit_limit, country,
    counters, skipped_sources, *, policy_check, page_check, fetch, refresh_page=None, bulk=False,
):
    policies = {}
    attempted = 0
    per_host = Counter()
    countries = set()
    origin_blocked = set()
    limit = min(160, max(32, pages * 12))
    pending = deque(queue(db, job, settings, country, limit, clock(), refresh_page, bulk=bulk))
    queued = {page.id for page, _ in pending}
    while pending:
        page, source = pending.popleft()
        if attempted >= pages or monotonic() >= deadline or max(run.estimated_credits, run.reported_credits or 0) >= credit_limit:
            break
        if job in ("prices", "availability") and (page.facts or {}).get("catalogue_landing"):
            continue
        if bulk and (page.facts or {}).get("last_reason") in {"no_structured_menstrual_product", "community_program_unverified"}:
            continue
        host = urlsplit(page.url).hostname
        if host in origin_blocked or per_host[host] >= 2:
            continue
        if host not in policies:
            policies[host] = policy_check(client, page.url)
        policy = policies[host]
        now = clock()
        source.collection_checked_at = now
        source.collection_evidence = policy.evidence()
        source.commercial_reuse_status = policy.reuse
        source.terms_url = policy.terms_urls[0] if policy.terms_urls else None
        page.checked_at = now
        credits = None
        sent = False
        try:
            page_check(client, page.url, policy)
            source.collection_status = "permitted"
            counters["eligible_sources"].add(source.id)
            if max(run.estimated_credits, run.reported_credits or 0) + settings.ingestion_credits_per_call > credit_limit:
                break
            if not debit(db, run, settings, clock()):
                break
            per_host[host] += 1
            attempted += 1
            counters["scrape_requests"] += 1
            sent = True
            result = fetch(client, settings.firecrawl_api_key.get_secret_value(), page.url, {page.url},
                deadline=deadline, basic_proxy=True)
            credits = result.credits
            counters["pages_scraped"] += 1
            observed = clock()
            with db.begin_nested():
                if page.kind == "community":
                    record_program(db, page, source, result.html, observed)
                    counters["community_records"] += 1
                else:
                    extracted, inserted = record_product_page(db, page, source, result.html, job, observed, policy)
                    counters["products_extracted"] += extracted
                    counters["pages_discovered"] += (page.facts or {}).get("new_product_links", 0)
                    counters["products_imported"] += extracted if inserted > 0 and page.collected_at is None else 0
                    counters["listings_imported"] += inserted if page.collected_at is None else 0
                    counters["observations_imported"] += inserted
                    if job != "availability":
                        page.price_checked_at = observed
                    if job != "prices":
                        page.stock_checked_at = observed
                page.collected_at = page.collected_at or observed
                page.status = "collected"
                source.last_success_at = observed
            countries.add(source.country_code)
            outcome = "collected"
        except FetchError as error:
            outcome = str(error)
            if not sent:
                skipped_sources.setdefault(source.id, set()).add(outcome)
                if policy.reason or outcome in ("origin_access_restricted", "access_challenge"):
                    origin_blocked.add(host)
                    source.collection_status = "restricted" if policy.reuse == "restricted" else "held"
            if not sent or outcome in ("source_unavailable", "provider_redirect", "provider_rejected"):
                page.status = "held"
        except (IntegrityError, ValueError, RecursionError) as error:
            outcome = str(error) if isinstance(error, ValueError) and str(error).replace("_", "").isalnum() else "record_requires_review"
            page.status = "held"
        if outcome != "collected":
            # Retain the last successful snapshot when a refresh or fetch fails. Restrictions
            # are enforced separately by the source and must still remove the page from search.
            if page.collected_at and source.collection_status == "permitted":
                page.status = "collected"
            page.facts = {**(page.facts or {}), "last_reason": outcome}
        if bulk and sent:
            page.facts = {**(page.facts or {}), "bulk_parser_revision": 2}
        audit(db, run, {"url": page.url, "source": source.id, "kind": page.kind}, outcome, credits)
        if outcome == "collected" and (page.facts or {}).get("new_product_links"):
            for next_page, next_source in queue(db, job, settings, country, limit, clock(), bulk=bulk):
                if next_page.id not in queued:
                    queued.add(next_page.id)
                    pending.append((next_page, next_source))
        if sent and outcome in ("rate_limited", "provider_authentication_failed", "provider_credits_exhausted"):
            break
    return countries


def run_prototype(
    db, settings, *, job="all", country=None, max_queries=None, max_pages=None, max_credits=None, offline=False,
    http=None, search=query_firecrawl, policy_check=inspect_site, page_check=eligible_page, fetch=scrape, clock=utcnow,
    refresh_page=None, plan_override=None,
):
    if settings.catalogue_scope != "live":
        return {"status": "live_scope_required"}
    if refresh_page and (job != "prices" or not country):
        raise ValueError("A targeted preview refresh requires a country and the prices job.")
    queries = min(max_queries or settings.prototype_max_queries, settings.prototype_max_queries)
    pages = min(max_pages or settings.prototype_max_pages, settings.prototype_max_pages, settings.ingestion_max_pages)
    if refresh_page:
        pages = 1
    credit_limit = min(max_credits or settings.ingestion_daily_credits, settings.ingestion_daily_credits, settings.ingestion_monthly_credits)
    plan = [(code, kind, query) for code, kind, query in search_plan(job) if not country or code == country]
    if plan_override is not None:
        plan = plan_override
    if plan_override is None and job == "discover" and country:
        plan = [(country, "product", query) for query in RETAILER_HINTS.get(country, ())] + plan
    if job in ("all", "community"):
        # Leave at least one scrape reservation for combined discovery and collection jobs.
        queries = min(queries, max(0, (credit_limit - settings.ingestion_credits_per_call) // SEARCH_COST))
    if offline:
        queued = sum(1 for _ in queue(db, job, settings, country, pages, clock(), refresh_page)) if job not in SEARCH_ONLY else 0
        return {"status": "planned", "discovery_queries": min(queries, len(plan)), "queued_pages": queued,
                "maximum_pages": pages, "estimated_credits": 0}
    if not settings.ingestion_enabled:
        return {"status": "disabled"}
    if not settings.firecrawl_api_key.get_secret_value().strip():
        return {"status": "missing_firecrawl_key"}
    owner, now = str(uuid4()), clock()
    if not acquire(db, owner, now):
        return {"status": "overlap"}
    client = http or httpx.Client(timeout=httpx.Timeout(18, connect=5), trust_env=False)
    deadline = monotonic() + DEADLINE
    run = IngestionRun(id=owner, operation="prototype-" + job, started_at=now, status="running",
                       estimated_credits=0, counts={}, items=[])
    db.add(run)
    db.commit()
    stats = {"retailers_discovered": set(), "eligible_sources": set(), "discovery_queries": 0,
             "pages_discovered": 0, "ngo_resources_discovered": 0, "scrape_requests": 0, "pages_scraped": 0,
             "products_extracted": 0, "products_imported": 0, "listings_imported": 0, "community_records": 0,
             "material_sources_discovered": 0, "observations_imported": 0}
    skipped = {}
    discarded = Counter()
    discovered_countries = set()
    try:
        ai_status = 'not_requested'
        if plan_override is None and plan and job != "all" and queries > 1:
            suggestion_country, kind, _ = plan[0]
            ai_status, suggestions = asyncio.run(discovery_queries(settings, suggestion_country, kind))
            plan[1:1] = [(suggestion_country, kind, text) for text in suggestions[:1]]
        search_halted = False
        for code, kind, query in plan[:queries]:
            if (monotonic() >= deadline or max(run.estimated_credits, run.reported_credits or 0) + SEARCH_COST > credit_limit
                or not debit(db, run, settings, clock(), cost_per_call=SEARCH_COST)):
                break
            stats["discovery_queries"] += 1
            try:
                hits, credits = search(client, settings.firecrawl_api_key.get_secret_value(), query, deadline, country=code)
            except FetchError as error:
                audit(db, run, {"country": code, "kind": kind, "query_key": key(code, kind, query)}, str(error))
                if str(error) in ("search_http_401", "search_http_402", "search_http_403", "search_http_429"):
                    search_halted = True
                    break
                continue
            found, new, reasons = record_discovery(db, code, kind, hits, clock)
            discarded.update(reasons)
            if found:
                discovered_countries.add(code)
            if kind == "product":
                stats["retailers_discovered"].update(found)
                stats["pages_discovered"] += new
            elif kind == "community":
                stats["ngo_resources_discovered"] += new
            else:
                stats["material_sources_discovered"] += new
            audit(db, run, {"country": code, "kind": kind, "leads": new, "query_key": key(code, kind, query),
                            "discarded_hits": dict(reasons)}, "search_complete", credits)
        import_countries = collect(db, run, settings, client, job, pages, clock, deadline, credit_limit, country,
            stats, skipped, policy_check=policy_check, page_check=page_check, fetch=fetch, refresh_page=refresh_page, bulk=plan_override is not None) if job not in SEARCH_ONLY and not search_halted else set()
        reasons = Counter(reason for outcomes in skipped.values() for reason in outcomes)
        summary = {name: len(value) if isinstance(value, set) else value for name, value in stats.items()}
        summary.update(ai_discovery=ai_status, countries_discovered=sorted(discovered_countries), countries_imported=sorted(import_countries),
                       sources_skipped=len(skipped), source_skip_reasons=dict(reasons), discarded_hits=dict(discarded))
        run.counts = {**run.counts, **summary}
        run.status = "complete" if run.items else "no_work"
        run.finished_at = clock()
        db.commit()
        return {"id": owner, "status": run.status, **summary,
                "estimated_credits": run.estimated_credits, "reported_credits": run.reported_credits,
                "outcomes": dict(Counter(item["status"] for item in run.items))}
    except Exception:
        db.rollback()
        run.status = "aborted"
        run.finished_at = clock()
        db.commit()
        raise
    finally:
        if http is None:
            client.close()
        db.execute(delete(CollectorLease).where(CollectorLease.id == LOCK, CollectorLease.owner == owner))
        db.commit()
