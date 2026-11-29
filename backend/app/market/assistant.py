import asyncio
import json
import re

from pydantic import Field, ValidationError

from app.ai.provider import ProviderError
from app.catalogue.normalize import normalized
from app.schemas import Contract

from .contracts import MarketAnswer

COUNTRIES = {
    "BZ": ("belize", "belice"),
    "GT": ("guatemala",),
    "HN": ("honduras",),
    "SV": ("el salvador",),
    "NI": ("nicaragua",),
    "CR": ("costa rica",),
    "PA": ("panama",),
}
PRICING = ("cheapest", "mas barato", "menor precio", "mayor precio", "precios comparables", "comparable prices")
PRICE_WORDS = ("price", "prices", "precio", "precios")
PRICE_EXTREMES = ("lowest", "highest", "most expensive", "mas caro", "menor", "mayor")
HIGHEST = ("highest", "most expensive", "mas caro", "mayor precio")
PRODUCTS = {
    "reusable_pad": ("reusable pads", "toallas reutilizables"),
    "disposable_pad": ("disposable pads", "toallas desechables"),
    "menstrual_cup": ("cup", "cups", "copa", "copas"),
    "menstrual_disc": ("disc", "discs", "disco", "discos"),
    "tampon": ("tampons", "tampon", "tampones"),
    "period_underwear": ("period underwear", "ropa interior menstrual"),
    "pantyliner": ("pantyliner", "pantyliners", "protectores diarios"),
}
TOPICS = {
    "sourcing": ("sourcing", "material", "cost of production", "produccion", "abastecimiento"),
    "affordability": (
        "budget",
        "budgets",
        "presupuesto",
        "presupuestos",
        "precio",
        "price",
        "prices",
        "afford",
    ),
    "opportunity": ("unmet", "gap", "ngo", "distribution", "distribucion", "sin opcion", "brecha", "brechas"),
    "supply": ("retailer", "retailers", "stock", "inventory", "tienda", "tiendas", "inventario"),
}


class Choice(Contract):
    id: str = Field(max_length=24)


def contains(terms, text):
    return any(re.search(r"\b" + re.escape(term) + r"\b", text) for term in terms)


def question_scope(filters, question):
    text = normalized(question)
    country = next((id_ for id_, names in COUNTRIES.items() if contains(names, text)), filters.country)
    category = next((id_ for id_, names in PRODUCTS.items() if contains(names, text)), filters.category)
    topic = next((id_ for id_, terms in TOPICS.items() if contains(terms, text)), "demand")
    if contains(PRICING, text) or (contains(PRICE_WORDS, text) and contains(PRICE_EXTREMES, text)):
        topic = "pricing_high" if contains(HIGHEST, text) else "pricing"
    return filters.model_copy(
        update={
            "country": country,
            "region": filters.region if country == filters.country else None,
            "administrative_area_1": filters.administrative_area_1 if country == filters.country else None,
            "category": category,
        }
    ), topic


def comparable_group(data):
    return next((group for group in data.comparable_prices
                 if len({offer.retailer for offer in group.current_offers}) > 1), None)


