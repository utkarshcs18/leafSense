"""ONNX Runtime inference, image quality checks, and Class Activation Map (CAM) generation."""

from __future__ import annotations

import base64
import io
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

CLASSES: List[str] = ["healthy", "early_blight", "late_blight", "leaf_mould"]
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)
INPUT_SIZE = (224, 224)
CONFIDENCE_THRESHOLD = float(os.getenv("LEAFSENSE_CONFIDENCE_THRESHOLD", "0.60"))
MARGIN_THRESHOLD = float(os.getenv("LEAFSENSE_MARGIN_THRESHOLD", "0.15"))
BLUR_VARIANCE_THRESHOLD = float(os.getenv("LEAFSENSE_BLUR_THRESHOLD", "12.0"))


@dataclass
class PredictionResult:
    disease: str
    confidence: float
    not_sure: bool
    probabilities: Dict[str, float]
    heatmap_data_url: str
    quality_ok: bool
    quality_message: str


def check_image_quality(image: Image.Image) -> Tuple[bool, str]:
    """Run basic quality checks before running disease classification."""
    width, height = image.size
    if width < 64 or height < 64:
        return False, "Image resolution is too small (minimum 64x64 pixels). Please upload a clearer close-up photo."

    rgb = image.convert("RGB")
    arr = np.asarray(rgb, dtype=np.float32)

    mean_brightness = float(arr.mean())
    if mean_brightness < 15.0:
        return False, "Photo is too dark. Please take a photo in brighter natural light."
    if mean_brightness > 245.0:
        return False, "Photo is overexposed or blank. Please take a clearer photo of the leaf."

    std_dev = float(arr.std())
    if std_dev < 8.0:
        return False, "Photo appears uniform or blank. Please focus clearly on a single tomato leaf."

    # Edge/blur check via discrete Laplacian variance on resized grayscale
    gray = np.asarray(rgb.resize((224, 224), Image.Resampling.BILINEAR).convert("L"), dtype=np.float32)
    laplacian = (
        -4.0 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )
    if float(np.var(laplacian)) < BLUR_VARIANCE_THRESHOLD:
        return False, "Photo looks too blurry. Hold the camera steady and tap to focus on the leaf."

    return True, "OK"


def preprocess_image(image: Image.Image) -> np.ndarray:
    """Resize and normalize an RGB image into NCHW float32 tensor."""
    resized = image.convert("RGB").resize(INPUT_SIZE, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    arr = np.transpose(arr, (2, 0, 1))[None, ...]  # [1, 3, H, W]
    return (arr - IMAGENET_MEAN) / IMAGENET_STD


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exp_vals = np.exp(shifted)
    return exp_vals / np.sum(exp_vals)


def _apply_jet_colormap(cam_norm: np.ndarray) -> np.ndarray:
    """Map [0, 1] 2D array to RGB uint8 heatmap without matplotlib dependency."""
    r = np.clip(1.5 - np.abs(4.0 * cam_norm - 3.0), 0.0, 1.0)
    g = np.clip(1.5 - np.abs(4.0 * cam_norm - 2.0), 0.0, 1.0)
    b = np.clip(1.5 - np.abs(4.0 * cam_norm - 1.0), 0.0, 1.0)
    rgb = np.stack([r, g, b], axis=-1)
    return (rgb * 255.0).astype(np.uint8)


def generate_cam_overlay(
    original_image: Image.Image,
    feature_maps: np.ndarray,
    fc_weights: Optional[np.ndarray],
    class_idx: int,
    alpha: float = 0.45,
) -> str:
    """Compute a Class Activation Map overlay and return it as a base64 PNG data URL."""
    fmap = feature_maps[0]  # [C, H, W]
    if fc_weights is not None and fc_weights.shape[1] == fmap.shape[0]:
        weights = fc_weights[class_idx]
        cam = np.tensordot(weights, fmap, axes=(0, 0))
    else:
        cam = np.mean(fmap, axis=0)

    cam = np.maximum(cam, 0.0)
    cam_max = float(np.max(cam))
    if cam_max > 1e-8:
        cam = (cam - float(np.min(cam))) / (cam_max - float(np.min(cam)) + 1e-8)
    else:
        cam = np.zeros_like(cam)

    # Resize CAM to display size (max 512px on longest side to keep payload small)
    orig_rgb = original_image.convert("RGB")
    orig_rgb.thumbnail((512, 512), Image.Resampling.BILINEAR)
    disp_w, disp_h = orig_rgb.size

    cam_img = Image.fromarray((cam * 255.0).astype(np.uint8), mode="L").resize(
        (disp_w, disp_h), Image.Resampling.BICUBIC
    )
    cam_resized = np.asarray(cam_img, dtype=np.float32) / 255.0
    heatmap_rgb = _apply_jet_colormap(cam_resized)

    base_arr = np.asarray(orig_rgb, dtype=np.float32)
    blended = (1.0 - alpha) * base_arr + alpha * heatmap_rgb.astype(np.float32)
    blended_img = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), mode="RGB")

    buf = io.BytesIO()
    blended_img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


