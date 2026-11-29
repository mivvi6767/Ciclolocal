from collections.abc import Sequence
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Completion:
    text: str
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    completion_id: str | None = None


class AIProvider(Protocol):
    async def complete(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> str: ...

    async def complete_with_usage(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> Completion: ...

    async def close(self) -> None: ...
