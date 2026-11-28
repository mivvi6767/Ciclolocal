"""Resolve submitted public place names through a configurable Nominatim service."""

import asyncio
from datetime import timedelta
from typing import Literal, Protocol
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from sqlalchemy import delete, select, update

from app.catalogue.models import CollectorLease, OSMGeocodingCache
from app.catalogue.normalize import normalized
from app.models import utcnow
from app.osm import ATTRIBUTION, COPYRIGHT, position
from app.schemas import Contract, LocalitySearch, PublicLocality
from app.services.discovery import candidates, distance
from app.services.plans import digest, insert_record

LEASE = "osm-nominatim"
PUBLIC_HOST = "nominatim.openstreetmap.org"
LOCALITY_TYPES = {"city", "town", "village", "hamlet", "municipality", "suburb", "borough", "quarter", "neighbourhood"}


class SubmittedLocality(Contract):
    status: Literal["resolved", "unverified", "ambiguous"]
    locality: PublicLocality | None = None
    provider: Literal["local", "osm"]
    attribution: str | None = None
    attribution_url: str | None = None


class SubmittedLocationProvider(Protocol):
    async def resolve(self, db, query: LocalitySearch, language: str) -> PublicLocality | None: ...


def configured(settings):
    try:
        url = urlsplit(settings.osm_nominatim_url)
    except ValueError:
        return False
    if (
        settings.catalogue_scope != "live" or settings.location_provider != "osm"
        or not settings.osm_user_agent.strip() or not url.hostname
        or url.username or url.password or url.fragment or url.query
        or (url.hostname.rstrip(".") == PUBLIC_HOST and not settings.osm_allow_public_nominatim)
    ):
        return False
    return url.scheme == "https" or (
        settings.app_env != "production" and url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
    )


def public_query(query):
    query = " ".join(query.split())
    return (
        2 <= len(query) <= 80 and query.count(",") <= 1
        and all(c.isalpha() or c in " ,.-'’" for c in query)
        and not any(term in normalized(query).split() for term in (
            "address", "avenida", "avenue", "calle", "casa", "domicilio", "direccion", "house", "street",
        ))
    )


def canonical(result, country, submitted):
    matches = {}
    for item in result[:3]:
        if not isinstance(item, dict) or not isinstance(item.get("address"), dict):
            continue
        if item["address"].get("country_code") != country.lower() or item.get("addresstype") not in LOCALITY_TYPES:
            continue
        try:
            latitude, longitude = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not position(latitude, longitude) or not isinstance(item.get("name"), str):
            continue
        query = item["name"]
        _, comma, division = submitted.partition(",")
        if comma:
            query += "," + division
        close = sorted(
            (km, place.id, place)
            for place in candidates(country, query, exact=True)
            if (km := distance(latitude, longitude, place)) is not None and km <= 15
        )
        if close and (len(close) == 1 or close[1][0] - close[0][0] >= 2):
            place = close[0][2]
            matches[place.id] = place
    if len(matches) == 1:
        return next(iter(matches.values())).public(country)
    return None


class NominatimProvider:
    def __init__(self, url, client):
        self.url = url
        self.client = client

    async def resolve(self, db, query, language):
        if not public_query(query.query) or not candidates(query.country, query.query, exact=True):
            return None
        now = utcnow()
        lookup = ",".join(normalized(part) for part in query.query.split(","))
        id_ = digest(f"{query.country}|{language}|{lookup}")
        cached = db.scalar(select(OSMGeocodingCache).where(
            OSMGeocodingCache.id == id_, OSMGeocodingCache.expires_at > now,
        ))
        if cached is not None:
            return PublicLocality.model_validate(cached.result) if cached.result else None
        owner = str(uuid4())
        lease = insert_record(db, CollectorLease.__table__, {
            "id": LEASE, "owner": owner, "expires_at": now + timedelta(seconds=20),
        }).on_conflict_do_update(
            index_elements=["id"],
            set_={"owner": owner, "expires_at": now + timedelta(seconds=20)},
            where=CollectorLease.expires_at <= now,
        )
        acquired = db.scalar(lease.returning(CollectorLease.id)) == LEASE
        db.commit()
        if not acquired:
            return None

        cooldown = 1.25
        try:
            async with asyncio.timeout(7):
                response = await self.client.get(self.url, params={
                    "q": " ".join(query.query.split()), "countrycodes": query.country.lower(),
                    "format": "jsonv2", "addressdetails": 1, "limit": 3, "accept-language": language,
                })
                response.raise_for_status()
                result = response.json()
            if not isinstance(result, list):
                return None
            locality = canonical(result, query.country, query.query)
            values = {
                "id": id_,
                "result": locality.model_dump(mode="json") if locality else None,
                "expires_at": utcnow() + (timedelta(days=30) if locality else timedelta(hours=24)),
            }
            db.execute(delete(OSMGeocodingCache).where(OSMGeocodingCache.expires_at <= now))
            db.execute(insert_record(db, OSMGeocodingCache.__table__, values).on_conflict_do_update(
                index_elements=["id"],
                set_={"result": values["result"], "expires_at": values["expires_at"]},
            ))
            db.commit()
            return locality
        except httpx.HTTPStatusError as error:
            if error.response.status_code in {429, 503}:
                retry = error.response.headers.get("Retry-After", "")
                cooldown = min(3600, max(60, int(retry))) if retry.isdecimal() and len(retry) <= 6 else 60
            return None
        except (TimeoutError, ValueError, httpx.HTTPError):
            return None
        finally:
            db.execute(update(CollectorLease).where(
                CollectorLease.id == LEASE, CollectorLease.owner == owner,
            ).values(expires_at=utcnow() + timedelta(seconds=cooldown)))
            db.commit()


async def submitted_locality(request, db, payload, language):
    provider: SubmittedLocationProvider | None = request.app.state.osm_places
    if provider is not None:
        locality = await provider.resolve(db, payload, language)
        if locality:
            return SubmittedLocality(
                status="resolved", locality=locality, provider="osm",
                attribution=ATTRIBUTION, attribution_url=COPYRIGHT,
            )
    status, place = request.app.state.location_provider.resolve(payload.country, None, payload.query)
    return SubmittedLocality(
        status=status, locality=place.public(payload.country) if place else None, provider="local",
    )
