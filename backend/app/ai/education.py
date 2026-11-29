import asyncio
import json
import re
from functools import lru_cache
from typing import Literal

from pydantic import Field, ValidationError

from app.ai.assistant import RateLimit
from app.ai.provider import AIProvider, ProviderError
from app.catalogue.normalize import normalized
from app.routers.community import Resource
from app.schemas import (
    AccessArea,
    BudgetInput,
    Category,
    CentralCountry,
    Contract,
    Language,
    Listing,
    Recommendations,
)
from app.services.discovery import REFERENCE


class GuideRequest(Contract):
    message: str = Field(min_length=1, max_length=600)
    country: CentralCountry | None = None
    access_area: AccessArea | None = None
    budget_input: BudgetInput | None = None
    product_context: Category | None = None


class GuideSource(Contract):
    title: str
    url: str


class GuideCard(Contract):
    title: str
    body: str
    source: GuideSource


class GuideResponse(Contract):
    cards: list[GuideCard]
    catalogue_examples: list[Listing] = Field(default_factory=list)
    product_context: Category | None = None
    mode: Literal["guidance", "assisted"]
    ai_status: Literal["assisted", "provider_unavailable", "guidance"] = "guidance"
    search_status: Literal["not_requested", "grounded", "needs_location", "ambiguous_location", "needs_budget", "unavailable"] = "not_requested"
    recommendations: Recommendations | None = None
    community_programs: list[Resource] = Field(default_factory=list)


class GuideSelection(Contract):
    ids: list[str] = Field(min_length=1, max_length=3)


PATTERNS = {
    "reusable_pad": r"(?:cloth|fabric|reusable) pads?|toallas? (?:de tela|reutilizables?)",
    "disposable_pad": r"pads?|toallas?(?: (?:higienicas?|sanitarias?|desechables?))?",
    "tampon": r"tampon(?:s|es)?",
    "menstrual_cup": r"(?:menstrual )?cups?|copas?(?: menstruales?)?",
    "menstrual_disc": r"(?:menstrual )?discs?|discos?(?: menstruales?)?",
    "period_underwear": r"(?:period |menstrual )?underwear|ropa interior(?: menstrual)?|bragas? menstruales?",
    "pantyliner": r"panty ?liners?|liners?|protectores?(?: diarios?)?",
}
HEALTH = r"severe pain|dolor intenso|faint(?:ing|ed)?|desmay[oa]|fever|fiebre|unusual bleeding|sangrado inusual|cannot remove|can't remove|no puedo (?:quitar|sacar|retirar)"
CARE = r"clean(?:ing)?|wash(?:ing)?|maintain|care|sanitize|boil|store|limpi\w*|lav\w*|cuid\w*|desinfect\w*|higiene|hervir|guardar"
USE = r"use|using|wear|insert\w*|remove|empty|usar|uso|poner|colocar|retirar|sacar|vaciar"
LOW_WASH = r"no (?:clean )?water|can't wash|cannot wash|sin (?:acceso a )?agua|no (?:puedo lavar|tengo agua)|no laundry"
EXTERNAL = r"external|outside|no insert\w*|extern[oa]s?|por fuera"
INTERNAL = r"internal|inside|insert\w*|intern[oa]s?|por dentro"


@lru_cache(maxsize=1)
def guides() -> dict:
    return json.loads((REFERENCE / "period-guides.json").read_text(encoding="utf-8"))


def has(pattern: str, text: str) -> bool:
    return re.search(r"\b(?:" + pattern + r")\b", text) is not None


def select_topic(payload: GuideRequest) -> tuple[list[str], Category | None, str]:
    text = normalized(payload.message).replace("’", "'")
    if has(HEALTH, text):
        return ["health"], None, "health"
    products = [key for key, pattern in PATTERNS.items() if has(pattern, text)]
    if "reusable_pad" in products and not has(r"disposable|desechables?", text):
        products = [key for key in products if key != "disposable_pad"]
    care, use = has(CARE, text), has(USE, text)
    selected = products[0] if len(products) == 1 else None
    if len(products) > 1:
        return (
            ["overview", *[key + ("-care" if care and not use else "-use") for key in products[:2]]],
            None,
            "compare",
        )
    if has(LOW_WASH, text):
        return ["low-wash", "external"], selected, "limited_washing"
    if not products and has(EXTERNAL, text):
        return ["external", "overview"], None, "external"
    if not products and not payload.product_context and has(INTERNAL, text):
        return ["internal", "overview"], None, "internal"
    if not products and (care or use):
        selected = payload.product_context
    if selected and selected in PATTERNS:
        if care and use:
            return [selected + "-use", selected + "-care"], selected, "use_and_care"
        suffix = "-care" if care else "-use"
        return [selected + suffix, "overview"], selected, "care" if care else "use"
    return ["overview", "external", "internal"], None, "discover"


async def answer(
    payload: GuideRequest,
    locale: Language,
    provider: AIProvider | None,
    limit: RateLimit,
    timeout: float,
) -> GuideResponse:
    choices, product, topic = select_topic(payload)
    keys = choices
    mode = "guidance"
    if provider and topic != "health" and limit.allow():
        try:
            async with asyncio.timeout(min(timeout, 5)):
                reply = await provider.complete(
                    [
                        {
                            "role": "system",
                            "content": (
                                'Select relevant reviewed guide IDs. Return only JSON {"ids":[...]}. '
                                "Keep the first ID and use only the given IDs. Do not generate advice."
                            ),
                        },
                        {
                            "role": "user",
                            "content": json.dumps(
                                {
                                    "topic": topic,
                                    "product": product,
                                    "options": [
                                        {"id": id_, "title": guides()[id_]["title"]["en"]} for id_ in choices
                                    ],
                                }
                            ),
                        },
                    ],
                    "prompt_json",
                )
                selection = GuideSelection.model_validate_json(reply).ids
                if selection[0] == choices[0] and set(selection) <= set(choices):
                    keys = list(dict.fromkeys(selection))
                    mode = "assisted"
        except (TimeoutError, ProviderError, ValidationError):
            pass
    return GuideResponse(
        cards=[
            GuideCard(
                title=guides()[id_]["title"][locale],
                body=guides()[id_]["body"][locale],
                source=guides()[id_]["source"],
            )
            for id_ in keys
        ],
        product_context=product,
        mode=mode,
        ai_status=mode if topic == "health" or mode == "assisted" else "provider_unavailable",
    )
