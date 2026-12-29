"""Export trained timm model to dual-output ONNX (logits + spatial feature_maps) + fc_weights.npy,
and verify ONNX Runtime predictions match PyTorch.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
import timm
import torch
import torch.nn as nn

from dataset import CLASSES


class LeafSenseExportWrapper(nn.Module):
    """Wraps a timm backbone to emit both classification logits and final spatial feature maps."""

    def __init__(self, backbone: nn.Module) -> None:
        super().__init__()
        self.backbone = backbone

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        features = self.backbone.forward_features(x)
        logits = self.backbone.forward_head(features)
        return logits, features


def export_model(ckpt_path: Path, out_dir: Path) -> None:
    ckpt = torch.load(ckpt_path, map_location="cpu")
    arch = ckpt["arch"]
    base_model = timm.create_model(arch, pretrained=False, num_classes=len(CLASSES))
    base_model.load_state_dict(ckpt["state_dict"])
    base_model.eval()

    # Extract classifier weights for Class Activation Map (CAM)
    classifier_layer = base_model.get_classifier()
    fc_weights = classifier_layer.weight.detach().cpu().numpy().astype(np.float32)

    wrapper = LeafSenseExportWrapper(base_model).eval()
    dummy = torch.randn(1, 3, 224, 224)

    out_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = out_dir / "leafsense.onnx"
    fc_path = out_dir / "fc_weights.npy"

    torch.onnx.export(
        wrapper,
        dummy,
        str(onnx_path),
        input_names=["input"],
        output_names=["logits", "feature_maps"],
        opset_version=17,
        dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}, "feature_maps": {0: "batch"}},
    )
    np.save(str(fc_path), fc_weights)

    demo_marker = out_dir / ".demo_model"
    if demo_marker.exists():
        demo_marker.unlink()

    # Verify ONNX Runtime matches PyTorch
    with torch.no_grad():
        pt_logits, pt_fmap = wrapper(dummy)

    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    ort_logits, ort_fmap = session.run(None, {"input": dummy.numpy()})

    np.testing.assert_allclose(pt_logits.numpy(), ort_logits, rtol=1e-3, atol=1e-4)
    np.testing.assert_allclose(pt_fmap.numpy(), ort_fmap, rtol=1e-3, atol=1e-4)
    print(f"Verified ONNX export matches PyTorch! Saved to {onnx_path} and {fc_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ckpt", type=Path, default=Path("training/checkpoints/best_model.pth"))
    parser.add_argument("--out-dir", type=Path, default=Path("backend/model"))
    args = parser.parse_args()
    export_model(args.ckpt, args.out_dir)
