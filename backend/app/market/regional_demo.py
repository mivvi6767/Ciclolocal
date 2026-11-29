"""Synthetic aggregates and observations for the isolated business presentation."""

from datetime import date

from app.services.demand import BUDGET_BREAKS
from app.services.discovery import gazetteer
from app.services.plans import local_month

from .contracts import MarketRegion, PublicCohort, SupplyEvidence
from .places import sample_position
from .research import MarketResearch

COUNTRY_CURRENCY = {"BZ": "BZD", "CR": "CRC", "GT": "GTQ", "HN": "HNL", "NI": "NIO", "PA": "USD", "SV": "USD"}
PRODUCTS = (
    ("disposable_pad", "Luna sample daytime pads", "Toallas diurnas ficticias Luna", 20, "pad"),
    ("reusable_pad", "Brisa sample cloth pads", "Toallas de tela ficticias Brisa", 4, "pad"),
    ("menstrual_cup", "Cauce sample menstrual cup", "Copa menstrual ficticia Cauce", 1, "cup"),
)
SOURCE = "CicloLocal · Fictional regional scenario"


def text(en, es):
    return {"en": en, "es": es}


def relative_month(now, months_ago):
    year, month = map(int, local_month(now).split("-"))
    year, month = divmod(year * 12 + month - 1 - months_ago, 12)
    return date(year, month + 1, 1)


def demo_regions(country):
    places = sorted(gazetteer()[country].values(), key=lambda place: (-place.population, place.id))
    regions = {}
    for place in places:
        if place.latitude is not None and place.division and place.division not in regions:
            regions[place.division] = MarketRegion(
                id=place.id, name=place.name, administrative_area_1=place.division,
            )
        if len(regions) == 2:
            break
    return list(regions.values())


def demo_research(country, regions, variation, today):
    period = str(today.year - 1)
    rows = []

    def add(kind, code, en, es, note, *, amount=None, unit="records", focus=None, geography=None):
        rows.append(MarketResearch(
            country=country, kind=kind, code=code, label=text(en, es), source=SOURCE, source_url=None,
            is_sample=True, reference_period=period, observed_on=today, amount=amount, unit=unit,
            currency="USD" if unit == "USD" else None, supplier_focus=focus,
            verification="lead" if kind == "supplier" else "published",
            geography=geography or text("National", "Nacional"), note=note,
            limitation=text("Invented for this scenario.", "Inventado para este escenario."),
        ))

    figures = (
        ("SP.POP.TOTL", "Population", "Población", 810_000 + variation * 385_000, "people"),
        ("SI.POV.NAHC", "Population below the scenario poverty line", "Población bajo la línea de pobreza del escenario", 13 + variation * 2, "percent"),
        ("FP.CPI.TOTL.ZG", "Consumer price inflation", "Inflación de precios al consumidor", 2 + variation / 3, "percent"),
        ("SH.STA.BASS.ZS", "Basic sanitation coverage", "Cobertura de saneamiento básico", 80 + variation * 2, "percent"),
    )
    for code, en, es, amount, unit in figures:
        add("indicator", code, en, es, text("Illustrative economic indicator.", "Indicador económico ilustrativo."),
            amount=round(amount, 2), unit=unit)
    for index, region in enumerate(regions):
        add("indicator", f"demo.population.{index}", f"Population of {region.name}", f"Población de {region.name}",
            text("Illustrative area population.", "Población local ilustrativa."),
            amount=48_000 + variation * 10_000 - index * 15_000, unit="people",
            geography=text(region.name, region.name))
    add("trade", "demo.trade", "Imports of menstrual products", "Importaciones de productos menstruales",
        text("Annual scenario imports in US dollars.", "Importaciones anuales del escenario en dólares."),
        amount=125_000 + variation * 29_000, unit="USD")
    add("finding", "demo.access", "Access barriers", "Barreras de acceso",
        text("The scenario models budget and travel barriers.", "El escenario ilustra barreras de presupuesto y traslado."))
    add("programme", "demo.programme", "Community pickup programme", "Programa de retiro comunitario",
        text("The sample programme offers pickup by appointment.", "El programa ficticio ofrece retiro con cita."))
    add("supplier", "demo.product-supplier", "Alba sample wholesale", "Mayorista ficticio Alba",
        text("Sample distributor for boxed products.", "Distribuidor ficticio de productos en caja."), focus="product")
    add("supplier", "demo.textile-supplier", "Hilo Claro sample textiles", "Textiles ficticios Hilo Claro",
        text("Sample textile distributor.", "Distribuidor textil ficticio."), focus="textile")
    add("wholesale", "demo.wholesale", "Case of 24 packs", "Caja de 24 paquetes",
        text("Illustrative wholesale quote per case, before delivery.", "Cotización ilustrativa por caja, sin entrega."),
        amount=31 + 2 * variation, unit="USD")
    add("procurement", "demo.procurement", "Institutional order", "Pedido institucional",
        text("Sample purchase order for 120 packs.", "Orden ficticia de compra para 120 paquetes."),
        amount=180 + 12 * variation, unit="USD")
    add("material", "demo.material", "Cotton core per kilogram", "Núcleo de algodón por kilogramo",
        text("Illustrative quote per kilogram.", "Cotización ilustrativa por kilogramo."),
        amount=6 + variation, unit="USD")
    return rows


