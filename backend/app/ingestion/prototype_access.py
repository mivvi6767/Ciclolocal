"""Public-page eligibility for the prototype collector."""

import ipaddress
import re
import socket
from contextlib import closing
from dataclasses import dataclass, field
from html.parser import HTMLParser
from time import monotonic, sleep
from urllib.parse import urljoin, urlsplit

import httpx
from protego import Protego

from app.catalogue.normalize import normalized
from app.ingestion.firecrawl import FetchError, approved_url

BOT = "CicloLocalPrototype"
USER_AGENT = "CicloLocalPrototype/1.0 (+CicloLocal public product research)"
AGENTS = (BOT, "FirecrawlAgent", "Firecrawl", "*")
TERMS_LINK = re.compile(r"terminos|terms|conditions-of-use|condiciones (?:de uso|generales)|aviso legal|legal notice")
BOT_TERMS = re.compile(
    r"(?:(?:no|not|prohib\w*|restrict\w*|without permiso|without permission|sin autorizacion)"
    r".{0,105}(?:scrap(?:e|ing)|crawl(?:er|ing)?|robots?|automatiz\w*|automated|extraccion de datos))|"
    r"(?:(?:scrap(?:e|ing)|crawl(?:er|ing)?|robots?|automatiz\w*|automated|extraccion de datos)"
    r".{0,75}(?:prohib\w*|forbidden|not permitted|requiere autorizacion))"
)
REUSE_TERMS = re.compile(
    r"(?:solo para uso personal|for personal use only|uso exclusivamente personal|"
    r"reproduction (?:is )?prohibited|reproduccion prohibida|prohib\w* (?:la )?(?:reproduccion|redistribucion)|"
    r"no (?:puede|podra|se permite) (?:reproducir|redistribuir)|"
    r"(?:may not|must not|do not|cannot) (?:reproduce|redistribute))"
)
ACCESS_CHALLENGE = re.compile(r"(?:<title>\s*(?:just a moment|access denied|attention required)|cf-challenge-running)", re.I)


class PolicyLinks(HTMLParser):
    def __init__(self, origin):
        super().__init__()
        self.origin = origin
        self.links = set()
        self.current = ""
        self.parts = []
        self.hidden = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden = tag
        if tag == "a":
            self.current = dict(attrs).get("href") or ""
            self.parts = []

    def handle_data(self, text):
        if not self.hidden:
            self.text.append(text)
            if self.current:
                self.parts.append(text)

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None
        if tag != "a" or not self.current:
            return
        raw = urljoin(self.origin + "/", self.current)
        if TERMS_LINK.search(normalized(" ".join([urlsplit(raw).path, *self.parts]))):
            try:
                url = approved_url(raw)
                if urlsplit(url).hostname == urlsplit(self.origin).hostname:
                    self.links.add(url)
            except ValueError:
                pass
        self.current = ""


def public_read(client, url, *, method="GET", limit=1_400_000):
    """Pin DNS, retain TLS hostname verification, and never follow an external redirect."""
    parts = urlsplit(url)
    host = parts.hostname
    if not host or parts.scheme != "https" or parts.netloc != host:
        raise FetchError("unsafe_origin")
    for _ in range(3):
        try:
            addresses = sorted({ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)},
                               key=lambda item: (item.version, int(item)))
            if not addresses or any(not item.is_global for item in addresses):
                raise FetchError("non_public_origin")
            request = client.build_request(
                method, httpx.URL(url).copy_with(host=str(addresses[0])),
                headers={"Host": host, "User-Agent": USER_AGENT},
                extensions={"sni_hostname": host},
            )
            with closing(client.send(request, stream=True, follow_redirects=False)) as response:
                if response.is_redirect:
                    if method == "HEAD":
                        raise FetchError("origin_redirect")
                    next_ = urljoin(url, response.headers.get("location", ""))
                    if next_ == url or urlsplit(next_).netloc != host or urlsplit(next_).scheme != "https":
                        raise FetchError("origin_redirect")
                    url = approved_url(next_)
                    continue
                content = bytearray()
                if response.status_code == 200 and method == "GET":
                    for chunk in response.iter_bytes(16384):
                        content.extend(chunk)
                        if len(content) > limit:
                            raise FetchError("origin_response_too_large")
                data = bytes(content).decode("utf-8", errors="replace")
                if ACCESS_CHALLENGE.search(data[:30000]):
                    raise FetchError("access_challenge")
                return response.status_code, data
        except (httpx.HTTPError, OSError, ValueError):
            raise FetchError("origin_unavailable") from None
    raise FetchError("origin_redirect")


