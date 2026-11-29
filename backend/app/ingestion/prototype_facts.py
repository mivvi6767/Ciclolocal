"""Project explicit publisher facts into the existing normalized catalogue."""

import json
import re
from datetime import UTC, datetime
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urljoin, urlsplit

from app.catalogue.csv_rows import REQUIRED, decode_row
from app.catalogue.normalize import CATEGORY_DETAILS, gtin14, key, normalized
from app.ingestion.firecrawl import StructuredMarkup, is_type
from app.ingestion.registry import COUNTRY_CURRENCIES
from app.services.discovery import candidates

COUNTRY_INFO = {
    "BZ": ("Belize", "Belice", "Belize City"),
    "GT": ("Guatemala", "Guatemala", "Ciudad de Guatemala"),
    "HN": ("Honduras", "Honduras", "Tegucigalpa"),
    "SV": ("El Salvador", "El Salvador", "San Salvador"),
    "NI": ("Nicaragua", "Nicaragua", "Managua"),
    "CR": ("Costa Rica", "Costa Rica", "San José"),
    "PA": ("Panama", "Panamá", "Ciudad de Panamá"),
}
LOCAL_CURRENCY = {"BZ": "BZD", "GT": "GTQ", "HN": "HNL", "NI": "NIO", "CR": "CRC", "PA": "PAB"}
PRODUCTS = (
    ("reusable_pad", r"toallas? (?:sanitarias? )?(?:reutilizables?|de tela)|(?:reusable|cloth|washable) (?:menstrual |sanitary )?pads?"),
    ("menstrual_cup", r"copas? menstrual(?:es)?|menstrual cups?"),
    ("menstrual_disc", r"discos? menstrual(?:es)?|menstrual discs?"),
    ("period_underwear", r"(?:ropa interior|bragas?|panties?|calzones?) menstrual(?:es)?|(?:period|menstrual) (?:underwear|panties)"),
    ("tampon", r"tampon(?:es|s)?"),
    ("pantyliner", r"protectores? diarios?|panty ?liners?|daily liners?"),
    ("menstrual_kit", r"kits? (?:de )?(?:higiene )?menstrual(?:es)?|(?:period|menstrual) kits?"),
    ("disposable_pad", r"toallas? (?:sanitarias?|higienicas?|femeninas?|menstrual(?:es)?)|(?:sanitary|feminine|menstrual|period) pads?"),
)
QUANTITY = re.compile(r"\b([1-9][0-9]{0,3})\s*(?:unidades|und|uds|units?|count|pieces?|piezas|pcs|ct|unid)\b")
STOCK = {"InStock": "in_stock", "OutOfStock": "out_of_stock", "SoldOut": "out_of_stock"}


def category(name):
    words = normalized(re.sub(r"[-_/]+", " ", name))
    if re.search(r"\bincontin(?:encia|ence)\b|\btena lady\b", words):
        return None
    for value, pattern in PRODUCTS:
        if re.search(r"\b(?:" + pattern + r")\b", words):
            return value
    return None


def label(value, limit=200):
    return " ".join(value.split())[:limit] or None if isinstance(value, str) else None


def name_of(value):
    return label(value.get("name") if isinstance(value, dict) else value)


def post_address(value):
    return value if is_type(value, "PostalAddress") else {}


def country_code(value):
    if isinstance(value, dict):
        value = value.get("identifier") or value.get("name")
    names = {normalized(name): code for code, info in COUNTRY_INFO.items() for name in (code, *info[:2])}
    return names.get(normalized(value)) if isinstance(value, str) else None


def country_basis(country, url, address, currency=None):
    host = urlsplit(url).hostname
    explicit = country_code(address.get("addressCountry"))
    suffix = host.rsplit(".", 1)[-1].upper()
    observed_currency = next((code for code, unit in LOCAL_CURRENCY.items() if currency == unit), None)
    signals = {"publisher_address": explicit, "country_domain": suffix if suffix in COUNTRY_INFO else None,
               "local_currency": observed_currency}
    distinct = {value for value in signals.values() if value}
    if distinct != {country}:
        raise ValueError("country_unverified_or_conflicting")
    return next(name for name, value in signals.items() if value)