class LeafClassifier:
    """ONNX Runtime wrapper for tomato leaf disease classification + CAM heatmap."""

    def __init__(
        self,
        model_path: Path,
        fc_weights_path: Optional[Path] = None,
        confidence_threshold: float = CONFIDENCE_THRESHOLD,
    ) -> None:
        self.model_path = model_path
        self.fc_weights_path = fc_weights_path
        self.confidence_threshold = confidence_threshold
        self.session: Optional[ort.InferenceSession] = None
        self.fc_weights: Optional[np.ndarray] = None
        self.is_demo_model: bool = False
        self._load()

    def _load(self) -> None:
        if self.model_path.exists():
            self.session = ort.InferenceSession(
                str(self.model_path),
                providers=["CPUExecutionProvider"],
            )
            self.is_demo_model = (self.model_path.parent / ".demo_model").exists()
        if self.fc_weights_path and self.fc_weights_path.exists():
            self.fc_weights = np.load(str(self.fc_weights_path)).astype(np.float32)

    @property
    def is_loaded(self) -> bool:
        return self.session is not None

    def predict(self, image: Image.Image) -> PredictionResult:
        image = ImageOps.exif_transpose(image)
        quality_ok, quality_msg = check_image_quality(image)
        if not quality_ok:
            return PredictionResult(
                disease="not_sure",
                confidence=0.0,
                not_sure=True,
                probabilities={cls: 0.0 for cls in CLASSES},
                heatmap_data_url="",
                quality_ok=False,
                quality_message=quality_msg,
            )

        if self.session is None:
            raise RuntimeError(
                f"ONNX model not found at {self.model_path}. Run training/export_onnx.py or backend/create_demo_onnx.py."
            )

        input_tensor = preprocess_image(image)
        input_name = self.session.get_inputs()[0].name
        outputs = self.session.run(None, {input_name: input_tensor})

        logits = np.asarray(outputs[0], dtype=np.float32).reshape(-1)
        probs = _softmax(logits)

        if len(outputs) > 1:
            feature_maps = np.asarray(outputs[1], dtype=np.float32)
        else:
            # Fallback spatial map if single-output ONNX is used
            feature_maps = np.ones((1, 1, 7, 7), dtype=np.float32)

        pred_idx = int(np.argmax(probs))
        sorted_probs = np.sort(probs)[::-1]
        confidence = float(sorted_probs[0])
        margin = float(sorted_probs[0] - sorted_probs[1]) if len(sorted_probs) > 1 else confidence
        not_sure = confidence < self.confidence_threshold or margin < MARGIN_THRESHOLD
        predicted_disease = "not_sure" if not_sure else CLASSES[pred_idx]

        heatmap_url = generate_cam_overlay(
            original_image=image,
            feature_maps=feature_maps,
            fc_weights=self.fc_weights,
            class_idx=pred_idx,
        )

        return PredictionResult(
            disease=predicted_disease,
            confidence=round(confidence, 4),
            not_sure=not_sure,
            probabilities={cls: round(float(probs[i]), 4) for i, cls in enumerate(CLASSES)},
            heatmap_data_url=heatmap_url,
            quality_ok=True,
            quality_message="OK",
        )
