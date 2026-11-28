import asyncio
import json
import time
from collections import deque
from threading import Lock

from pydantic import ValidationError

from app.ai.provider import AIProvider, Message, ProviderError, StructuredModeUnsupported
from app.config import Settings
from app.errors import message
from app.schemas import ChatResult, Extraction

SAMPLE_PROMPTS = frozenset(
    {
        "Demo: Busco 8 toallas desechables en Santa Cruz y tengo ₡2.000.",
        "Demo: I need 8 disposable pads in Santa Cruz and have ₡2,000.",
        "Demo: Busco 4 toallas reutilizables en Nicoya y tengo agua, jabón y un lugar privado para secarlas.",
        "Demo: I need 4 reusable pads in Nicoya and have water, soap and a private place to dry them.",
    }
)
SYSTEM = (
    "Extract only explicitly stated preferences from the fictional sentence. "
    "Return only a JSON object matching this schema, filling unstated values with null. "
    "Never infer medical information, give advice, or output extra fields. "
    + json.dumps(Extraction.model_json_schema())
)


class RateLimit:
    def __init__(self, maximum: int = 30):
        self.maximum = maximum
        self.recent: deque[float] = deque()
        self.lock = Lock()

    def allow(self) -> bool:
        now = time.monotonic()
        with self.lock:
            while self.recent and self.recent[0] <= now - 60:
                self.recent.popleft()
            if len(self.recent) >= self.maximum:
                return False
            self.recent.append(now)
            return True


async def assist(
    provider: AIProvider | None,
    settings: Settings,
    limit: RateLimit,
    text: str,
    locale: str,
) -> ChatResult:
    fallback = ChatResult(status="manual", message=message("ai_manual", locale))
    if provider is None or text not in SAMPLE_PROMPTS or not limit.allow():
        return fallback

    messages: list[Message] = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    mode = settings.ai_structured_output
    try:
        async with asyncio.timeout(settings.ai_timeout_seconds):
            try:
                result = await provider.complete(messages, mode)
            except StructuredModeUnsupported:
                mode = "prompt_json"
                result = await provider.complete(messages, mode)
            try:
                extracted = Extraction.model_validate_json(result)
            except ValidationError:
                correction: Message = {
                    "role": "user",
                    "content": "Retry using valid JSON and exactly the schema.",
                }
                result = await provider.complete([*messages, correction], mode)
                extracted = Extraction.model_validate_json(result)
    except (TimeoutError, ProviderError, ValidationError):
        return fallback
    return ChatResult(status="extracted", preferences=extracted, message=message("ai_extracted", locale))
