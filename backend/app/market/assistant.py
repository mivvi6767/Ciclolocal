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
    return filters.model_copy(
        update={
            "country": country,
            "region": filters.region if country == filters.country else None,
            "category": category,
        }
    ), topic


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


async def answer(data, topic, locale, state):
    answers, basis = reviewed_answers(data, locale)
    related = {
        "opportunity": "supply",
        "affordability": "supply",
        "demand": "opportunity",
        "supply": "opportunity",
        "sourcing": "supply",
    }
    chosen = topic
    extra = None
    if state.provider and state.ai_limit.allow():
        try:
            alternate = related[topic]
            async with asyncio.timeout(min(state.settings.ai_timeout_seconds, 5)):
                response = await state.provider.complete(
                    [
                        {
                            "role": "system",
                            "content": (
                                'Select an optional evidence follow-up. Return JSON {"id":"..."} only. '
                                "The first ID adds context. The other ID keeps the answer concise."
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
                    "prompt_json",
                )
            candidate = Choice.model_validate_json(response).id
            if candidate in {topic, alternate}:
                extra = candidate
        except (TimeoutError, ValidationError, ProviderError):
            pass
    body, next_action = answers[chosen]
    if extra and extra != chosen:
        body += " " + answers[extra][0]
    sources = data.opportunities[0].sources if topic == "opportunity" and data.opportunities else data.supply
    return MarketAnswer(
        text=body,
        next_action=next_action,
        basis=basis,
        source_ids=[row.id for row in sources[:5]],
        sources=sources[:5],
        mode="assisted" if extra else "reviewed",
    )
