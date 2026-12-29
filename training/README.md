# LeafSense Training Pipeline (Colab / Kaggle / Local GPU)

1. **Download datasets** into `data/raw/` (ignored by git):
   - **PlantVillage** (lab images) -> `data/raw/plantvillage/`
   - **PlantDoc** (field images) -> `data/raw/plantdoc/train` and `data/raw/plantdoc/test`

2. **Install training dependencies**:
   ```bash
   pip install -r training/requirements.txt
   ```

3. **Prepare & split data** (group-aware split + held-out `test_field`):
   ```bash
   python training/prepare_data.py
   ```

4. **Train EfficientNet-B0** (or compare `mobilenetv3_large_100`):
   ```bash
   python training/train.py --arch efficientnet_b0 --epochs 12 --batch-size 32
   ```

5. **Export to ONNX & verify PyTorch parity**:
   ```bash
   python training/export_onnx.py --ckpt training/checkpoints/best_model.pth --out-dir backend/model
   ```
   This replaces `backend/model/leafsense.onnx` and `backend/model/fc_weights.npy` and removes `.demo_model`.
