from collections.abc import Sequence

from app.ai.provider import Completion, Message, ProviderError


class MockProvider:
    def __init__(self, *replies: str | Completion | Exception):
        self.replies = iter(replies)
        self.calls: list[tuple[list[Message], str]] = []

    async def complete(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> str:
        return (await self.complete_with_usage(
            messages, mode, max_output_tokens=max_output_tokens, interactive=interactive,
        )).text

    async def complete_with_usage(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> Completion:
        self.calls.append((list(messages), mode))
        reply = next(self.replies, ProviderError())
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, Completion) else Completion(reply)

    async def close(self) -> None:
        return None