class ProductMetadata(HTMLParser):
    """Read only standard public factual metadata. Exclude description and image fields."""
    FIELDS = {"og:type", "og:site_name", "og:title", "product:price:amount", "product:price:currency",
              "product:availability", "og:price:currency"}

    def __init__(self):
        super().__init__()
        self.meta = {}
        self.shopify = []
        self.product_script = None
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.anchor = (attrs.get("href"), [])
        if tag == "script":
            self.product_script = [] if (
                attrs.get("type") == "application/json"
                and (attrs.get("id") or "").lower().startswith(("productjson-", "product-json"))
            ) else None
        if tag != "meta":
            return
        property_ = attrs.get("property") or attrs.get("name")
        if property_ in self.FIELDS and attrs.get("content"):
            self.meta.setdefault(property_, attrs["content"])

    def handle_data(self, data):
        if self.anchor and len(self.anchor[1]) < 12:
            self.anchor[1].append(data[:200])
        if self.product_script is not None:
            self.product_script.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            if len(self.links) < 1000:
                self.links.append(self.anchor)
            self.anchor = None
        if tag == "script" and self.product_script is not None:
            try:
                value = json.loads("".join(self.product_script))
                if isinstance(value, dict):
                    self.shopify.append(value)
            except (ValueError, RecursionError):
                pass
            self.product_script = None


def markup(html, *types):
    parser = StructuredMarkup(*types)
    parser.feed(html)
    parser.close()
    return parser.records


def product_records(html):
    meta = ProductMetadata()
    meta.feed(html)
    candidates_ = [record for record in markup(html, "Product")
                   if category(label(record.get("name")) or "")]
    if len(candidates_) > 1:
        raise ValueError("ambiguous_product")
    if candidates_:
        return candidates_[0], meta.meta.get("og:site_name")
    if meta.meta.get("og:type", "").lower() in {"product", "og:product"} and category(meta.meta.get("og:title", "")):
        return {
            "name": meta.meta["og:title"],
            "offers": {
                "@type": "Offer",
                "price": meta.meta.get("product:price:amount"),
                "priceCurrency": meta.meta.get("product:price:currency"),
                "availability": meta.meta.get("product:availability"),
            },
        }, meta.meta.get("og:site_name")
    raise ValueError("no_structured_menstrual_product")


def pack_count(product, name):
    explicit = product.get("numberOfItems")
    if type(explicit) is int and 1 <= explicit <= 1000:
        return explicit
    matches = {int(match) for match in QUANTITY.findall(normalized(name))}
    return next(iter(matches)) if len(matches) == 1 and next(iter(matches)) <= 1000 else None


def product_facts(html, source, url, observed, *, override=None, variant_id=None, orderable=None):
    product, website_name = override or product_records(html)
    title = label(product.get("name"))
    product_category = category(title or "")
    offer = product.get("offers")
    if isinstance(offer, list) and len(offer) == 1:
        offer = offer[0]
    if not is_type(offer, "Offer") or any(offer.get(k) for k in ("eligibleCustomerType", "eligibleQuantity", "priceSpecification")):
        raise ValueError("ambiguous_or_conditional_offer")
    for published_url in (offer.get("url"), product.get("url")):
        if published_url and (not isinstance(published_url, str) or urljoin(url, published_url) != url):
            raise ValueError("offer_url_mismatch")
    currency = offer.get("priceCurrency")
    if currency not in COUNTRY_CURRENCIES[source.country_code]:
        raise ValueError("currency_unverified")
    price = str(offer.get("price", ""))
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,4})?", price) or Decimal(price) <= 0:
        raise ValueError("price_unverified")

    seller = offer.get("seller")
    seller = seller if isinstance(seller, dict) else {}
    organizations = markup(html, "Organization", "Store", "Pharmacy", "Supermarket")
    organization = organizations[0] if len(organizations) == 1 else {}
    address = post_address(seller.get("address") or organization.get("address"))
    basis = country_basis(source.country_code, url, address, currency)
    retailer_name = name_of(seller) or name_of(organization) or label(website_name) or source.name
    available = str(offer.get("availability") or "").rsplit("/", 1)[-1]
    stock = STOCK.get(available, {"in stock": "in_stock", "out of stock": "out_of_stock"}.get(available.lower(), "unknown"))
    barcodes = set()
    for field in ("gtin14", "gtin13", "gtin12", "gtin8", "gtin"):
        if value := label(product.get(field), 20):
            try:
                barcodes.add(gtin14(value))
            except ValueError:
                continue
    variant = label(product.get("model")) or label(product.get("size")) or label(product.get("color"))
    raw = dict.fromkeys(REQUIRED, "")
    raw.update(
        source_id=source.id, dataset_scope="preview",
        external_id=key("source-url", url) if variant_id is None else key("source-variant-url", url, variant_id),
        product_name_es=title, brand=name_of(product.get("brand")) or "",
        manufacturer=name_of(product.get("manufacturer")) or "",
        category=product_category, variant_label=variant or "", pack_quantity=str(pack_count(product, title) or ""),
        unit_kind=CATEGORY_DETAILS[product_category][1],
        gtin=next(iter(barcodes)) if len(barcodes) == 1 else "",
        retailer=retailer_name, retailer_website=source.homepage,
        channel="online", country_code=source.country_code, source_url=url, coverage_scope="online",
        currency=currency, price_amount=price, price_type="regular", observed_at=observed.isoformat(),
        availability=stock, availability_observed_at=observed.isoformat() if stock != "unknown" else "",
        access_type="retail",
    )
    decoded = decode_row(raw, source.id, "preview", None)
    return decoded, raw, {
        "sku": label(product.get("sku"), 100), "country_evidence": basis,
        "published_orderable": orderable if type(orderable) is bool else None,
        "publisher_name": retailer_name,
        "physical_seller": any(is_type(seller, kind) for kind in ("Store", "Pharmacy", "Supermarket", "LocalBusiness")),
        "published_address": {key_: label(address.get(key_)) for key_ in ("streetAddress", "addressLocality", "addressRegion", "postalCode")},
        "publisher_osm_refs": osm_references(seller.get("sameAs") or organization.get("sameAs")),
    }


