"""Shared base types and OpenAI-compatible HTTP helper for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

import httpx


class BaseLLMProvider(ABC):
    """Base interface for all BYOK / env-tested LLM providers."""

    name: str
    default_model: str
    suggested_models: list[str]

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 25.0,
    ) -> str:
        """Generate an explanation from the given prompt using the provider API."""


async def post_openai_compatible(
    endpoint_url: str,
    api_key: str,
    model: str,
    prompt: str,
    timeout: float = 25.0,
) -> str:
    """Shared helper for OpenAI and OpenAI-compatible chat completion endpoints."""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(
            endpoint_url,
            headers=headers,
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "max_tokens": 600,
            },
        )
        resp.raise_for_status()
        payload = resp.json()

    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("LLM provider returned no choices.")
    content = choices[0].get("message", {}).get("content", "")
    return content.strip()