@dataclass
class SitePolicy:
    robots_url: str
    rules: Protego | None = None
    terms_urls: list[str] = field(default_factory=list)
    reason: str | None = None
    reuse: str = "unreviewed"
    delay: float = 1
    last_request: float = 0

    def allowed(self, url):
        return self.rules is not None and all(self.rules.can_fetch(url, agent) for agent in AGENTS)

    def evidence(self):
        return {"robots_url": self.robots_url, "terms_urls": self.terms_urls, "basis": "public_crawl_directives"}

    def pause(self):
        sleep(max(0, self.delay - (monotonic() - self.last_request)))
        self.last_request = monotonic()


def inspect_site(client, url, read=public_read):
    parts = urlsplit(url)
    origin = "https://" + parts.hostname
    policy = SitePolicy(origin + "/robots.txt")
    try:
        status, data = read(client, policy.robots_url, limit=512_000)
        if status != 200 or not re.search(r"(?im)^\s*user-agent\s*:", data):
            policy.reason = "robots_unverified"
            return policy
        policy.rules = Protego.parse(data)
        directives = [policy.rules.request_rate(agent) for agent in AGENTS]
        delays = [float(policy.rules.crawl_delay(agent) or 0) for agent in AGENTS]
        policy.delay = max(1, *delays, *[rate.seconds / rate.requests for rate in directives if rate and rate.requests])
        if policy.delay > 20 or any(policy.rules.visit_time(agent) for agent in AGENTS):
            policy.reason = "restrictive_crawl_schedule"
            return policy
        if not policy.allowed(origin + "/"):
            policy.reason = "policy_home_unavailable"
            return policy
        policy.last_request = monotonic()
        policy.pause()
        status, homepage = read(client, origin + "/")
        if status != 200:
            policy.reason = "policy_home_unavailable"
            return policy
        parser = PolicyLinks(origin)
        parser.feed(homepage)
        policy.terms_urls = sorted(parser.links)
        if len(policy.terms_urls) > 3:
            policy.reason = "terms_require_review"
            return policy
        for terms_url in policy.terms_urls:
            if not policy.allowed(terms_url):
                policy.reason = "terms_unavailable"
                return policy
            policy.pause()
            status, terms = read(client, terms_url)
            if status != 200:
                policy.reason = "terms_unavailable"
                return policy
            page = PolicyLinks(origin)
            page.feed(terms)
            plain = normalized(" ".join(page.text))
            if BOT_TERMS.search(plain):
                policy.reason = "terms_restrict_collection"
                policy.reuse = "restricted"
                return policy
            if REUSE_TERMS.search(plain):
                policy.reason = "terms_restrict_reuse"
                policy.reuse = "restricted"
                return policy
    except FetchError as error:
        policy.reason = str(error)
    return policy


def eligible_page(client, url, policy, *, read=public_read):
    if policy.reason:
        raise FetchError(policy.reason)
    if not policy.allowed(url):
        raise FetchError("robots_disallowed")
    policy.pause()
    status, _ = read(client, url, method="HEAD")
    if status != 200:
        raise FetchError("origin_access_restricted" if status in (401, 403, 429) else "origin_unavailable")
    # Firecrawl receives only that exact URL after the separate host and access checks.
    policy.pause()