def reviewed_answers(data, locale):
    es = locale == "es"
    metrics = data.metrics
    scope = f"{data.filters.country}, {data.filters.start} – {data.filters.end}"
    evidence = (
        ("Datos ficticios, " if es else "Fictional demonstration, ")
        if data.filters.mode == "demo"
        else ("Datos observados, " if es else "Observed evidence, ")
    )
    basis = evidence + scope
    no_demand = "Datos de demanda observada insuficientes." if es else "Insufficient observed demand data."
    no_supply = "Cobertura de catálogo limitada." if es else "Limited catalogue coverage."
    demand = no_demand
    if metrics.requests is not None:
        demand = (
            f"Hay {metrics.requests} solicitudes publicadas."
            if es
            else f"There are {metrics.requests} released requests."
        )
        if data.categories:
            leading = sorted(data.categories, key=lambda item: (-item.requests, item.id))[:3]
            names = ", ".join(
                f"{(PRODUCTS[row.id][-1] if es else PRODUCTS[row.id][0]) if row.id in PRODUCTS else row.id} ({row.requests})"
                for row in leading
            )
            demand += (" Categorías principales: " if es else " Leading categories: ") + names + "."
    supply = no_supply
    if not data.supply_limited:
        supply = (
            f"Se observaron {metrics.listings} listados y {metrics.verified_stock_listings} con inventario verificado."
            if es
            else f"There are {metrics.listings} observed listings and {metrics.verified_stock_listings} with verified stock."
        )
    affordability = (
        "Los rangos de presupuesto publicados se muestran por moneda. "
        if es
        else "Released budget ranges are reported separately by currency. "
    )
    count = data.outcomes.get("outside_budget", 0) if data.outcomes is not None else None
    affordability += (
        no_demand
        if count is None
        else (
            f"{count} solicitudes tuvieron opciones fuera del presupuesto."
            if es
            else f"{count} requests had an otherwise suitable option outside budget."
        )
    )
    opportunity = (
        no_demand
        if metrics.requests is None
        else (
            "No hay una oportunidad con evidencia suficiente en esta selección."
            if es
            else "There is no opportunity with enough evidence in this selection."
        )
    )
    if data.opportunities:
        row = data.opportunities[0]
        opportunity = (
            f"{row.region.name} registra {row.requests} solicitudes y requiere revisar la cobertura."
            if es
            else f"{row.region.name} has {row.requests} recorded requests and is a candidate for a coverage review."
        )
        if row.basis == "recorded_gap":
            opportunity = (
                f"{row.region.name} registra {row.without_suitable} solicitudes con barreras observadas."
                if es
                else f"{row.region.name} has {row.without_suitable} requests with an observed barrier."
            )
    group = comparable_group(data)
    pricing = ("No hay precios vigentes del mismo formato en dos comercios."
               if es else "No current prices for the same variant and pack were observed at two retailers.")
    def price_answer(highest=False):
        if not group:
            return pricing
        offer = group.current_offers[-1 if highest else 0]
        extreme = ("mayor" if highest else "menor") if es else ("highest" if highest else "lowest")
        return (
            f"Para {group.product.es}, {offer.retailer} tiene el {extreme} precio observado, "
            f"{group.currency} {offer.price:g} por paquete de {group.pack_quantity}."
            if es else
            f"For {group.product.en}, {offer.retailer} has the {extreme} observed price, "
            f"{group.currency} {offer.price:g} per pack of {group.pack_quantity}."
        )
    price_action = "Comprueba la fecha y los cargos de entrega." if es else "Check observation dates and delivery charges."
    return {
        "demand": (
            demand,
            "Revisa las categorías y localidades publicadas."
            if es
            else "Review the released categories and localities.",
        ),
        "supply": (
            supply,
            "Confirma disponibilidad con el comercio." if es else "Confirm availability with the retailer.",
        ),
        "affordability": (
            affordability,
            "Compara moneda y formato del paquete."
            if es
            else "Compare equivalent pack sizes in the same currency.",
        ),
        "pricing": (price_answer(), price_action),
        "pricing_high": (price_answer(highest=True), price_action),
        "opportunity": (
            opportunity,
            "Valida la cobertura con organizaciones locales."
            if es
            else "Validate coverage with local organizations.",
        ),
        "sourcing": (
            "Los costos dependen de los lotes, flete y revisión."
            if es
            else "Sourcing costs depend on documented lots, freight and review.",
            "Compara lotes elegibles en Abastecimiento."
            if es
            else "Compare eligible lots in Material sourcing.",
        ),
    }, basis


def has_evidence(data, topic):
    if topic.startswith("pricing"):
        return comparable_group(data) is not None
    if topic == "opportunity":
        return bool(data.opportunities)
    if topic == "demand":
        return data.metrics.requests is not None
    if topic == "affordability":
        return data.outcomes is not None
    return not data.supply_limited


async def answer(data, topic, locale, state, *, assist=True):
    answers, basis = reviewed_answers(data, locale)
    related = {
        "opportunity": "supply",
        "affordability": "supply",
        "pricing": "supply",
        "pricing_high": "supply",
        "demand": "opportunity",
        "supply": "opportunity",
        "sourcing": "supply",
    }
    chosen = topic
    extra = None
    evidence_available = has_evidence(data, topic)
    ready = evidence_available and state.provider is not None
    status = "ready" if ready and not assist else "unavailable" if evidence_available else "no_evidence"
    if ready and assist and state.ai_limit.allow():
        try:
            alternate = related[topic]
            mode = "json_object" if state.settings.ai_structured_output == "json_object" else "prompt_json"
            reply = 'Return JSON {"id":"..."} only.' if mode == "json_object" else "Return only the chosen ID."
            async with asyncio.timeout(state.settings.ai_timeout_seconds):
                response = await state.provider.complete(
                    [
                        {
                            "role": "system",
                            "content": (
                                "Choose one supplied ID. Add the related observation only if it helps. " + reply
                            ),
                        },
                        {
                            "role": "user",
                            "content": json.dumps(
                                {
                                    "choices": {alternate: answers[alternate][0], topic: answers[topic][0]},
                                    "basis": basis,
                                }
                            ),
                        },
                    ],
                    mode,
                )
            candidate = response.strip()
            if mode == "json_object" or candidate.startswith("{"):
                candidate = Choice.model_validate_json(candidate).id
            if candidate in {topic, alternate}:
                extra = candidate
                status = "assisted"
        except (TimeoutError, ValidationError, ProviderError):
            pass
    body, next_action = answers[chosen]
    if extra and extra != chosen:
        body += " " + answers[extra][0]
    sources = data.opportunities[0].sources if topic == "opportunity" and data.opportunities else data.supply
    if topic.startswith("pricing"):
        group = comparable_group(data)
        ids = {offer.listing_id for offer in group.current_offers} if group else set()
        sources = [row for row in data.supply if row.id in ids]
    return MarketAnswer(
        text=body,
        next_action=next_action,
        basis=basis,
        source_ids=[row.id for row in sources[:5]],
        sources=sources[:5],
        mode="assisted" if extra else "reviewed",
        ai_status=status,
    )
