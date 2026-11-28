"""Fetch approved product pages and extract explicit JSON-LD values."""

import ipaddress
import json
import re
import socket
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from time import monotonic
from urllib.parse import urlsplit

import httpx

from app.catalogue.csv_rows import REQUIRED, decode_row
from app.catalogue.normalize import CATEGORY_DETAILS, gtin14, key

ENDPOINT = "https://api.firecrawl.dev/v2/scrape"
MAX_RESPONSE = 2_000_000


class FetchError(Exception):
    def __init__(self, code: str, *, retry: bool = False, wait: float = 0):
        super().__init__(code)
        self.retry = retry
        self.wait = wait


def approved_url(value: str) -> str:
    parts = urlsplit(value)
    host = parts.hostname
    if (
        len(value) > 1000
        or not host
        or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,63}", host)
        or host.endswith((".local", ".test", ".example", ".invalid", ".internal", ".onion", ".localhost"))
        or not parts.path
        or parts.path == "/"
        or parts.query
        or parts.fragment
        or any(part in ("", ".", "..") for part in parts.path[1:].rstrip("/").split("/"))
        or not re.fullmatch(r"/[A-Za-z0-9_./~%-]+", parts.path)
        or re.search(r"%(00|2[ef]|5c|25)", parts.path, re.IGNORECASE)
        or value != f"https://{host}{parts.path}"
    ):
        raise ValueError("Use an exact public HTTPS product URL without credentials, query or fragment")
    return value


def check_origin(client: httpx.Client, url: str) -> None:
    host = urlsplit(url).hostname
    try:
        addresses = sorted({item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})
        if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
            raise FetchError("non_public_origin")
        request = client.build_request(
            "HEAD",
            httpx.URL(url).copy_with(host=addresses[0]),
            headers={"Host": host},
            extensions={"sni_hostname": host},
        )
        with client.send(request, stream=True, follow_redirects=False) as result:
            if 300 <= result.status_code < 400:
                raise FetchError("origin_redirect")
            if result.status_code != 200:
                raise FetchError("origin_unavailable")
    except (OSError, httpx.HTTPError, ValueError):
        raise FetchError("origin_unavailable") from None


@dataclass(frozen=True)
class ScrapedPage:
    html: str
    credits: int | None


def scrape(
    client: httpx.Client, secret: str, url: str, allowed: set[str], *, deadline=float("inf")
) -> ScrapedPage:
    if approved_url(url) not in allowed:
        raise FetchError("url_not_approved")
    try:
        with client.stream(
            "POST",
            ENDPOINT,
            headers={"Authorization": f"Bearer {secret}"},
            json={"url": url, "formats": ["rawHtml"], "timeout": 15000, "maxAge": 0, "storeInCache": False},
            follow_redirects=False,
        ) as response:
            if response.status_code == 429:
                delay = response.headers.get("Retry-After", "")
                wait = min(int(delay), 15) if delay.isascii() and delay.isdigit() and len(delay) <= 6 else 0
                raise FetchError("rate_limited", retry=True, wait=wait)
            if response.status_code >= 500:
                raise FetchError("provider_unavailable", retry=True)
            if response.status_code != 200:
                raise FetchError("provider_rejected")
            body = bytearray()
            for chunk in response.iter_bytes(chunk_size=8192):
                if monotonic() >= deadline:
                    raise FetchError("deadline")
                body.extend(chunk)
                if len(body) > MAX_RESPONSE:
                    raise FetchError("provider_response_too_large")
        payload = json.loads(body)
        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise FetchError("provider_rejected")
        data = payload.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("metadata"), dict):
            raise FetchError("invalid_provider_response")
        metadata = data["metadata"]
        recorded = [metadata.get(name) for name in ("sourceURL", "url") if metadata.get(name)]
        if not recorded or any(value != url for value in recorded):
            raise FetchError("provider_redirect")
        if metadata.get("statusCode") != 200 or metadata.get("error"):
            raise FetchError("source_unavailable")
        html = data.get("rawHtml")
        if not isinstance(html, str) or not html:
            raise FetchError("source_empty")
        credits = metadata.get("creditsUsed", payload.get("creditsUsed"))
        return ScrapedPage(html, credits if type(credits) is int and 0 <= credits <= 1_000_000 else None)
    except (httpx.TimeoutException, httpx.NetworkError):
        raise FetchError("provider_timeout", retry=True) from None
    except httpx.HTTPError:
        raise FetchError("provider_unavailable") from None
    except (ValueError, RecursionError):
        raise FetchError("invalid_provider_response") from None


class ProductMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.products: list[dict] = []
        self.reading = False

    def handle_starttag(self, tag, attributes):
        self.reading = (
            tag == "script" and (dict(attributes).get("type") or "").lower() == "application/ld+json"
        )

    def handle_data(self, data):
        if self.reading:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag != "script" or not self.reading:
            return
        self.reading = False
        text = "".join(self.parts).strip()
        self.parts.clear()
        try:
            data = json.loads(text, parse_float=Decimal)
        except (ValueError, RecursionError):
            return
        candidates = data if isinstance(data, list) else [data]
        if isinstance(data, dict) and isinstance(data.get("@graph"), list):
            candidates = [*candidates, *data["@graph"]]
        for item in candidates:
            if is_type(item, "Product"):
                self.products.append(item)


def is_type(value, target):
    if not isinstance(value, dict):
        return False
    types = value.get("@type")
    return target in types if isinstance(types, list) else types == target


def raw_offer(html: str, source, page, url: str, observed_at: datetime) -> dict:
    parser = ProductMarkup()
    parser.feed(html)
    parser.close()
    if len(parser.products) != 1:
        raise ValueError("ambiguous_product")
    product = parser.products[0]
    offer = product.get("offers")
    if isinstance(offer, list) and len(offer) == 1:
        offer = offer[0]
    if not is_type(offer, "Offer") or not isinstance(product.get("name"), str) or not product["name"].strip():
        raise ValueError("ambiguous_offer")
    if any(offer.get(name) for name in ("eligibleCustomerType", "eligibleQuantity", "priceSpecification")):
        raise ValueError("conditional_offer_requires_review")
    currency = offer.get("priceCurrency")
    if currency not in page.currencies:
        raise ValueError("currency_requires_review")
    price = str(offer.get("price", ""))
    if not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,4})?", price) or Decimal(price) <= 0:
        raise ValueError("invalid_structured_price")
    if not page.matches(product["name"]):
        raise ValueError("unexpected_product")
    detail = product.get("brand")
    brand = detail.get("name") if isinstance(detail, dict) else detail
    gtins = [product.get(field) for field in ("gtin14", "gtin13", "gtin12", "gtin8", "gtin")]
    try:
        gtins = {gtin14(str(item)) for item in gtins if item is not None}
    except ValueError:
        raise ValueError("invalid_gtin") from None
    if len(gtins) > 1:
        raise ValueError("conflicting_gtin")
    # Deliberately leave web stock and accessory charges unknown. The retailer's
    # offer can never indicate the status of an independently selected branch.
    raw = dict.fromkeys(REQUIRED, "")
    raw.update(
        source_id=source.id,
        dataset_scope="live",
        external_id=key("source-url", url),
        product_name_es=page.reviewed_name or product["name"].strip(),
        brand=brand if isinstance(brand, str) else "",
        category=page.category,
        variant_label=page.variant_label or "",
        pack_quantity=str(page.pack_quantity or ""),
        unit_kind=CATEGORY_DETAILS[page.category][1],
        gtin=next(iter(gtins), ""),
        retailer=source.name,
        retailer_website=source.homepage or "",
        channel="online",
        country_code=source.country_code,
        source_url=url,
        coverage_scope="online",
        currency=currency,
        price_amount=price,
        price_type="regular",
        observed_at=observed_at.isoformat(),
        availability="unknown",
        access_type="retail",
    )
    return raw


def normalized_offer(response, source, page, observed_at):
    raw = raw_offer(response.html, source, page, page.url, observed_at)
    try:
        return decode_row(raw, source.id, "live", None), raw
    except ValueError:
        raise ValueError("invalid_normalized_offer") from None
