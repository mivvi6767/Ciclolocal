import asyncio
import re

from pydantic import Field, ValidationError

from app.ai.provider import EVIDENCE_CHOICE_SECONDS, EVIDENCE_CHOICE_TOKENS, ProviderError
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
PRICING = ("cheapest", "best price", "mas barato", "mejor precio", "menor precio", "mayor precio",
           "precios comparables", "comparable prices")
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
    "trade": ("trade", "imports", "importaciones", "exports", "exportaciones", "comercio bilateral"),
    "sourcing": ("sourcing", "material", "materials", "textile", "textiles", "cost of production", "produccion", "abastecimiento"),
    "wholesale": ("wholesale", "supplier", "suppliers", "procurement", "tender", "mayorista", "proveedor",
                  "proveedores", "licitacion", "compras institucionales"),
    "programme": ("sponsored distribution", "ngo programmes", "ngo programs", "programas ong", "distribucion patrocinada"),
    "research": ("published", "population", "poverty", "indicator", "indicators",
                 "economic", "poblacion", "pobreza", "indicadores", "accesibilidad", "estudio"),
    "affordability": (
        "budget",
        "budgets",
        "presupuesto",
        "presupuestos",
        "precio",
        "price",
        "prices",
        "afford",
        "affordability",
        "asequibilidad",
    ),
    "opportunity": ("unmet", "gap", "opportunity", "opportunities", "ngo", "distribution", "distribucion",
                    "oportunidad", "oportunidades", "sin opcion", "brecha", "brechas"),
    "supply": ("retailer", "retailers", "stock", "inventory", "tienda", "tiendas", "inventario"),
}

RESEARCH_KINDS = {
    "research": {"indicator", "finding"},
    "trade": {"trade"},
    "wholesale": {"wholesale", "supplier", "procurement"},
    "programme": {"programme", "finding"},
    "sourcing": {"supplier", "material"},
}
CONTEXT_INDICATORS = ("SP.POP.TOTL", "SI.POV.NAHC", "FP.CPI.TOTL.ZG", "NE.CON.PRVT.PC.KD")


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


def citations_for(data, topic):
    kinds = RESEARCH_KINDS.get(topic, set())
    latest = {}
    for row in data.research:
        if row.kind not in kinds:
            continue
        if topic == "sourcing" and row.kind == "supplier" and row.supplier_focus != "textile":
            continue
        ident = (row.kind, row.code)
        if ident not in latest or (row.reference_period or "") > (latest[ident].reference_period or ""):
            latest[ident] = row
    priority = {code: rank for rank, code in enumerate(CONTEXT_INDICATORS, 1)}
    return sorted(latest.values(), key=lambda row: (
        row.kind == "supplier", priority.get(row.code, 0 if row.kind == "finding" else 5), row.code
    ))[:4]


def summarize_research(rows, locale):
    def localized(field):
        return getattr(field, locale)

    items = []
    for row in rows[:3]:
        period = f" ({row.reference_period})" if row.reference_period else ""
        title = localized(row.label) + period
        if row.amount is not None:
            digits = 0 if row.unit == "people" else 2
            amount = f"{row.amount:,.{digits}f}"
            if locale == "es":
                amount = amount.translate(str.maketrans(",.", ".,"))
            units = {"percent": "%", "people": "personas" if locale == "es" else "people",
                     "USD_2015": "USD (2015)"}
            title += f" · {amount} {units.get(row.unit, row.unit)}"
        items.append(f"{title}. {localized(row.limitation if row.amount is not None else row.note)}")
    return " ".join(items)


def category_name(category, locale):
    labels = {
        "menstrual_cup": ("menstrual cups", "copas menstruales"),
        "menstrual_disc": ("menstrual discs", "discos menstruales"),
        "pantyliner": ("pantyliners", "protectores diarios"),
        "menstrual_kit": ("menstrual kits", "kits menstruales"),
        "either": ("any product type", "cualquier tipo de producto"),
        "unsure": ("no preference selected", "sin preferencia seleccionada"),
        "other": ("other products", "otros productos"),
    }
    names = labels.get(category) or PRODUCTS.get(category)
    return names[-1 if locale == "es" else 0] if names else category


