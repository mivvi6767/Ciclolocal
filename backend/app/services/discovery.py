import gzip
import json
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from app.catalogue.normalize import normalized
from app.schemas import (
    AccessArea,
    BudgetEstimate,
    BudgetInput,
    CentralCountry,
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
    latitude: float
    longitude: float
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


def suggest(country: CentralCountry, query: str) -> list[PublicLocality]:
    return [place.public(country) for place in candidates(country, query)[:8]]


def distance(left: Place, right: Place) -> float:
    lat1, lat2 = radians(left.latitude), radians(right.latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(right.longitude - left.longitude)
    position = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 6371.0088 * 2 * asin(min(1, sqrt(position)))


def resolve(area: AccessArea | None) -> SearchCoverage | None:
    if area is None:
        return None
    result = SearchCoverage(country=area.country, radius_km=area.radius_km, status="country")
    if area.locality_id:
        place = gazetteer()[area.country].get(area.locality_id)
        if not place:
            return result.model_copy(update={"status": "unverified"})
    elif area.query and area.query.strip():
        exact = candidates(area.country, area.query, exact=True)
        if len(exact) != 1:
            return result.model_copy(update={"status": "ambiguous" if exact else "unverified"})
        place = exact[0]
    else:
        return result.model_copy(
            update={"sample_regions": list(DEMO_LOCALITIES) if area.country == "CR" else []}
        )

    demos = gazetteer()["CR"]
    nearby = []
    anchor = None
    for region, id_ in DEMO_LOCALITIES.items():
        if area.country == "CR" and place.id == id_:
            nearby.append((0.0, region))
            anchor = region
        elif area.radius_km:
            kilometers = distance(place, demos[id_])
            if kilometers <= area.radius_km:
                nearby.append((kilometers, region))
    return SearchCoverage(
        country=area.country,
        locality=place.public(area.country),
        radius_km=area.radius_km,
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
    return json.loads((REFERENCE / "budget-rates.json").read_text(encoding="utf-8"))


def estimate(budget: BudgetInput | None) -> BudgetEstimate | None:
    if budget is None:
        return None
    if budget.currency == "CRC":
        return BudgetEstimate(**budget.model_dump(), amount_crc=budget.amount)
    snapshot = rates()
    usd_rates = snapshot["usd_rates"]
    amount_crc = budget.amount * Decimal(usd_rates["CRC"]) / Decimal(usd_rates[budget.currency])
    return BudgetEstimate(
        **budget.model_dump(),
        amount_crc=amount_crc,
        reference_date=snapshot["date"],
        source_url=snapshot["source_url"],
    )
