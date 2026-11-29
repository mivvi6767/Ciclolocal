"""Transient Places lookups. Application records use independently sourced locality IDs."""

from typing import Literal
from urllib.parse import quote
from uuid import UUID

import httpx
from pydantic import Field

from app.errors import ApiError
from app.schemas import CentralCountry, Contract, PublicLocality
from app.services.discovery import candidates

PLACE_API = "https://places.googleapis.com/v1"
TYPES = ["pharmacy", "supermarket", "convenience_store"]


class GoogleSearch(Contract):
    country: CentralCountry
    query: str = Field(min_length=3, max_length=100)
    session_token: UUID


class GoogleChoice(Contract):
    country: CentralCountry
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{8,255}$")
    session_token: UUID


class GoogleSuggestion(Contract):
    id: str
    label: str


class GoogleSuggestions(Contract):
    status: Literal["ready", "disabled", "unavailable"]
    reason: Literal["credentials", "quota", "timeout", "offline"] | None = None
    suggestions: list[GoogleSuggestion] = Field(default_factory=list)


class GoogleResolution(Contract):
    locality: PublicLocality | None = None


class NearbyRequest(Contract):
    country: CentralCountry
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_km: int = Field(ge=1, le=50)


class NearbyRetailer(Contract):
    id: str
    name: str
    directions_url: str
    availability: Literal["unknown"] = "unknown"
    retailer_location_id: str | None = None


class GooglePlaces:
    def __init__(self, key: str, http: httpx.AsyncClient):
        self.key = key
        self.http = http

    async def branch_place_ids(self, country: CentralCountry, query: str) -> list[str]:
        data = await self.request(
            "POST", "/places:searchText", "places.id,places.addressComponents",
            json={"textQuery": query, "regionCode": country.lower(), "pageSize": 5},
        )
        return [item["id"] for item in data.get("places", [])[:5]
                if isinstance(item.get("id"), str) and country_of(item.get("addressComponents", [])) == country]

    async def request(self, method, path, mask, **kwargs):
        response = await self.http.request(
            method,
            PLACE_API + path,
            headers={
                "X-Goog-Api-Key": self.key,
                "X-Goog-FieldMask": mask,
            },
            follow_redirects=False,
            **kwargs,
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Invalid Places response")
        return data

    async def autocomplete(self, body: GoogleSearch, locale):
        data = await self.request(
            "POST",
            "/places:autocomplete",
            "suggestions.placePrediction.placeId,suggestions.placePrediction.text.text",
            json={
                "input": body.query,
                "includedRegionCodes": [body.country.lower()],
                "includedPrimaryTypes": ["(cities)"],
                "languageCode": locale,
                "sessionToken": str(body.session_token),
            },
        )
        results = []
        for row in data.get("suggestions", [])[:5]:
            prediction = row.get("placePrediction", {})
            name = prediction.get("text", {}).get("text")
            id_ = prediction.get("placeId")
            if isinstance(name, str) and isinstance(id_, str):
                results.append(GoogleSuggestion(id=id_, label=name))
        return results

    async def resolve(self, body: GoogleChoice, locale):
        data = await self.request(
            "GET",
            "/places/" + quote(body.id, safe=""),
            "id,addressComponents",
            params={"sessionToken": str(body.session_token), "languageCode": locale},
        )
        components = data.get("addressComponents", [])
        if data.get("id") != body.id or country_of(components) != body.country:
            return None
        names = list(
            dict.fromkeys(
                item["longText"]
                for item in components
                if isinstance(item.get("longText"), str)
                and set(item.get("types", ())) & {"locality", "administrative_area_level_3", "postal_town"}
            )
        )
        matched = {place.id: place for name in names for place in candidates(body.country, name, exact=True)}
        return next(iter(matched.values())).public(body.country) if len(matched) == 1 else None

    async def nearby(self, body: NearbyRequest, locale):
        data = await self.request(
            "POST",
            "/places:searchNearby",
            "places.id,places.displayName.text,places.addressComponents",
            json={
                "includedTypes": TYPES,
                "maxResultCount": 8,
                "rankPreference": "DISTANCE",
                "languageCode": locale,
                "locationRestriction": {
                    "circle": {
                        "center": {"latitude": body.latitude, "longitude": body.longitude},
                        "radius": body.radius_km * 1000.0,
                    }
                },
            },
        )
        results = []
        for item in data.get("places", [])[:8]:
            name = item.get("displayName", {}).get("text")
            id_ = item.get("id")
            if (
                isinstance(name, str)
                and isinstance(id_, str)
                and country_of(item.get("addressComponents", [])) == body.country
            ):
                results.append(
                    NearbyRetailer(
                        id=id_,
                        name=name,
                        directions_url="https://www.google.com/maps/search/?api=1&query="
                        + quote(name, safe="")
                        + "&query_place_id="
                        + quote(id_, safe=""),
                    )
                )
        return results


def country_of(components):
    return next((item.get("shortText") for item in components if "country" in item.get("types", ())), None)


def places_for(request):
    state = request.app.state
    if state.places is None:
        return None
    if not state.places_limit.allow():
        raise ApiError("rate_limited", 429)
    return state.places
