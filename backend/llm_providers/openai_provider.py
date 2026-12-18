"""OpenAI LLM provider."""

from __future__ import annotations

from typing import Optional

from .base import BaseLLMProvider, post_openai_compatible


class OpenAIProvider(BaseLLMProvider):
    name = "openai"
    default_model = "gpt-4o-mini"
    suggested_models = ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"]

    async def generate(
        self,
        prompt: str,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 25.0,
    ) -> str:
        chosen_model = (model or "").strip() or self.default_model
        return await post_openai_compatible(
            endpoint_url="https://api.openai.com/v1/chat/completions",
            api_key=api_key,
            model=chosen_model,
            prompt=prompt,
            timeout=timeout,
        )
