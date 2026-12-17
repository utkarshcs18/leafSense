"""Google Gemini LLM provider."""

from __future__ import annotations

from typing import Optional

import httpx

from .base import BaseLLMProvider


class GeminiProvider(BaseLLMProvider):
    name = "gemini"
    default_model = "gemini-2.5-flash"
    suggested_models = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-pro"]

    async def generate(
        self,
        prompt: str,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 25.0,
    ) -> str:
        chosen_model = (model or "").strip() or self.default_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent"

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 600},
                },
            )
            resp.raise_for_status()
            payload = resp.json()

        candidates = payload.get("candidates") or []
        if not candidates:
            raise ValueError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()
