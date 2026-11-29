"""Turn public place names and explicit preferences into controlled catalogue queries."""

import re
from decimal import Decimal

from app.ai.education import GuideRequest, has, select_topic
from app.catalogue.normalize import normalized
from app.schemas import AccessArea, BudgetInput, Preferences
from app.services.discovery import LocalLocationProvider, candidates

DISCOVER = r"where|find|buy|afford|near me|available|looking for|recommend|donde|buscar|encontrar|comprar|cerca|conseguir|disponibles?|presupuesto"
FREE = r"free|no cost|gratis|gratuit[oa]s?|sin costo"
CURRENCIES = {
    "crc": "CRC", "colones": "CRC", "₡": "CRC", "usd": "USD", "dollars": "USD",
    "dolares": "USD", "bzd": "BZD", "gtq": "GTQ", "quetzales": "GTQ", "hnl": "HNL",
    "lempiras": "HNL", "nio": "NIO", "cordobas": "NIO", "pab": "PAB", "balboas": "PAB",
}
CURRENCY = "|".join(map(re.escape, CURRENCIES))
AMOUNT = r"\d{1,9}(?:[,.]\d{1,3}){0,3}"
MONEY = re.compile(r"(?<!\w)(?:(" + AMOUNT + r")\s*(" + CURRENCY + r")|(" + CURRENCY + r")\s*(" + AMOUNT + r"))(?!\w)")
LOCATION = re.compile(r"\b(?:live in|located in|vivo en|estoy en|near|cerca de|en la ciudad de)\s+"
                      r"([a-z][a-z ,-]{1,89}?)(?=\s+(?:and|with|y|con|where|donde|have)\b|[?!.;]|$)")


def budget_from(text):
    match = MONEY.search(text)
    if not match:
        return None
    first_amount, suffix, prefix, last_amount = match.groups()
    amount = first_amount or last_amount
    parts = re.split(r"[,.]", amount)
    if len(parts[-1]) == 3 and len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
        value = Decimal("".join(parts))
    elif len(parts[-1]) in (1, 2) and len(parts) > 1 and all(len(part) == 3 for part in parts[1:-1]):
        value = Decimal("".join(parts[:-1]) + "." + parts[-1])
    elif len(parts) == 1:
        value = Decimal(amount)
    else:
        return None
    return BudgetInput(amount=value, currency=CURRENCIES[suffix or prefix]) if value <= 100_000_000 else None


def search_preferences(payload: GuideRequest):
    text = normalized(payload.message)
    _, category, topic = select_topic(payload)
    if topic == "health" or not has(DISCOVER, text):
        return "not_requested", None
    area = payload.access_area
    country = area.country if area else payload.country
    if not country:
        return "needs_location", None
    location = LOCATION.search(text)
    if location and location[1].strip() not in {"me", "here", "mi", "aqui"}:
        places = candidates(country, location[1].strip(), exact=True)
        selected = next((place for place in places if area and place.id == area.locality_id), None)
        if selected is None and len(places) != 1:
            return "ambiguous_location" if places else "needs_location", None
        place = selected or places[0]
        area = AccessArea(country=country, locality_id=place.id, radius_km=area.radius_km if area else None)
    elif area and area.query and not area.locality_id:
        status, place = LocalLocationProvider().resolve(country, None, area.query)
        if not place:
            return "ambiguous_location" if status == "ambiguous" else "needs_location", None
        area = AccessArea(country=country, locality_id=place.id, radius_km=area.radius_km)
    elif not (area and area.locality_id) and has(r"near me|cerca de mi|nearby|cercan[oa]s?", text):
        return "needs_location", None
    free = has(FREE, text) or bool(payload.budget_input and payload.budget_input.amount == 0)
    budget = None if free else budget_from(text) or payload.budget_input
    if not budget and not free and (MONEY.search(text) or has(
        r"my budget|mi presupuesto|(?:have|budget of|tengo|presupuesto de)\s+\$?\d+", text
    )):
        return "needs_budget", None
    preferences = Preferences(
        access_area=area or AccessArea(country=country), category=category or payload.product_context,
        reusability=("reusable" if has(r"reusables?|reutilizables?", text)
                     and not has(r"(?:no|not|sin) (?:reusables?|reutilizables?)", text) else None),
        budget_input=budget, free_only=True if free else None, cost_basis="one_pack",
        discovery_channel="assistant", pickup="nearby" if area and area.radius_km else "local",
    )
    return "grounded", preferences
