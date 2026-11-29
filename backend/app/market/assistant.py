import asyncio
import json
import re
from collections import Counter
from pathlib import Path

from pydantic import Field, ValidationError

from app.ai.provider import ProviderError
from app.catalogue.normalize import normalized
from app.schemas import Contract

from .contracts import MarketAIUsage, MarketAnswer
from .places import question_area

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
    "reusable_pad": ("reusable pads", "reusable pad", "cloth pads", "cloth pad", "toallas reutilizables", "toalla reutilizable"),
    "disposable_pad": ("disposable pads", "disposable pad", "sanitary pads", "sanitary pad", "pads", "pad",
                       "toallas desechables", "toalla desechable", "toallas", "toalla"),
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
    "supply": ("retailer", "retailers", "stock", "inventory", "store", "stores", "map", "where can", "where to buy",
               "buy", "tienda", "tiendas", "inventario", "mapa", "donde encontrar", "comprar", "conseguir"),
    "demand": ("demand", "request", "requests", "requested", "popularity", "most popular", "asked for",
               "demanda", "solicitud", "solicitudes", "solicita", "solicitan", "solicitado", "solicitada",
               "solicitados", "solicitadas", "mas populares", "mas pedidos", "mas pedidas"),
}
COUNTRY_NAMES = {name for names in COUNTRIES.values() for name in names}
PRODUCT_RANKING = ("most needed", "which products are most requested", "most in demand",
                   "producto mas solicitado", "productos mas solicitados", "productos se solicitan mas")

RESEARCH_KINDS = {
    "research": {"indicator", "finding"},
    "trade": {"trade"},
    "wholesale": {"wholesale", "supplier", "procurement"},
    "programme": {"programme", "finding"},
    "sourcing": {"supplier", "material"},
}
CONTEXT_INDICATORS = ("SP.POP.TOTL", "SI.POV.NAHC", "FP.CPI.TOTL.ZG", "NE.CON.PRVT.PC.KD")
SKILL_PATH = Path(__file__).parent / "skills" / "ciclolocal-market-analyst" / "SKILL.md"
SKILL = SKILL_PATH.read_text(encoding="utf-8").split("---", 2)[2].strip()
FACT_REFERENCE = re.compile(r"\[([a-z0-9_]+)\]")
ANALYST_TIMEOUT_SECONDS = 18
ANALYST_OUTPUT_TOKENS = 700


class Draft(Contract):
    answer: str = Field(min_length=1, max_length=720)
    next_action: str = Field(min_length=1, max_length=320)


def contains(terms, text):
    return any(re.search(r"\b" + re.escape(term) + r"\b", text) for term in terms)


def question_scope(filters, question):
    text = normalized(question)
    country = next((id_ for id_, names in COUNTRIES.items() if contains(names, text)), filters.country)
    category = next((id_ for id_, names in PRODUCTS.items() if contains(names, text)), None)
    topic = next((id_ for id_, terms in TOPICS.items() if contains(terms, text)), None)
    if contains(PRICING, text) or (contains(PRICE_WORDS, text) and contains(PRICE_EXTREMES, text)):
        topic = "pricing_high" if contains(HIGHEST, text) else "pricing"
    ranking = topic in {None, "demand"} and contains(PRODUCT_RANKING, text)
    if ranking:
        topic = "demand"
    region, area = question_area(country, filters.mode, text, COUNTRY_NAMES) if topic or category else (None, None)
    if topic is None and category and (region or area):
        topic = "supply"
    preserve_area = country == filters.country and not (region or area)
    return filters.model_copy(
        update={
            "country": country,
            "region": filters.region if preserve_area else region,
            "administrative_area_1": filters.administrative_area_1 if preserve_area else area,
            "category": category or (None if ranking else filters.category),
        }
    ), topic


def clarify_question(locale):
    return MarketAnswer(
        text=(
            "Reformula tu pregunta sobre demanda, precios, comercios o investigación de mercado."
            if locale == "es" else "Rephrase your question about demand, prices, retailers, or market research."
        ),
        basis="",
        next_action="",
        source_ids=[],
        sources=[],
        mode="reviewed",
        ai_status="needs_clarification",
    )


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
        es = locale == "es"
        coverage = Counter(row.category for row in data.supply if row.kind == "listing" and row.category)
        if coverage:
            listed = ", ".join(f"{category_name(category, locale)} ({count_label(count, locale)})"
                               for category, count in coverage.most_common(3))
            empty += (f" Listados observados por categoría: {listed}." if es else
                      f" Observed catalogue listings by category: {listed}.")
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
    area = next((region.name for region in data.regions if region.id == data.filters.region),
                data.filters.administrative_area_1)
    scope = ", ".join(filter(None, (data.filters.country, area, f"{data.filters.start} – {data.filters.end}")))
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
    retailers = supply_retailers(data)
    if retailers:
        names = ", ".join(retailers)
        supply += f" Comercios observados: {names}." if es else f" Observed retailers: {names}."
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
    if topic == "supply":
        return bool(supply_retailers(data)) or not data.supply_limited
    return not data.supply_limited


def supply_retailers(data):
    return list(dict.fromkeys(row.retailer for row in data.supply
                              if row.retailer and row.kind in {"listing", "retailer"}))[:3]


