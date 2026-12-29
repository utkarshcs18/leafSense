"""Passage retrieval and BYOK / local-test LLM explanation coordinator."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from dotenv import load_dotenv

from llm_providers import SUPPORTED_PROVIDERS, get_provider

# Load backend/.env if present (useful for local testing; ignored by git)
load_dotenv(Path(__file__).resolve().parent / ".env")

PASSAGES_PATH = Path(__file__).resolve().parent / "passages" / "disease_passages.json"

Provider = Literal["gemini", "openai", "anthropic", "custom"]
Language = Literal["en", "hi"]

_ENV_KEY_MAP = {
    "gemini": "GEMINI_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "custom": "CUSTOM_LLM_API_KEY",
}


def load_passages() -> Dict[str, Any]:
    with PASSAGES_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def retrieve_passages(disease: str, language: Language) -> tuple[str, List[Dict[str, str]]]:
    """Return display name and cited passages for the predicted disease."""
    data = load_passages()
    entry = data.get(disease) or data["not_sure"]
    display_name = entry["display_name_hi"] if language == "hi" else entry["display_name_en"]
    text_key = "text_hi" if language == "hi" else "text_en"

    passages = [
        {
            "id": p["id"],
            "source": p["source"],
            "url": p["url"],
            "text": p[text_key],
        }
        for p in entry["passages"]
    ]
    return display_name, passages


def _build_prompt(disease_name: str, language: Language, passages: List[Dict[str, str]]) -> str:
    lang_label = "Hindi (Devanagari script)" if language == "hi" else "English"
    sources_block = "\n".join(
        f"[{p['id']}] ({p['source']}): {p['text']}" for p in passages
    )
    return (
        f"You are an agricultural extension assistant for LeafSense.\n"
        f"Diagnosis from image classifier: {disease_name}\n"
        f"Target response language: {lang_label}\n\n"
        f"Rules:\n"
        f"1. Explain the diagnosis and practical next steps using ONLY the retrieved passages below.\n"
        f"2. Cite passage IDs inline like [EB1] or [H1] for every claim.\n"
        f"3. Do NOT invent chemical dosages or facts outside the passages.\n"
        f"4. End with a brief reminder to consult a local Krishi Vigyan Kendra (KVK) or agriculture officer before spraying.\n"
        f"5. Keep the response concise (3-5 bullet points or short paragraphs) in {lang_label}.\n\n"
        f"Retrieved Passages:\n{sources_block}"
    )


def build_fallback_advice(disease_name: str, language: Language, passages: List[Dict[str, str]]) -> str:
    """Structured explanation returned when no BYOK LLM key is provided."""
    if language == "hi":
        header = f"पहचान: {disease_name}\n(बिना LLM कुंजी के सीधे संदर्भ अंश दिखाए जा रहे हैं)"
        disclaimer = "नोट: किसी भी दवा के छिड़काव से पहले नजदीकी कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से सलाह लें।"
    else:
        header = f"Diagnosis: {disease_name}\n(Showing retrieved extension passages directly — add your own LLM key for a tailored summary.)"
        disclaimer = "Note: Confirm with a local agriculture officer or Krishi Vigyan Kendra (KVK) before spraying anything."

    bullets = "\n".join(f"- [{p['id']}] {p['text']}" for p in passages)
    return f"{header}\n\n{bullets}\n\n{disclaimer}"


def _resolve_testing_env_key(provider_name: str) -> str:
    """Optional fallback to backend/.env keys only when LEAFSENSE_ALLOW_ENV_KEYS=true."""
    if os.getenv("LEAFSENSE_ALLOW_ENV_KEYS", "false").lower() != "true":
        return ""
    env_var = _ENV_KEY_MAP.get(provider_name, "")
    return os.getenv(env_var, "").strip() if env_var else ""


async def generate_explanation(
    disease: str,
    language: Language,
    provider: Optional[Provider] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Retrieve passages and optionally summarize them with the chosen LLM provider."""
    display_name, passages = retrieve_passages(disease, language)

    chosen_provider_name: Provider = provider or "gemini"
    cleaned_key = (api_key or "").strip() or _resolve_testing_env_key(chosen_provider_name)

    if not cleaned_key:
        return {
            "disease": disease,
            "display_name": display_name,
            "language": language,
            "used_llm": False,
            "provider": None,
            "model": None,
            "advice": build_fallback_advice(display_name, language, passages),
            "sources": passages,
        }

    provider_impl = get_provider(chosen_provider_name)
    chosen_model = (model or "").strip()
    if chosen_provider_name == "custom":
        chosen_model = chosen_model or os.getenv("CUSTOM_LLM_MODEL", "").strip() or provider_impl.default_model
        base_url = (base_url or "").strip() or os.getenv("CUSTOM_LLM_BASE_URL", "").strip()
    else:
        chosen_model = chosen_model or provider_impl.default_model

    prompt = _build_prompt(display_name, language, passages)
    advice = await provider_impl.generate(
        prompt=prompt,
        api_key=cleaned_key,
        model=chosen_model,
        base_url=base_url,
    )

    return {
        "disease": disease,
        "display_name": display_name,
        "language": language,
        "used_llm": True,
        "provider": chosen_provider_name,
        "model": chosen_model,
        "advice": advice,
        "sources": passages,
    }
