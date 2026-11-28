from collections.abc import Sequence
from typing import Protocol, TypedDict


class Message(TypedDict):
    role: str
    content: str


class ProviderError(Exception):
    pass


class StructuredModeUnsupported(ProviderError):
    pass


class AIProvider(Protocol):
    async def complete(self, messages: Sequence[Message], mode: str) -> str: ...

    async def close(self) -> None: ...
