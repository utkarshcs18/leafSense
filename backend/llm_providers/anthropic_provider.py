"""Anthropic Claude LLM provider."""

from __future__ import annotations

from typing import Optional

import httpx

from .base import BaseLLMProvider


class AnthropicProvider(BaseLLMProvider):
    name = "anthropic"
    default_model = "claude-sonnet-4-20250514"
    suggested_models = [
        "claude-sonnet-4-20250514",
        "claude-3-5-haiku-20241022",
        "claude-3-7-sonnet-20250219",
    ]

    async def generate(
        self,
        prompt: str,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 25.0,
    ) -> str:
        chosen_model = (model or "").strip() or self.default_model
        url = "https://api.anthropic.com/v1/messages"

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                url,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": chosen_model,
                    "max_tokens": 600,
                    "temperature": 0.2,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            payload = resp.json()

        content_blocks = payload.get("content") or []
        if not content_blocks:
            raise ValueError("Anthropic returned no content blocks.")
        texts = [block.get("text", "") for block in content_blocks if block.get("type") == "text"]
        return "".join(texts).strip()
