from collections.abc import Sequence

from openai import AsyncOpenAI, BadRequestError, OpenAIError

from app.ai.provider import Message, ProviderError, StructuredModeUnsupported
from app.config import Settings
from app.schemas import Extraction


class OpenAICompatible:
    def __init__(self, settings: Settings):
        self.model = settings.ai_model
        self.max_output_tokens = settings.ai_max_output_tokens
        self.client = AsyncOpenAI(
            base_url=settings.ai_base_url,
            api_key=settings.ai_api_key.get_secret_value(),
            timeout=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
        )

    async def complete(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> str:
        options = {}
        if mode == "json_object":
            options["response_format"] = {"type": "json_object"}
        elif mode == "json_schema":
            options["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "preferences",
                    "schema": Extraction.model_json_schema(),
                    "strict": True,
                },
            }

        try:
            client = self.client.with_options(max_retries=0) if interactive else self.client
            response = await client.chat.completions.create(
                model=self.model,
                messages=list(messages),
                max_tokens=min(max_output_tokens or self.max_output_tokens, self.max_output_tokens),
                **options,
            )
        except BadRequestError:
            if options:
                raise StructuredModeUnsupported() from None
            raise ProviderError() from None
        except OpenAIError:
            raise ProviderError() from None

        if not response.choices or not response.choices[0].message.content:
            raise ProviderError()
        return response.choices[0].message.content

    async def close(self) -> None:
        await self.client.close()