def extract_products(html, source, url, observed):
    meta = ProductMetadata()
    meta.feed(html)
    handle = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    matching = [item for item in meta.shopify if item.get("handle") == handle]
    if not matching:
        group = grouped_product_facts(html, source, url, observed)
        return group or [product_facts(html, source, url, observed)]
    if len(matching) != 1 or meta.meta.get("og:type") != "product":
        raise ValueError("ambiguous_shopify_product")
    parent = matching[0]
    title = label(parent.get("title"))
    currency = meta.meta.get("og:price:currency") or meta.meta.get("product:price:currency")
    variants = parent.get("variants")
    if not title or not category(title) or not isinstance(variants, list) or not 1 <= len(variants) <= 30:
        raise ValueError("invalid_shopify_product")
    rows = []
    seen = set()
    for variant in variants:
        if not isinstance(variant, dict):
            continue
        id_, price = variant.get("id"), variant.get("price")
        if type(id_) is not int or id_ <= 0 or id_ in seen or type(price) is not int or price <= 0:
            continue
        seen.add(id_)
        variant_title = label(variant.get("public_title") or variant.get("title"))
        product = {
            "@type": "Product", "name": title, "brand": parent.get("vendor"),
            "model": None if variant_title == "Default Title" else variant_title,
            "sku": variant.get("sku"), "gtin": variant.get("barcode"),
            "offers": {"@type": "Offer", "price": str(Decimal(price) / 100), "priceCurrency": currency},
        }
        rows.append(product_facts(html, source, url, observed,
            override=(product, meta.meta.get("og:site_name")), variant_id=id_, orderable=variant.get("available")))
    if not rows:
        raise ValueError("no_valid_shopify_variants")
    return rows


def grouped_product_facts(html, source, url, observed):
    groups = [group for group in markup(html, "ProductGroup") if group.get("url") == url]
    if len(groups) != 1:
        return []
    group = groups[0]
    title, variants = label(group.get("name")), group.get("hasVariant")
    if not title or not category(title) or not isinstance(variants, list) or not 1 <= len(variants) <= 50:
        return []
    meta = ProductMetadata()
    meta.feed(html)
    base = urlsplit(url)
    seen, rows = set(), []
    for variant in variants:
        if not is_type(variant, "Product"):
            continue
        offer = variant.get("offers")
        if not is_type(offer, "Offer") or not isinstance(offer.get("url"), str):
            continue
        try:
            selected = urlsplit(urljoin(url, offer["url"]))
            parameters = parse_qsl(selected.query, max_num_fields=4)
        except ValueError:
            continue
        if (selected.scheme, selected.netloc, selected.path) != (base.scheme, base.netloc, base.path):
            continue
        if len(parameters) != 1 or parameters[0][0] != "variant" or not re.fullmatch(r"[1-9][0-9]{0,19}", parameters[0][1]):
            continue
        id_ = parameters[0][1]
        if id_ in seen:
            continue
        model = label(variant.get("name"))
        if model and model.startswith(title + " - "):
            model = model[len(title) + 3:]
        facts = {**variant, "name": title, "brand": variant.get("brand") or group.get("brand"),
                 "model": model if model != title else None, "url": url, "offers": {**offer, "url": url}}
        status = str(offer.get("availability")).rsplit("/", 1)[-1]
        try:
            rows.append(product_facts(html, source, url, observed, override=(facts, meta.meta.get("og:site_name")),
                                      variant_id=int(id_), orderable=True if status == "InStock" else
                                      False if status in ("OutOfStock", "SoldOut") else None))
            seen.add(id_)
        except ValueError:
            continue
    return rows