def released_facts(data, topic, locale, research):
    es = locale == "es"
    metrics = data.metrics
    if research:
        return {f"research_{index}": summarize_research([row], locale)
                for index, row in enumerate(research, 1)}
    if topic.startswith("pricing"):
        group = comparable_group(data)
        product = getattr(group.product, locale)
        facts = {}
        for key, offer in (("low_price", group.current_offers[0]), ("high_price", group.current_offers[-1])):
            price = f"{group.currency} {offer.price:g}"
            facts[key] = (
                f"{offer.retailer} publicó {product} a {price} por paquete de {group.pack_quantity} el {offer.date}."
                if es else
                f"{offer.retailer} listed {product} at {price} per pack of {group.pack_quantity} on {offer.date}."
            )
        return facts
    if topic in {"demand", "affordability", "opportunity"}:
        facts = {}
        if metrics.requests is not None:
            total = count_label(metrics.requests, locale)
            facts["requests"] = (f"El período registró {total} solicitudes publicadas." if es else
                                 f"The reporting period had {total} released requests.")
        for row in demand_evidence(data):
            name = category_name(row.id, locale).capitalize()
            count = count_label(row.requests, locale)
            facts[row.id] = f"{name} registraron {count} solicitudes." if es else f"{name} drew {count} requests."
        budget = (data.outcomes or {}).get("outside_budget")
        if budget is not None:
            count = count_label(budget, locale)
            facts["above_budget"] = (f"En {count} solicitudes, el precio superó el presupuesto." if es else
                                     f"The available option exceeded the budget in {count} requests.")
        for index, row in enumerate(data.opportunities[:3], 1):
            name = category_name(row.category, locale)
            place = row.region.name
            if row.without_suitable is not None:
                count = count_label(row.without_suitable, locale)
                facts[f"gap_{index}"] = (
                    f"En {place}, {count} solicitudes de {name} registraron barreras." if es else
                    f"In {place}, {count} requests for {name} had an observed barrier."
                )
            if row.outside_budget is not None:
                count = count_label(row.outside_budget, locale)
                facts[f"local_budget_{index}"] = (
                    f"En {place}, el precio de {name} superó el presupuesto de {count} solicitudes." if es else
                    f"In {place}, the price of {name} exceeded the budget in {count} requests."
                )
        return facts
    if topic == "supply":
        labels = {
            "listings": ("observed listings", "listados observados"),
            "retailers": ("retailers in the catalogue", "comercios en el catálogo"),
            "verified_stock_listings": ("listings with verified stock", "listados con inventario verificado"),
        }
        facts = {}
        for key, names in labels.items():
            value = getattr(metrics, key)
            if value is not None:
                count = count_label(value, locale)
                facts[key] = f"Se registraron {count} {names[1]}." if es else f"The dashboard shows {count} {names[0]}."
        retailers = supply_retailers(data)
        if retailers:
            shops = ", ".join(retailers)
            facts["retailer_names"] = f"Comercios observados: {shops}." if es else f"Observed retailers: {shops}."
        return facts
    return {}


def render_draft(response, facts):
    candidate = response.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", candidate, re.IGNORECASE | re.DOTALL)
    draft = Draft.model_validate_json(fenced[1] if fenced else candidate)
    if not FACT_REFERENCE.search(draft.answer):
        return None
    for value in (draft.answer, draft.next_action):
        prose = FACT_REFERENCE.sub("", value)
        if not value.strip() or re.search(r"[\d\[\]<>]", prose):
            return None
        if any(key not in facts for key in FACT_REFERENCE.findall(value)):
            return None
    return tuple(FACT_REFERENCE.sub(lambda match: facts[match[1]], value.strip())
                 for value in (draft.answer, draft.next_action))


async def answer(data, topic, locale, state, *, assist=True):
    answers, basis = reviewed_answers(data, locale)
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
    body, next_action = answers[topic]
    usage = None
    evidence_available = has_evidence(data, topic)
    citations = citations_for(data, topic)
    research = citations[:3]
    restricted = any(row.noncommercial_only for row in citations)
    facts = released_facts(data, topic, locale, research) if evidence_available and not restricted else {}
    ready = bool(facts) and state.provider is not None
    status = "ready" if ready and not assist else "unavailable" if evidence_available else "no_evidence"
    if ready and assist and state.ai_limit.allow():
        try:
            mode = "json_object" if state.settings.ai_structured_output == "json_object" else "prompt_json"
            prompt = json.dumps({"intent": topic, "language": locale, "scope": basis, "facts": facts}, ensure_ascii=False)
            async with asyncio.timeout(min(state.settings.ai_timeout_seconds, ANALYST_TIMEOUT_SECONDS)):
                response = await state.provider.complete_with_usage(
                    [{"role": "system", "content": SKILL}, {"role": "user", "content": prompt}],
                    mode,
                    max_output_tokens=ANALYST_OUTPUT_TOKENS,
                    interactive=True,
                )
            usage = MarketAIUsage(
                model=response.model,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                total_tokens=response.total_tokens,
                completion_id=response.completion_id,
            )
            draft = render_draft(response.text, facts)
            if draft:
                body, next_action = draft
                status = "assisted"
        except (TimeoutError, ValidationError, ProviderError):
            pass
    sources = []
    if topic == "opportunity" and data.opportunities:
        sources = data.opportunities[0].sources
    elif topic == "supply":
        sources = [row for row in data.supply if row.kind in {"listing", "retailer"}]
        sources.sort(key=lambda row: (row.latitude is None, row.kind != "listing"))
    if topic.startswith("pricing"):
        group = comparable_group(data)
        ids = {offer.listing_id for offer in group.current_offers} if group else set()
        sources = [row for row in data.supply if row.id in ids]
    if topic in RESEARCH_KINDS:
        sources = []
    return MarketAnswer(
        text=body,
        next_action=next_action,
        basis=basis,
        source_ids=[row.id for row in sources[:5]],
        sources=sources[:5],
        mode="assisted" if status == "assisted" else "reviewed",
        ai_status=status,
        research_sources=research,
        demand_sources=[
            {"category": row.id, "requests": row.requests} for row in demand_evidence(data)
        ] if topic == "demand" else [],
        ai_usage=usage,
        filters=data.filters,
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
