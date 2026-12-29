"""Dataset utilities: group-aware splitting (same leaf stays in one split) and transforms."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image
from torchvision import datasets, transforms

CLASSES: List[str] = ["healthy", "early_blight", "late_blight", "leaf_mould"]
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def build_transforms(img_size: int = 224) -> Tuple[transforms.Compose, transforms.Compose]:
    """Training augmentation (for field robustness) and deterministic eval transforms."""
    train_tf = transforms.Compose(
        [
            transforms.RandomResizedCrop(img_size, scale=(0.75, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(p=0.2),
            transforms.RandomRotation(20),
            transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.25, hue=0.05),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    return train_tf, eval_tf


def _leaf_group_id(path: Path) -> str:
    """Derive a leaf group key from filename prefix (e.g. PlantVillage UUIDs or leaf_01_a.jpg -> leaf_01)."""
    stem = path.stem
    if "_copy" in stem:
        stem = stem.split("_copy")[0]
    parts = stem.split("_")
    return "_".join(parts[:2]) if len(parts) > 2 else stem


def split_dataset(
    raw_dir: Path,
    out_dir: Path,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
) -> Dict[str, int]:
    """Split raw/<class>/*.jpg into train/val/test_lab keeping same-leaf images together."""
    counts = {"train": 0, "val": 0, "test_lab": 0}
    for cls in CLASSES:
        cls_dir = raw_dir / cls
        if not cls_dir.exists():
            continue
        files = [p for p in cls_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
        for img_path in files:
            # Verify readable image before copying
            try:
                with Image.open(img_path) as im:
                    im.verify()
            except Exception:
                continue

            group_key = f"{cls}/{_leaf_group_id(img_path)}"
            bucket = int(hashlib.md5(group_key.encode("utf-8")).hexdigest(), 16) % 1000 / 1000.0
            if bucket < test_ratio:
                split = "test_lab"
            elif bucket < test_ratio + val_ratio:
                split = "val"
            else:
                split = "train"

            dest_dir = out_dir / split / cls
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img_path, dest_dir / img_path.name)
            counts[split] += 1
    return counts


def load_imagefolder(split_dir: Path, transform: transforms.Compose) -> datasets.ImageFolder:
    return datasets.ImageFolder(root=str(split_dir), transform=transform)
