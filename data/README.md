# LeafSense Data Record

Images are **not** committed to git. Store raw and split datasets locally under `data/raw/` and `data/processed/` (ignored by `.gitignore`).

## Dataset Log

| Source | Link | Licence | Class | Train | Validation | Test |
|---|---|---|---|---|---|---|
| PlantVillage | https://github.com/spMohanty/PlantVillage-Dataset | CC0 / Public Domain | healthy | TBD | TBD | TBD |
| PlantVillage | https://github.com/spMohanty/PlantVillage-Dataset | CC0 / Public Domain | early_blight | TBD | TBD | TBD |
| PlantVillage | https://github.com/spMohanty/PlantVillage-Dataset | CC0 / Public Domain | late_blight | TBD | TBD | TBD |
| PlantVillage | https://github.com/spMohanty/PlantVillage-Dataset | CC0 / Public Domain | leaf_mould | TBD | TBD | TBD |
| PlantDoc | https://github.com/pratikkayal/PlantDoc-Dataset | CC BY 4.0 | all 4 classes | TBD | TBD | TBD |
| Own field photos | Local field collection | N/A | all 4 classes | 0 | 0 | TBD |

## Rules
- Check that each dataset has enough images for all four classes (`healthy`, `early_blight`, `late_blight`, `leaf_mould`).
- Keep photos of the same leaf in one split (use `training/dataset.py` group-aware splitting).
- Never train or tune on the final field test set.
- For your own photos, note date, place, phone, and who confirmed the label.

## Expected Directory Layout for `training/train.py`
```text
data/
  processed/
    train/
      healthy/
      early_blight/
      late_blight/
      leaf_mould/
    val/
      ...
    test_lab/
      ...
    test_field/
      ...
```
