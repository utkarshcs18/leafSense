"""Registry of separate LLM provider implementations."""

from __future__ import annotations

from typing import Dict

from .anthropic_provider import AnthropicProvider
from .base import BaseLLMProvider
from .custom_provider import CustomOpenAICompatibleProvider
from .gemini import GeminiProvider
from .openai_provider import OpenAIProvider

PROVIDERS: Dict[str, BaseLLMProvider] = {
    "gemini": GeminiProvider(),
    "openai": OpenAIProvider(),
    "anthropic": AnthropicProvider(),
    "custom": CustomOpenAICompatibleProvider(),
}

SUPPORTED_PROVIDERS: Dict[str, list[str]] = {
    name: provider.suggested_models for name, provider in PROVIDERS.items()
}


def get_provider(name: str) -> BaseLLMProvider:
    provider = PROVIDERS.get(name)
    if provider is None:
        raise ValueError(f"Unsupported provider: {name}. Choose from {list(PROVIDERS.keys())}.")
    return provider
