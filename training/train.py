"""Train EfficientNet-B0 or MobileNetV3 on tomato leaf diseases and evaluate lab + field metrics."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import timm
import torch
import torch.nn as nn
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from torch.utils.data import DataLoader

from dataset import CLASSES, build_transforms, load_imagefolder


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device, name: str) -> float:
    model.eval()
    all_preds, all_labels = [], []
    with torch.no_grad():
        for images, labels in loader:
            images = images.to(device)
            logits = model(images)
            preds = torch.argmax(logits, dim=1).cpu().numpy()
            all_preds.extend(preds.tolist())
            all_labels.extend(labels.numpy().tolist())

    acc = float(np.mean(np.array(all_preds) == np.array(all_labels)))
    macro_f1 = float(f1_score(all_labels, all_preds, average="macro"))
    print(f"\n=== {name} ===")
    print(f"Accuracy: {acc:.4f} | Macro F1: {macro_f1:.4f}")
    print(classification_report(all_labels, all_preds, target_names=CLASSES, digits=4))
    print("Confusion Matrix:")
    print(confusion_matrix(all_labels, all_preds))
    return macro_f1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--arch", type=str, default="efficientnet_b0", choices=["efficientnet_b0", "mobilenetv3_large_100"])
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--out", type=Path, default=Path("training/checkpoints/best_model.pth"))
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_tf, eval_tf = build_transforms()

    train_ds = load_imagefolder(args.data_dir / "train", train_tf)
    val_ds = load_imagefolder(args.data_dir / "val", eval_tf)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model = timm.create_model(args.arch, pretrained=True, num_classes=len(CLASSES)).to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    best_f1 = -1.0
    args.out.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = 0.0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            running_loss += float(loss.item()) * images.size(0)
        scheduler.step()

        avg_loss = running_loss / max(1, len(train_ds))
        print(f"Epoch {epoch}/{args.epochs} - train_loss: {avg_loss:.4f}")
        val_f1 = evaluate(model, val_loader, device, f"Val Epoch {epoch}")
        if val_f1 > best_f1:
            best_f1 = val_f1
            torch.save({"arch": args.arch, "state_dict": model.state_dict()}, args.out)
            print(f"Saved best checkpoint ({best_f1:.4f}) to {args.out}")

    # Final lab & field evaluations if splits exist
    ckpt = torch.load(args.out, map_location=device)
    model.load_state_dict(ckpt["state_dict"])
    for split_name in ("test_lab", "test_field"):
        split_path = args.data_dir / split_name
        if split_path.exists():
            ds = load_imagefolder(split_path, eval_tf)
            loader = DataLoader(ds, batch_size=args.batch_size, shuffle=False, num_workers=2)
            evaluate(model, loader, device, split_name)


if __name__ == "__main__":
    main()
