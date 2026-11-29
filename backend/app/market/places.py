import hashlib
import re
from difflib import SequenceMatcher
from functools import lru_cache

from app.catalogue.normalize import as_utc, normalized
from app.services.discovery import DEMO_LOCALITIES, gazetteer

from .contracts import MapFrame


def area_token(name):
    return re.sub(r"^(?:provincia|departamento|distrito) de(?:l)? | (?:province|department|district)$",
                  "", normalized(name))


def locality(country, region):
    ident = DEMO_LOCALITIES.get(region, region) if country == "CR" else region
    return gazetteer()[country].get(ident)


@lru_cache(maxsize=7)
def named_areas(country):
    names, divisions = {}, {}
    for place in sorted(gazetteer()[country].values(), key=lambda row: (row.population, row.id)):
        for alias in place.aliases:
            if len(alias) >= 5:
                names[alias] = place
        if division := normalized(place.division):
            divisions[division] = place.division
            if len(head := division.split()[0]) >= 5:
                divisions.setdefault(head, place.division)
    return names, divisions


def question_area(country, mode, text, country_names):
    words = re.findall(r"[^\W_]+", text)
    phrases = {" ".join(words[start:end]) for start in range(len(words))
               for end in range(start + 1, min(len(words), start + 5) + 1)} - country_names
    names, divisions = named_areas(country)
    best_name = max(phrases & names.keys(), key=lambda alias: (len(alias), names[alias].population, alias), default="")
    best_division = max(phrases & divisions.keys(), key=lambda alias: (len(alias), alias), default="")
    place = names.get(best_name)
    if best_division and len(best_division) >= len(best_name) and (not place or place.population < 1000):
        return None, divisions[best_division]
    if mode == "demo" and country == "CR":
        for region in DEMO_LOCALITIES:
            label = region.removeprefix("sample-").replace("-", " ")
            if label in phrases or (len(label.split()) > 1 and any(
                len(phrase.split()) == len(label.split()) and SequenceMatcher(None, label, phrase).ratio() >= .9
                for phrase in phrases
            )):
                return region, locality(country, region).division
    return (place.id, place.division or None) if place else (None, None)


def map_frame(filters):
    places = [row for row in gazetteer()[filters.country].values() if row.latitude is not None and row.longitude is not None]
    selected = locality(filters.country, filters.region)
    if selected and selected.latitude is not None and selected.longitude is not None:
        return MapFrame(latitude=selected.latitude, longitude=selected.longitude, zoom=12)
    if filters.administrative_area_1:
        region = area_token(filters.administrative_area_1)
        matching = [row for row in places if area_token(row.division) == region]
        if matching:
            return MapFrame(latitude=sum(row.latitude for row in matching) / len(matching),
                            longitude=sum(row.longitude for row in matching) / len(matching), zoom=9)
    anchor = max(places, key=lambda row: (row.population, row.id), default=None)
    return MapFrame(latitude=anchor.latitude, longitude=anchor.longitude, zoom=7) if anchor else None


def sample_position(country, region, branch):
    place = locality(country, region)
    if not place or place.latitude is None or place.longitude is None:
        return {}
    seed = hashlib.sha256(branch.encode()).digest()
    return {
        "latitude": round(place.latitude + (seed[0] - 128) * .00008, 6),
        "longitude": round(place.longitude + (seed[1] - 128) * .00008, 6),
        "position_approximate": True,
    }


def branch_position(branch, now):
    if not branch or not branch.location_source_url or not branch.location_verified_at:
        return {}
    if as_utc(branch.location_verified_at) > now:
        return {}
    parts = (branch.street_address, branch.neighborhood, branch.locality, branch.administrative_area_1)
    address = branch.formatted_address or ", ".join(part for part in parts if part) or None
    return {
        "latitude": branch.latitude,
        "longitude": branch.longitude,
        "address": address[:500] if address else None,
        "location_source_url": branch.location_source_url,
    }
