"""Generate a lightweight demo ONNX model for local testing and out-of-the-box inference.

Replace backend/model/leafsense.onnx and backend/model/fc_weights.npy by running
training/train.py followed by training/export_onnx.py on PlantVillage + PlantDoc.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper


def create_demo_model(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    # 8 feature channels from 3 RGB channels, 3x3 conv (stride 2 -> 112x112), then AvgPool 16x16 -> 7x7
    conv_w = np.zeros((8, 3, 3, 3), dtype=np.float32)
    # Channel 0: Green dominance (healthy)
    conv_w[0, 1, :, :] = 0.20
    conv_w[0, 0, :, :] = -0.10
    conv_w[0, 2, :, :] = -0.10
    # Channel 1: Red/brown warmth (early blight)
    conv_w[1, 0, :, :] = 0.20
    conv_w[1, 1, :, :] = 0.05
    conv_w[1, 2, :, :] = -0.15
    # Channel 2: Dark/low-intensity water-soaked (late blight)
    conv_w[2, :, :, :] = -0.12
    # Channel 3: Yellow-olive / pale (leaf mould)
    conv_w[3, 0, :, :] = 0.12
    conv_w[3, 1, :, :] = 0.12
    conv_w[3, 2, :, :] = -0.08
    # Channels 4-7: Edge / texture filters
    conv_w[4, 0, 1, 1] = 0.3
    conv_w[4, 0, 0, 1] = -0.15
    conv_w[4, 0, 2, 1] = -0.15
    conv_w[5, 1, 1, 1] = 0.3
    conv_w[5, 1, 1, 0] = -0.15
    conv_w[5, 1, 1, 2] = -0.15
    conv_w[6, 2, :, :] = 0.05
    conv_w[7, :, 1, 1] = 0.08

    conv_b = np.array([0.1, 0.05, 0.15, 0.05, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)

    # FC weights: [4 classes, 8 features] -> [healthy, early_blight, late_blight, leaf_mould]
    fc_w = np.array(
        [
            [2.4, -0.8, -0.6, -0.2, 0.2, 0.4, -0.3, 0.1],   # healthy
            [-0.5, 2.3, -0.2, 0.3, 0.8, 0.3, -0.2, 0.2],   # early_blight
            [-0.6, -0.3, 2.4, -0.2, 0.4, 0.5, 0.3, -0.2],  # late_blight
            [-0.3, 0.2, -0.3, 2.3, 0.2, 0.6, 0.2, 0.2],    # leaf_mould
        ],
        dtype=np.float32,
    )
    fc_b = np.array([0.1, 0.0, 0.0, 0.0], dtype=np.float32)

    nodes = [
        helper.make_node(
            "Conv",
            inputs=["input", "conv_w", "conv_b"],
            outputs=["conv_out"],
            kernel_shape=[3, 3],
            strides=[2, 2],
            pads=[1, 1, 1, 1],
        ),
        helper.make_node("Relu", inputs=["conv_out"], outputs=["relu_out"]),
        helper.make_node(
            "AveragePool",
            inputs=["relu_out"],
            outputs=["feature_maps"],
            kernel_shape=[16, 16],
            strides=[16, 16],
        ),
        helper.make_node("GlobalAveragePool", inputs=["feature_maps"], outputs=["gap_out"]),
        helper.make_node("Flatten", inputs=["gap_out"], outputs=["flat_out"], axis=1),
        helper.make_node(
            "Gemm",
            inputs=["flat_out", "fc_w", "fc_b"],
            outputs=["logits"],
            transB=1,
        ),
    ]

    graph = helper.make_graph(
        nodes=nodes,
        name="LeafSenseDemoNet",
        inputs=[helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, 224, 224])],
        outputs=[
            helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 4]),
            helper.make_tensor_value_info("feature_maps", TensorProto.FLOAT, [1, 8, 7, 7]),
        ],
        initializer=[
            numpy_helper.from_array(conv_w, name="conv_w"),
            numpy_helper.from_array(conv_b, name="conv_b"),
            numpy_helper.from_array(fc_w, name="fc_w"),
            numpy_helper.from_array(fc_b, name="fc_b"),
        ],
    )

    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    onnx.checker.check_model(model)

    onnx.save(model, str(output_dir / "leafsense.onnx"))
    np.save(str(output_dir / "fc_weights.npy"), fc_w)
    (output_dir / ".demo_model").write_text(
        "Demo ONNX model for local verification. Replace with trained EfficientNet-B0 via training/export_onnx.py.\n",
        encoding="utf-8",
    )
    print(f"Saved demo ONNX model and fc_weights.npy to {output_dir}")


if __name__ == "__main__":
    create_demo_model(Path(__file__).resolve().parent / "model")
