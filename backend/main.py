"""FastAPI backend for LeafSense: tomato leaf disease detection + BYOK GenAI explanation."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Dict, List, Optional

import httpx
from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from inference import CLASSES, LeafClassifier
from llm import SUPPORTED_PROVIDERS, Language, Provider, generate_explanation

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("LEAFSENSE_MODEL_PATH", str(BASE_DIR / "model" / "leafsense.onnx")))
FC_WEIGHTS_PATH = Path(
    os.getenv("LEAFSENSE_FC_WEIGHTS_PATH", str(BASE_DIR / "model" / "fc_weights.npy"))
)
MAX_UPLOAD_BYTES = int(os.getenv("LEAFSENSE_MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))

app = FastAPI(
    title="LeafSense API",
    description="Tomato leaf disease classifier with ONNX CAM heatmaps and BYOK cited advice.",
    version="1.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

classifier = LeafClassifier(model_path=MODEL_PATH, fc_weights_path=FC_WEIGHTS_PATH)


class PredictResponse(BaseModel):
    disease: str
    confidence: float
    not_sure: bool
    probabilities: Dict[str, float]
    heatmap: str
    quality_ok: bool
    quality_message: str
    demo_model: bool


class ExplainRequest(BaseModel):
    disease: str = Field(..., description="Predicted class or 'not_sure'")
    language: Language = Field(default="en", description="Response language: 'en' or 'hi'")
    provider: Optional[Provider] = Field(
        default="gemini",
        description="LLM provider: gemini, openai, anthropic, or custom",
    )
    model: Optional[str] = Field(default=None, description="Model name/version for the selected provider")
    base_url: Optional[str] = Field(
        default=None,
        description="OpenAI-compatible base URL (used when provider='custom')",
    )


class SourcePassage(BaseModel):
    id: str
    source: str
    url: str
    text: str


class ExplainResponse(BaseModel):
    disease: str
    display_name: str
    language: Language
    used_llm: bool
    provider: Optional[str]
    model: Optional[str]
    advice: str
    sources: List[SourcePassage]


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "model_loaded": classifier.is_loaded,
        "demo_model": classifier.is_demo_model,
        "classes": CLASSES,
        "providers": SUPPORTED_PROVIDERS,
    }


@app.post("/predict", response_model=PredictResponse)
async def predict(file: UploadFile = File(...)) -> PredictResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image file (JPEG, PNG, or WebP).")

    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 10 MB upload limit.")

    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Could not decode image file. Please try another photo.")

    try:
        result = classifier.predict(image)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    return PredictResponse(
        disease=result.disease,
        confidence=result.confidence,
        not_sure=result.not_sure,
        probabilities=result.probabilities,
        heatmap=result.heatmap_data_url,
        quality_ok=result.quality_ok,
        quality_message=result.quality_message,
        demo_model=classifier.is_demo_model,
    )


@app.post("/explain", response_model=ExplainResponse)
async def explain(
    body: ExplainRequest,
    x_llm_key: Optional[str] = Header(default=None, alias="X-LLM-Key"),
) -> ExplainResponse:
    valid_diseases = set(CLASSES) | {"not_sure"}
    if body.disease not in valid_diseases:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown disease '{body.disease}'. Expected one of {sorted(valid_diseases)}.",
        )

    try:
        payload = await generate_explanation(
            disease=body.disease,
            language=body.language,
            provider=body.provider,
            model=body.model,
            base_url=body.base_url,
            api_key=x_llm_key,
        )
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            raise HTTPException(status_code=401, detail="Your LLM API key was rejected by the provider.")
        if status == 429:
            raise HTTPException(status_code=429, detail="LLM provider rate limit reached. Please wait or try another model.")
        raise HTTPException(status_code=502, detail=f"LLM provider returned HTTP {status}.")
    except httpx.RequestError:
        raise HTTPException(status_code=504, detail="Could not reach the selected LLM provider.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return ExplainResponse(**payload)
