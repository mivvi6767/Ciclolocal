from collections.abc import Sequence

from openai import AsyncOpenAI, BadRequestError, OpenAIError

from app.ai.provider import Completion, Message, ProviderError, StructuredModeUnsupported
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
        result = await self.complete_with_usage(
            messages, mode, max_output_tokens=max_output_tokens, interactive=interactive,
        )
        if not result.text:
            raise ProviderError()
        return result.text

    async def complete_with_usage(
        self, messages: Sequence[Message], mode: str, *, max_output_tokens: int | None = None,
        interactive: bool = False,
    ) -> Completion:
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

        usage = response.usage
        return Completion(
            text=(response.choices[0].message.content or "") if response.choices else "",
            model=response.model,
            input_tokens=usage.prompt_tokens if usage else None,
            output_tokens=usage.completion_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
            completion_id=response.id,
        )

    async def close(self) -> None:
        await self.client.close()