def regional_evidence(country, now, make_budget):
    variation = list(COUNTRY_CURRENCY).index(country)
    currency = COUNTRY_CURRENCY[country]
    low, medium = BUDGET_BREAKS[currency]
    today = now.date()
    regions = demo_regions(country)
    supply, cohorts, history = [], [], {}
    for index, region in enumerate(regions):
        for product_index, (category, en, es, pack, unit) in enumerate(PRODUCTS):
            product_id = f"demo-{country.lower()}-{category}"
            for offset in (2, 1, 0):
                outcomes = {
                    "suitable": 24 + variation * 3 + index + product_index + (2 - offset) * 5,
                    "outside_budget": 12 + variation + index,
                    "no_suitable_option": 10 + product_index,
                    "availability_unknown": 10 + offset,
                }
                cohorts.append(PublicCohort(
                    country=country, region=region, category=category, outcomes=outcomes,
                    period=relative_month(now, offset).strftime("%Y-%m"), requests=sum(outcomes.values()),
                    budgets=[make_budget(currency, "low", 18 + variation), make_budget(currency, "medium", 20)],
                    basis="fictional_baseline",
                ))
            for store, retailer in enumerate(("Alba Demo", "Sendero Demo")):
                ident = f"{product_id}-{region.id}-{store}"
                location_id = f"demo-{country.lower()}-{region.id}-{store}"
                price = min(medium, low + max(low // 5, 1) * (1 + product_index + index + store))
                supply.append(SupplyEvidence(
                    id=ident, country=country, region=region, category=category, kind="listing",
                    name=text(en, es), retailer=retailer,
                    site_reference=f"{retailer} · {region.name}", scope="branch",
                    retailer_location_id=location_id,
                    product_id=product_id, variant_id=f"{product_id}-{pack}", pack_quantity=pack,
                    unit_kind=unit, access="retail", price=price, currency=currency, unit="pack",
                    price_status="current", stock="confirmed", availability="in_stock",
                    stock_units=12 + variation * 3 + store, observed_at=today, stock_observed_at=today,
                    source=SOURCE, is_sample=True,
                    **sample_position(country, region.id, location_id),
                ))
                history[ident] = [(relative_month(now, ago), price + max(low // 10, 1) * ago) for ago in (1, 2)]
        supply.append(SupplyEvidence(
            id=f"demo-community-{country.lower()}-{region.id}", country=country, region=region,
            category="disposable_pad", kind="community", name=text("Sample community pickup", "Retiro comunitario ficticio"),
            scope="area", access="donated", observed_at=today, source=SOURCE, is_sample=True,
        ))
    return cohorts, supply, history, demo_research(country, regions, variation, today)
