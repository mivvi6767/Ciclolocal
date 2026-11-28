import gzip
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
from typing import Literal, Protocol

from app.catalogue.normalize import normalized
from app.schemas import (
    AccessArea,
    BudgetCurrency,
    BudgetEstimate,
    BudgetInput,
    CentralCountry,
    DisplayPrice,
    PublicLocality,
    RegionID,
    SearchCoverage,
)

REFERENCE = Path(__file__).resolve().parents[3] / "data" / "reference"
DEMO_LOCALITIES: dict[RegionID, str] = {
    "sample-santa-cruz": "3621607",
    "sample-nicoya": "3622716",
    "sample-liberia": "3623076",
    "sample-tamarindo": "6619864",
}


@dataclass(frozen=True)
class Place:
    id: str
    name: str
    division: str
    latitude: float | None
    longitude: float | None
    population: int
    aliases: tuple[str, ...]

    def public(self, country: CentralCountry) -> PublicLocality:
        return PublicLocality(id=self.id, name=self.name, division=self.division, country=country)


@lru_cache(maxsize=1)
def gazetteer() -> dict[str, dict[str, Place]]:
    with gzip.open(REFERENCE / "central-america-localities.json.gz", "rt", encoding="utf-8") as file:
        data = json.load(file)
    return {
        country: {
            row[0]: Place(*row[:6], tuple(dict.fromkeys(normalized(name) for name in [row[1], *row[6]])))
            for row in rows
        }
        for country, rows in data.items()
    }


def candidates(country: CentralCountry, query: str, *, exact: bool = False) -> list[Place]:
    name, _, division = query.partition(",")
    name, division = normalized(name), normalized(division)
    if not name:
        return []
    results = []
    for place in gazetteer()[country].values():
        if division and division not in normalized(place.division):
            continue
        if name in place.aliases:
            rank = 0
        elif not exact and any(value.startswith(name) for value in place.aliases):
            rank = 1
        elif not exact and (len(name) >= 3 and any(name in value for value in place.aliases)):
            rank = 2
        else:
            continue
        results.append((rank, -place.population, normalized(place.name), place.id, place))
    return [place for *_, place in sorted(results)]


def distance(latitude: float, longitude: float, place: Place) -> float | None:
    if place.latitude is None or place.longitude is None:
        return None
    lat1, lat2 = radians(latitude), radians(place.latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(place.longitude - longitude)
    position = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 6371.0088 * 2 * asin(min(1, sqrt(position)))


Resolution = Literal["resolved", "unverified", "ambiguous"]


class LocationProvider(Protocol):
    def autocomplete(self, country: CentralCountry, query: str) -> list[PublicLocality]: ...

    def resolve(
        self, country: CentralCountry, locality_id: str | None, query: str | None
    ) -> tuple[Resolution, Place | None]: ...

    def reverse(
        self, country: CentralCountry, latitude: float, longitude: float
    ) -> PublicLocality | None: ...


class LocalLocationProvider:
    def autocomplete(self, country: CentralCountry, query: str) -> list[PublicLocality]:
        return [place.public(country) for place in candidates(country, query)[:8]]

    def resolve(
        self, country: CentralCountry, locality_id: str | None, query: str | None
    ) -> tuple[Resolution, Place | None]:
        if locality_id:
            place = gazetteer()[country].get(locality_id)
            return ("resolved", place) if place else ("unverified", None)
        matches = candidates(country, query or "", exact=True)
        if len(matches) == 1:
            return "resolved", matches[0]
        return ("ambiguous" if matches else "unverified"), None

    def reverse(self, country: CentralCountry, latitude: float, longitude: float) -> PublicLocality | None:
        closest, nearest = 15.0, None
        for place in gazetteer()[country].values():
            if place.latitude is None or abs(place.latitude - latitude) > 0.14:
                continue
            kilometers = distance(latitude, longitude, place)
            if kilometers is not None and kilometers < closest:
                closest, nearest = kilometers, place
        return nearest.public(country) if nearest else None


def location_provider(name: Literal["local"]) -> LocationProvider:
    return {"local": LocalLocationProvider}[name]()


def resolve(area: AccessArea | None, provider: LocationProvider, *, sample: bool = True) -> SearchCoverage | None:
    if area is None:
        return None
    result = SearchCoverage(country=area.country, radius_km=area.radius_km, status="country")
    if not area.locality_id and not (area.query and area.query.strip()):
        return result.model_copy(
            update={"sample_regions": list(DEMO_LOCALITIES) if sample and area.country == "CR" else []}
        )

    status, place = provider.resolve(area.country, area.locality_id, area.query)
    if not place:
        return result.model_copy(update={"status": status, "distance_available": False})

    if not sample:
        return result.model_copy(update={"status": status, "locality": place.public(area.country),
            "distance_available": place.latitude is not None and place.longitude is not None})

    demos = gazetteer()["CR"]
    nearby = []
    anchor = None
    for region, id_ in DEMO_LOCALITIES.items():
        if area.country == "CR" and place.id == id_:
            nearby.append((0.0, region))
            anchor = region
        elif area.radius_km and place.latitude is not None and place.longitude is not None:
            kilometers = distance(place.latitude, place.longitude, demos[id_])
            if kilometers is not None and kilometers <= area.radius_km:
                nearby.append((kilometers, region))
    return SearchCoverage(
        country=area.country,
        locality=place.public(area.country),
        radius_km=area.radius_km,
        distance_available=place.latitude is not None and place.longitude is not None,
        status="resolved",
        sample_regions=[region for _, region in sorted(nearby)],
        anchor_region=anchor,
    )


def stored_area(coverage: SearchCoverage) -> AccessArea:
    return AccessArea(
        country=coverage.country,
        locality_id=coverage.locality.id if coverage.locality else None,
        radius_km=coverage.radius_km,
    )


@lru_cache(maxsize=1)
def rates() -> dict:
    try:
        return json.loads((REFERENCE / "budget-rates.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def display_price(currency: BudgetCurrency | None) -> DisplayPrice | None:
    if currency is None:
        return None
    if currency == "CRC":
        return DisplayPrice(currency=currency, rate_from_crc=Decimal("1"))
    snapshot = rates()
    try:
        base = Decimal(snapshot["usd_rates"]["CRC"])
        quote = Decimal(snapshot["usd_rates"][currency])
        if not base.is_finite() or not quote.is_finite() or min(base, quote) <= 0:
            raise ValueError("Invalid exchange rates")
        return DisplayPrice(
            currency=currency,
            rate_from_crc=quote / base,
            reference_date=snapshot["date"],
            source_url=snapshot["source_url"],
        )
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return DisplayPrice(currency=currency, rate_from_crc=None)


def estimate(budget: BudgetInput | None) -> BudgetEstimate | None:
    if budget is None:
        return None
    if budget.currency == "CRC" or budget.amount == 0:
        return BudgetEstimate(**budget.model_dump(), amount_crc=budget.amount)
    quote = display_price(budget.currency)
    if quote is None or quote.rate_from_crc is None:
        return None
    # Calculate the ceiling in the original direction to avoid rounding a reciprocal.
    usd_rates = rates()["usd_rates"]
    amount_crc = budget.amount * Decimal(usd_rates["CRC"]) / Decimal(usd_rates[budget.currency])
    return BudgetEstimate(
        **budget.model_dump(),
        amount_crc=amount_crc,
        reference_date=quote.reference_date,
        source_url=quote.source_url,
    )
