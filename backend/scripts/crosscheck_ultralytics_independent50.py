#!/usr/bin/env python3
"""
Official Ultralytics model.val() validation on the new Independent 50-image dataset
(backend/data/independent_test_50/independent_test.yaml).
"""

import sys
from pathlib import Path
from ultralytics import YOLO

backend_dir = Path(__file__).resolve().parent.parent
data_yaml = backend_dir / "data" / "independent_test_50" / "independent_test.yaml"

print("=" * 70)
print("ULTRALYTICS OFFICIAL model.val() ON INDEPENDENT 50-IMAGE DATASET")
print("=" * 70)

# 1. Evaluate Custom Retail Model
print("\n[1/2] Evaluating Custom Retail Model (retail_product_facing_best.pt)...")
custom_weights = backend_dir / "weights" / "retail_product_facing_best.pt"
model_custom = YOLO(str(custom_weights))
metrics_custom = model_custom.val(
    data=str(data_yaml),
    split="val",
    imgsz=640,
    device="cpu",
    plots=False,
    verbose=False,
)

print("\n--- Custom Retail Model Official Ultralytics Metrics ---")
print(f"mAP@50:         {metrics_custom.box.map50 * 100:.2f}%")
print(f"mAP@50-95:      {metrics_custom.box.map * 100:.2f}%")
print(f"Mean Precision: {metrics_custom.box.mp * 100:.2f}%")
print(f"Mean Recall:    {metrics_custom.box.mr * 100:.2f}%")

# 2. Evaluate Baseline COCO Model
print("\n[2/2] Evaluating COCO Baseline Model (yolov8n.pt)...")
coco_weights = backend_dir / "weights" / "yolov8n.pt"
model_coco = YOLO(str(coco_weights))
metrics_coco = model_coco.val(
    data=str(data_yaml),
    split="val",
    imgsz=640,
    device="cpu",
    plots=False,
    verbose=False,
)

print("\n--- COCO Baseline Official Ultralytics Metrics ---")
print(f"mAP@50:         {metrics_coco.box.map50 * 100:.2f}%")
print(f"mAP@50-95:      {metrics_coco.box.map * 100:.2f}%")
print(f"Mean Precision: {metrics_coco.box.mp * 100:.2f}%")
print(f"Mean Recall:    {metrics_coco.box.mr * 100:.2f}%")

print("\n" + "=" * 70)
print("ULTRALYTICS CROSSCHECK COMPLETE")
print("=" * 70)
