"""End-to-end API tests for LeafSense FastAPI backend."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main  # noqa: E402
from create_demo_onnx import create_demo_model  # noqa: E402

# Ensure demo ONNX model exists for tests
if not (BACKEND_DIR / "model" / "leafsense.onnx").exists():
    create_demo_model(BACKEND_DIR / "model")
    main.classifier._load()

client = TestClient(main.app)


def _make_image_bytes(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    arr[:, :] = rgb
    # Add slight natural texture so std_dev > 8.0
    rng = np.random.default_rng(42)
    noise = rng.integers(-20, 21, size=(height, width, 3), dtype=np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["model_loaded"] is True
    assert data["classes"] == ["healthy", "early_blight", "late_blight", "leaf_mould"]
    assert set(data["providers"].keys()) == {"gemini", "openai", "anthropic", "custom"}


def test_predict_valid_image() -> None:
    img_bytes = _make_image_bytes(224, 224, (40, 160, 50))
    res = client.post(
        "/predict",
        files={"file": ("leaf.png", img_bytes, "image/png")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["quality_ok"] is True
    assert data["heatmap"].startswith("data:image/png;base64,")
    assert abs(sum(data["probabilities"].values()) - 1.0) < 1e-2
    assert data["disease"] in {"healthy", "early_blight", "late_blight", "leaf_mould", "not_sure"}


def test_predict_small_image_fails_quality_check() -> None:
    img_bytes = _make_image_bytes(32, 32, (40, 160, 50))
    res = client.post(
        "/predict",
        files={"file": ("tiny.png", img_bytes, "image/png")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["quality_ok"] is False
    assert data["not_sure"] is True
    assert data["disease"] == "not_sure"


def test_predict_rejects_non_image() -> None:
    res = client.post(
        "/predict",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert res.status_code == 400


def test_predict_blurry_image_fails_quality_check() -> None:
    # Smooth gradient has std_dev > 8.0 but near-zero Laplacian variance (blurry)
    grad = np.linspace(40, 200, 224, dtype=np.uint8)
    arr = np.tile(grad[None, :, None], (224, 1, 3))
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    res = client.post(
        "/predict",
        files={"file": ("blurry.png", buf.getvalue(), "image/png")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["quality_ok"] is False
    assert "blurry" in data["quality_message"].lower()


def test_explain_without_key_en_and_hi(monkeypatch) -> None:
    monkeypatch.setenv("LEAFSENSE_ALLOW_ENV_KEYS", "false")
    for lang in ("en", "hi"):
        res = client.post(
            "/explain",
            json={"disease": "early_blight", "language": lang},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["used_llm"] is False
        assert data["language"] == lang
        assert len(data["sources"]) >= 2
        assert "[EB1]" in data["advice"]


def test_explain_with_byok_providers(monkeypatch) -> None:
    from llm_providers import PROVIDERS

    for provider_name, model_name, extra in (
        ("gemini", "gemini-2.5-flash", {}),
        ("openai", "gpt-4o-mini", {}),
        ("anthropic", "claude-sonnet-4-20250514", {}),
        ("custom", "my-custom-model-v2", {"base_url": "https://api.groq.com/openai/v1"}),
    ):
        captured = {}

        async def fake_generate(self, prompt: str, api_key: str, model=None, base_url=None, timeout: float = 25.0) -> str:
            captured["provider"] = self.name
            captured["model"] = model
            captured["base_url"] = base_url
            captured["api_key"] = api_key
            return f"Explained by {self.name} ({model}) [EB1]."

        monkeypatch.setattr(type(PROVIDERS[provider_name]), "generate", fake_generate)

        res = client.post(
            "/explain",
            headers={"X-LLM-Key": f"secret-{provider_name}"},
            json={
                "disease": "early_blight",
                "language": "en",
                "provider": provider_name,
                "model": model_name,
                **extra,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["used_llm"] is True
        assert data["provider"] == provider_name
        assert data["model"] == model_name
        assert f"Explained by {provider_name}" in data["advice"]
        assert captured["api_key"] == f"secret-{provider_name}"
        if provider_name == "custom":
            assert captured["base_url"] == "https://api.groq.com/openai/v1"


def test_explain_custom_requires_valid_base_url(monkeypatch) -> None:
    monkeypatch.setenv("CUSTOM_LLM_BASE_URL", "")
    res = client.post(
        "/explain",
        headers={"X-LLM-Key": "secret-custom"},
        json={
            "disease": "early_blight",
            "language": "en",
            "provider": "custom",
            "model": "llama-3.3-70b-versatile",
            "base_url": "ftp://invalid-url",
        },
    )
    assert res.status_code == 400


def test_explain_env_key_fallback_for_local_testing(monkeypatch) -> None:
    from llm_providers import PROVIDERS

    monkeypatch.setenv("LEAFSENSE_ALLOW_ENV_KEYS", "true")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-claude-key")
    captured = {}

    async def fake_generate(self, prompt: str, api_key: str, model=None, base_url=None, timeout: float = 25.0) -> str:
        captured["api_key"] = api_key
        return "Claude env test [EB1]."

    monkeypatch.setattr(type(PROVIDERS["anthropic"]), "generate", fake_generate)

    res = client.post(
        "/explain",
        json={
            "disease": "early_blight",
            "language": "en",
            "provider": "anthropic",
            "model": "claude-3-5-haiku-20241022",
        },
    )
    assert res.status_code == 200
    assert res.json()["used_llm"] is True
    assert captured["api_key"] == "env-claude-key"


def test_explain_invalid_disease() -> None:
    res = client.post(
        "/explain",
        json={"disease": "rust", "language": "en"},
    )
    assert res.status_code == 400