def catalogue_records(html, source, url, observed, normalize_url):
    """Yield explicit same-origin catalogue offers with their canonical product URLs."""
    records = list(markup(html, "Product"))
    for item_list in markup(html, "ItemList"):
        elements = item_list.get("itemListElement")
        if isinstance(elements, list):
            for item in elements[:100]:
                if is_type(item, "ListItem"):
                    product = item.get("item")
                    if is_type(product, "Product"):
                        records.append({**product, "url": product.get("url") or item.get("url")})
                elif is_type(item, "Product"):
                    records.append(item)
    meta = ProductMetadata()
    meta.feed(html)
    seen = set()
    for product in records[:100]:
        if not category(label(product.get("name")) or ""):
            continue
        offer = product.get("offers")
        offer = offer[0] if isinstance(offer, list) and len(offer) == 1 else offer
        if not isinstance(offer, dict):
            continue
        published = product.get("url") or offer.get("url")
        if not isinstance(published, str):
            continue
        try:
            candidate = normalize_url(urljoin(url, published))
            if candidate in seen or urlsplit(candidate).netloc != urlsplit(url).netloc:
                continue
            if any(normalize_url(urljoin(url, value)) != candidate for value in
                   (product.get("url"), offer.get("url")) if value):
                continue
            evidence = {**product, "url": candidate, "offers": {**offer, "url": candidate}}
            facts = product_facts(html, source, candidate, observed,
                                  override=(evidence, meta.meta.get("og:site_name")))
        except (ValueError, TypeError):
            continue
        seen.add(candidate)
        yield candidate, [facts]


def catalogue_links(html, url, normalize_url):
    reader = ProductMetadata()
    reader.feed(html)
    found = {}
    origin = urlsplit(url).netloc
    for href, text in reader.links:
        if not href or len(href) > 1000:
            continue
        try:
            candidate = normalize_url(urljoin(url, href))
        except ValueError:
            continue
        path = urlsplit(candidate).path
        title = label(" ".join(text))
        if (candidate != url and urlsplit(candidate).netloc == origin
            and ("/product" in path or path.rstrip("/").endswith("/p"))
            and category((title or "") + " " + path)):
            found.setdefault(candidate, title)
            if len(found) >= 30:
                break
    return found


def osm_references(value):
    values = value if isinstance(value, list) else [value]
    refs = []
    for candidate in values[:8]:
        if isinstance(candidate, str):
            match = re.fullmatch(r"https://(?:www\.)?openstreetmap\.org/(node|way|relation)/([0-9]{1,18})/?", candidate)
            if match:
                refs.append((match[1], int(match[2])))
    return refs


def program_date(value):
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return date if date.tzinfo else date.replace(tzinfo=UTC)
    except (AttributeError, ValueError):
        return None


def community_facts(html, source, url, observed):
    records = markup(html, "Event", "Service", "NGO", "Organization")
    programs = [item for item in records if is_type(item, "Service") or is_type(item, "Event")]
    if len(programs) != 1:
        raise ValueError("community_program_unverified")
    program = programs[0]
    title = label(program.get("name"))
    if not title or not re.search(r"menstru|period (?:poverty|product)|toallas? sanitarias?", normalized(title)):
        raise ValueError("community_program_unverified")
    provider = program.get("provider") or program.get("organizer")
    if not isinstance(provider, dict) or not name_of(provider):
        raise ValueError("community_organization_unverified")
    location = program.get("location")
    address = post_address(location.get("address") if isinstance(location, dict) else None)
    country_basis(source.country_code, url, address or post_address(provider.get("address")))
    town = label(address.get("addressLocality"))
    local = candidates(source.country_code, town, exact=True) if town else []
    contact = provider.get("url")
    if not isinstance(contact, str) or not re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9_./~%-]*)?", contact):
        contact = None
    start, end = program_date(program.get("startDate")), program_date(program.get("endDate"))
    if start and end and start > end:
        raise ValueError("community_dates_invalid")
    return {
        "name": title, "organization": name_of(provider), "country": source.country_code,
        "locality_id": local[0].id if len(local) == 1 else None,
        "source_url": url, "contact_url": contact, "access_type": "unknown",
        "starts_at": start, "ends_at": end, "status": "pending",
        "details": {
            "eligibility": label(program.get("eligibleCustomerType")),
            "products": [kind] if (kind := category(title)) else [],
            "site": label(location.get("name")) if isinstance(location, dict) else None,
            "published_locality": town,
            "historical": bool(end and end < observed),
            "observed_at": observed.isoformat(),
        },
    }
