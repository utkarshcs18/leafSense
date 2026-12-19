"""Custom OpenAI-compatible LLM provider (Groq, OpenRouter, Together, Ollama, vLLM, etc.)."""

from __future__ import annotations

from typing import Optional

from .base import BaseLLMProvider, post_openai_compatible


class CustomOpenAICompatibleProvider(BaseLLMProvider):
    name = "custom"
    default_model = "llama-3.3-70b-versatile"
    suggested_models = [
        "llama-3.3-70b-versatile",
        "meta-llama/llama-3.3-70b-instruct",
        "qwen2.5:7b",
    ]

    async def generate(
        self,
        prompt: str,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 25.0,
    ) -> str:
        chosen_base = (base_url or "").strip().rstrip("/")
        if not chosen_base:
            raise ValueError(
                "A Base URL is required for the custom OpenAI-compatible provider (e.g. https://api.groq.com/openai/v1)."
            )
        if not (chosen_base.startswith("http://") or chosen_base.startswith("https://")):
            raise ValueError("Custom Base URL must start with http:// or https://.")

        chosen_model = (model or "").strip()
        if not chosen_model:
            raise ValueError("A model name/version is required for the custom provider.")

        endpoint_url = (
            chosen_base
            if chosen_base.endswith("/chat/completions")
            else f"{chosen_base}/chat/completions"
        )
        return await post_openai_compatible(
            endpoint_url=endpoint_url,
            api_key=api_key,
            model=chosen_model,
            prompt=prompt,
            timeout=timeout,
        )