def count_label(value, locale):
    result = f"{value:,}"
    return result.replace(",", ".") if locale == "es" else result


def demand_evidence(data):
    return sorted(
        (row for row in data.categories if row.requests >= data.minimum_cohort),
        key=lambda row: (-row.requests, row.id),
    )[:3]


def demand_summary(data, locale, empty):
    if data.metrics.requests is None:
        return empty, (
            "Consulta la evidencia de oferta o cambia el período." if locale == "es"
            else "Check supply evidence or change the reporting period."
        )
    es = locale == "es"
    sample = data.filters.mode == "demo"
    total = count_label(data.metrics.requests, locale)
    requests = ("solicitudes ficticias" if sample else "solicitudes publicadas") if es else (
        "sample requests" if sample else "released requests"
    )
    leading = demand_evidence(data)
    if leading:
        name = category_name(leading[0].id, locale)
        count = count_label(leading[0].requests, locale)
        summary = (f"{name.capitalize()} concentraron el mayor interés, con {count} de {total} {requests}." if es else
                   f"{name.capitalize()} drew the most interest, with {count} of {total} {requests}.")
    else:
        summary = f"El período registró {total} {requests}." if es else f"This period had {total} {requests}."
    budget = (data.outcomes or {}).get("outside_budget", 0)
    if budget:
        count = count_label(budget, locale)
        summary += (f" En {count} solicitudes, el precio superó el presupuesto." if es else
                    f" In {count} requests, the available option exceeded the budget.")
    pressure = max(data.opportunities, key=lambda row: row.outside_budget or 0, default=None)
    if pressure and pressure.outside_budget:
        name = category_name(pressure.category, locale)
        count = count_label(pressure.outside_budget, locale)
        action = (
            f"Compara precios y entrega de {name} en {pressure.region.name}, "
            f"donde {count} solicitudes superaron el presupuesto." if es else
            f"Compare pack prices and delivery costs for {name} in {pressure.region.name}, "
            f"where {count} requests faced a price above budget."
        )
    else:
        action = ("Revisa las zonas con más solicitudes y su cobertura." if es else
                  "Compare coverage in the areas with the most requests.")
    return summary, action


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
    demand = demand_summary(data, locale, no_demand)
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
        "demand": demand,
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
    if topic in RESEARCH_KINDS and (topic != "sourcing" or data.filters.mode == "live" or data.research):
        return bool(citations_for(data, topic))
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
        "research": "programme",
        "trade": "research",
        "programme": "research",
        "wholesale": "sourcing",
    }
    for research_topic in RESEARCH_KINDS:
        if research_topic == "sourcing" and data.filters.mode == "demo" and not data.research:
            continue
        facts = summarize_research(citations_for(data, research_topic), locale)
        answers[research_topic] = (
            facts or ("No hay evidencia externa publicada para este tema." if locale == "es"
                      else "No published external evidence is available for this topic."),
            research_action(research_topic, locale),
        )
    fallback = {"affordability": "research", "opportunity": "programme"}.get(topic)
    if fallback and data.filters.mode == "live" and not has_evidence(data, topic) and citations_for(data, fallback):
        topic = fallback
    if topic in RESEARCH_KINDS and data.filters.mode == "live":
        basis = ("Investigación publicada" if locale == "es" else "Published research") + f" · {data.filters.country}"
    chosen = topic
    extra = None
    evidence_available = has_evidence(data, topic)
    restricted = any(row.noncommercial_only for row in citations_for(data, topic))
    ready = evidence_available and not restricted and state.provider is not None
    status = "ready" if ready and not assist else "unavailable" if evidence_available else "no_evidence"
    if ready and assist and state.ai_limit.allow():
        try:
            alternate = related[topic]
            options = {}
            for item in (topic, alternate):
                rows = citations_for(data, item)
                if not has_evidence(data, item) or any(row.noncommercial_only for row in rows):
                    continue
                fact = next((row for row in rows if row.amount is not None), rows[0] if rows else None)
                options[item] = (summarize_research([fact], locale) if fact else answers[item][0])[:180]
            mode = "json_object" if state.settings.ai_structured_output == "json_object" else "prompt_json"
            allowed = " or ".join(options)
            reply = f'Return JSON {{"id":"..."}} only, with {allowed} as the ID.' if mode == "json_object" else (
                f"Reply with only {allowed}."
            )
            prompt = "\n".join([f"Choose a useful observation for {basis}. {reply}", *(
                f"{item}: {fact}" for item, fact in options.items()
            )])
            async with asyncio.timeout(min(state.settings.ai_timeout_seconds, EVIDENCE_CHOICE_SECONDS)):
                response = await state.provider.complete(
                    [{"role": "user", "content": prompt}],
                    mode,
                    max_output_tokens=EVIDENCE_CHOICE_TOKENS,
                    interactive=True,
                )
            candidate = response.strip()
            fenced = re.fullmatch(r"```(?:json|text)?\s*(.*?)\s*```", candidate, re.IGNORECASE | re.DOTALL)
            if fenced:
                candidate = fenced[1]
            if mode == "json_object" or candidate.startswith("{"):
                candidate = Choice.model_validate_json(candidate).id
            else:
                candidate = candidate.removesuffix(".").strip("`'\"").strip()
            candidate = candidate.casefold()
            if candidate in options:
                extra = candidate
                status = "assisted"
        except (TimeoutError, ValidationError, ProviderError):
            pass
    body, next_action = answers[chosen]
    related_text = answers[extra][0] if extra and extra != chosen else None
    sources = []
    if topic == "opportunity" and data.opportunities:
        sources = data.opportunities[0].sources
    elif topic == "supply":
        sources = [row for row in data.supply if row.kind == "listing"]
    if topic.startswith("pricing"):
        group = comparable_group(data)
        ids = {offer.listing_id for offer in group.current_offers} if group else set()
        sources = [row for row in data.supply if row.id in ids]
    research = citations_for(data, topic)[:3]
    if topic in RESEARCH_KINDS:
        sources = []
    if extra and extra != topic:
        research.extend(row for row in citations_for(data, extra)[:3] if row not in research)
    return MarketAnswer(
        text=body,
        next_action=next_action,
        basis=basis,
        source_ids=[row.id for row in sources[:5]],
        sources=sources[:5],
        mode="assisted" if extra else "reviewed",
        ai_status=status,
        research_sources=research,
        demand_sources=[
            {"category": row.id, "requests": row.requests} for row in demand_evidence(data)
        ] if topic == "demand" else [],
        related_text=related_text,
    )


def research_action(topic, locale):
    actions = {
        "research": ("Compare local prices with independently measured income and access barriers.",
                     "Compara precios locales con ingresos medidos de forma independiente y barreras de acceso."),
        "programme": ("Ask the documented organizations to confirm current coverage and eligibility.",
                      "Pide a las organizaciones documentadas que confirmen la cobertura y los requisitos actuales."),
        "wholesale": ("Ask for a dated bulk quote, minimum order and delivery terms.",
                      "Solicita una cotización mayorista con fecha, pedido mínimo y condiciones de entrega."),
        "sourcing": ("Request material specifications, test samples and a dated quote.",
                     "Solicita especificaciones, muestras de prueba y una cotización con fecha."),
        "trade": ("Check the product code and reporting partner before comparing trade observations.",
                  "Comprueba el código de producto y el socio declarante antes de comparar las observaciones."),
    }
    return actions[topic][1 if locale == "es" else 0]
