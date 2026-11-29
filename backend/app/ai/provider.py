from collections.abc import Sequence
from typing import Protocol, TypedDict

EVIDENCE_CHOICE_SECONDS = 18
EVIDENCE_CHOICE_TOKENS = 512


class Message(TypedDict):
    role: str
    content: str


class ProviderError(Exception):
    pass


class StructuredModeUnsupported(ProviderError):
    pass


class AIProvider(Protocol):
    async def complete(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> str: ...

    async def close(self) -> None: ...
