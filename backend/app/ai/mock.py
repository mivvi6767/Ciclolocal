from collections.abc import Sequence

from app.ai.provider import Message, ProviderError


class MockProvider:
    def __init__(self, *replies: str | Exception):
        self.replies = iter(replies)
        self.calls: list[tuple[list[Message], str]] = []

    async def complete(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> str:
        self.calls.append((list(messages), mode))
        reply = next(self.replies, ProviderError())
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def close(self) -> None:
        return None
