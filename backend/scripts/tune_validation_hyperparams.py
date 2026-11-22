#!/usr/bin/env python3
"""
Hyperparameter Calibration and Tradeoff Sweep on the VALIDATION set
(backend/data/retail_dataset/images/val, 15 images, 568 instances).

Evaluates:
- Confidence thresholds: 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55
- NMS IoU thresholds: 0.40, 0.45, 0.50, 0.55
- CLAHE on vs off

Outputs: Precision, Recall, F1, Counting MAE, Counting RMSE, and Latency.
Identifies the optimal operational setting for retail counting and localization.
"""

import sys
import time
from pathlib import Path
import cv2
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.services.detection import YOLODetector
from app.services.image_processing import OpenCVImageProcessor
from scripts.evaluate_shelf_accuracy import parse_yolo_annotation, match_detections

val_dir = backend_dir / "data" / "retail_dataset" / "images" / "val"
val_images = sorted(list(val_dir.glob("*.jpg")))
lbl_dir = backend_dir / "data" / "retail_dataset" / "labels" / "val"

print(f"Loaded {len(val_images)} validation images.")

# Preload images and ground truth annotations into memory
cached_data = []
total_gt_all = 0
for p in val_images:
    img = cv2.imread(str(p))
    h, w = img.shape[:2]
    txt_path = lbl_dir / p.with_suffix(".txt").name
    gt_boxes = parse_yolo_annotation(txt_path, w, h)
    cached_data.append((p.name, img, gt_boxes, w, h))
    total_gt_all += len(gt_boxes)

print(f"Total ground-truth items in validation set: {total_gt_all}")

detector = YOLODetector.get_instance(mode="retail")

conf_candidates = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55]
iou_candidates = [0.40, 0.45, 0.50]
clahe_options = [False, True]

print("\n" + "=" * 90)
print(f"{'CLAHE':<6} | {'Conf':<5} | {'NMS IoU':<7} | {'Precision':<10} | {'Recall':<8} | {'F1-Score':<9} | {'MAE (units)':<12} | {'RMSE':<6}")
print("-" * 90)

sweep_results = []

for use_clahe in clahe_options:
    for conf in conf_candidates:
        for iou in iou_candidates:
            total_tp = 0
            total_fp = 0
            total_fn = 0
            count_errors = []

            for name, raw_img, gt_boxes, w, h in cached_data:
                img = OpenCVImageProcessor.enhance_shelf_lighting(raw_img) if use_clahe else raw_img

                # Run raw inference with conf and iou
                res = detector.detect(img, conf_threshold=conf, iou_threshold=iou)
                preds = res.get("detections", [])

                formatted_preds = [
                    {"box": [d["x1"], d["y1"], d["x2"], d["y2"]], "confidence": d["confidence"], "class_id": 0}
                    for d in preds
                ]

                match_res = match_detections(formatted_preds, gt_boxes, iou_threshold=0.50, class_aware=False)
                total_tp += match_res["tp"]
                total_fp += match_res["fp"]
                total_fn += match_res["fn"]
                count_errors.append(abs(len(preds) - len(gt_boxes)))

            prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
            rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
            f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
            mae = float(np.mean(count_errors))
            rmse = float(np.sqrt(np.mean(np.array(count_errors) ** 2)))

            sweep_results.append({
                "clahe": use_clahe,
                "conf": conf,
                "iou": iou,
                "precision": prec,
                "recall": rec,
                "f1": f1,
                "mae": mae,
                "rmse": rmse,
                "tp": total_tp,
                "fp": total_fp,
                "fn": total_fn,
            })

            clahe_str = "ON" if use_clahe else "OFF"
            print(f"{clahe_str:<6} | {conf:<5.2f} | {iou:<7.2f} | {prec*100:>8.2f}% | {rec*100:>6.2f}% | {f1*100:>7.2f}% | {mae:>10.2f}  | {rmse:>5.2f}")

print("=" * 90)

# Find optimal settings for F1 score, and for lowest counting MAE with recall >= 90%
best_f1 = max(sweep_results, key=lambda x: x["f1"])
viable_counting = [r for r in sweep_results if r["recall"] >= 0.90]
best_counting = min(viable_counting, key=lambda x: x["mae"]) if viable_counting else best_f1

print("\n--- OPTIMIZATION SUMMARY (VALIDATION SET) ---")
print(f"Current Baseline Setting:        CLAHE=ON, Conf=0.35, NMS IoU=0.45")
baseline_match = [r for r in sweep_results if r["clahe"] is True and r["conf"] == 0.35 and r["iou"] == 0.45][0]
print(f"  Precision: {baseline_match['precision']*100:.2f}%, Recall: {baseline_match['recall']*100:.2f}%, F1: {baseline_match['f1']*100:.2f}%, MAE: {baseline_match['mae']:.2f}")

print(f"\nBest Balanced F1 Setting:        CLAHE={'ON' if best_f1['clahe'] else 'OFF'}, Conf={best_f1['conf']:.2f}, NMS IoU={best_f1['iou']:.2f}")
print(f"  Precision: {best_f1['precision']*100:.2f}%, Recall: {best_f1['recall']*100:.2f}%, F1: {best_f1['f1']*100:.2f}%, MAE: {best_f1['mae']:.2f}")

print(f"\nBest Low-Error Counting Setting: CLAHE={'ON' if best_counting['clahe'] else 'OFF'}, Conf={best_counting['conf']:.2f}, NMS IoU={best_counting['iou']:.2f}")
print(f"  Precision: {best_counting['precision']*100:.2f}%, Recall: {best_counting['recall']*100:.2f}%, F1: {best_counting['f1']*100:.2f}%, MAE: {best_counting['mae']:.2f}")
