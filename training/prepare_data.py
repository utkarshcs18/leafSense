"""Prepare PlantVillage (lab) and PlantDoc (field) datasets into LeafSense's 4 classes."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from dataset import CLASSES, split_dataset

# Map common PlantVillage and PlantDoc folder names to LeafSense canonical classes
FOLDER_ALIASES = {
    "Tomato_healthy": "healthy",
    "Tomato___healthy": "healthy",
    "Tomato leaf": "healthy",
    "healthy": "healthy",
    "Tomato_Early_blight": "early_blight",
    "Tomato___Early_blight": "early_blight",
    "Tomato Early blight leaf": "early_blight",
    "early_blight": "early_blight",
    "Tomato_Late_blight": "late_blight",
    "Tomato___Late_blight": "late_blight",
    "Tomato leaf late blight": "late_blight",
    "late_blight": "late_blight",
    "Tomato_Leaf_Mold": "leaf_mould",
    "Tomato___Leaf_Mold": "leaf_mould",
    "Tomato mold leaf": "leaf_mould",
    "leaf_mould": "leaf_mould",
}


def normalize_source_dir(source_dir: Path, staged_dir: Path, prefix: str) -> int:
    copied = 0
    if not source_dir.exists():
        return 0
    for folder in source_dir.iterdir():
        if not folder.is_dir():
            continue
        target_cls = FOLDER_ALIASES.get(folder.name)
        if target_cls not in CLASSES:
            continue
        dest_cls = staged_dir / target_cls
        dest_cls.mkdir(parents=True, exist_ok=True)
        for img in folder.iterdir():
            if img.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                shutil.copy2(img, dest_cls / f"{prefix}_{img.name}")
                copied += 1
    return copied


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plantvillage-dir", type=Path, default=Path("data/raw/plantvillage"))
    parser.add_argument("--plantdoc-train-dir", type=Path, default=Path("data/raw/plantdoc/train"))
    parser.add_argument("--plantdoc-test-dir", type=Path, default=Path("data/raw/plantdoc/test"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    staged_lab = Path("data/raw/_staged_lab")
    staged_field_train = Path("data/raw/_staged_field_train")

    n_pv = normalize_source_dir(args.plantvillage_dir, staged_lab, "pv")
    n_pd_tr = normalize_source_dir(args.plantdoc_train_dir, staged_field_train, "pd")

    print(f"Staged PlantVillage images: {n_pv}")
    print(f"Staged PlantDoc train images: {n_pd_tr}")

    if n_pv > 0:
        counts = split_dataset(staged_lab, args.out_dir, val_ratio=0.15, test_ratio=0.15)
        print("Lab split counts:", counts)

    # Mix PlantDoc training images into train/val (field fine-tuning) while keeping test_field strictly separate
    if n_pd_tr > 0:
        pd_counts = split_dataset(staged_field_train, args.out_dir, val_ratio=0.20, test_ratio=0.0)
        print("Field train/val mix counts:", pd_counts)

    if args.plantdoc_test_dir.exists():
        n_pd_te = normalize_source_dir(args.plantdoc_test_dir, args.out_dir / "test_field", "pdtest")
        print(f"Held-out test_field images: {n_pd_te}")


if __name__ == "__main__":
    main()
