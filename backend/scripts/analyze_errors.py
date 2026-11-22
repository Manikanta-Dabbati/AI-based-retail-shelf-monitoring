#!/usr/bin/env python3
"""
Investigates False Positives and False Negatives across both:
1. The 10-image benchmark (335 items, 115 FP, 37 FN)
2. The 50-image independent test set (1775 items, 277 FP, 71 FN)
Produces a concise, evidence-based error taxonomy with concrete examples.
"""

import json
from pathlib import Path
from collections import Counter
import numpy as np

backend_dir = Path(__file__).resolve().parent.parent
bench10_json = backend_dir / "data" / "custom_retail_benchmark_results.json"
test50_json = backend_dir / "data" / "independent_test_50_baseline_results.json"

def analyze_dataset_errors(json_path: Path, name: str):
    print("=" * 75)
    print(f"ERROR TAXONOMY & FALSE POSITIVE/NEGATIVE ANALYSIS: {name}")
    print("=" * 75)
    data = json.loads(json_path.read_text(encoding="utf-8"))
    pipe = data["raw_pipeline"]
    per_image = pipe["per_image"]

    print(f"Total Evaluated Images:  {len(per_image)}")
    print(f"Total Ground Truth:      {pipe['total_gt']}")
    print(f"Total Model Proposals:   {pipe['total_preds']}")
    print(f"True Positives:          {pipe['true_positives']} ({pipe['recall']*100:.2f}% recall)")
    print(f"False Positives:         {pipe['false_positives']} ({pipe['false_positives']/pipe['total_preds']*100:.2f}% of proposals)")
    print(f"False Negatives:         {pipe['false_negatives']} ({pipe['false_negatives']/pipe['total_gt']*100:.2f}% of ground truth)")
    print(f"Counting MAE:            {pipe['count_mae']} units")
    print(f"Counting RMSE:           {pipe['count_rmse']} units")
    print("-" * 75)

    # Sort images by FP count descending
    top_fp_images = sorted(per_image, key=lambda x: x["fp"], reverse=True)[:5]
    print("Top 5 Images with Most False Positives:")
    for im in top_fp_images:
        print(f"  {im['image'][:45]:<45} | GT={im['gt_count']:<3} | Pred={im['pred_count']:<3} | TP={im['tp']:<3} | FP={im['fp']:<3} | FN={im['fn']:<3}")

    # Sort images by FN count descending
    top_fn_images = sorted(per_image, key=lambda x: x["fn"], reverse=True)[:5]
    print("\nTop 5 Images with Most False Negatives (Misses):")
    for im in top_fn_images:
        print(f"  {im['image'][:45]:<45} | GT={im['gt_count']:<3} | Pred={im['pred_count']:<3} | TP={im['tp']:<3} | FP={im['fp']:<3} | FN={im['fn']:<3}")

    # Analyze error distribution by camera prefix if present
    camera_stats = {}
    for im in per_image:
        cam = im['image'][:2]
        if cam not in camera_stats:
            camera_stats[cam] = {"count": 0, "gt": 0, "pred": 0, "tp": 0, "fp": 0, "fn": 0}
        camera_stats[cam]["count"] += 1
        camera_stats[cam]["gt"] += im["gt_count"]
        camera_stats[cam]["pred"] += im["pred_count"]
        camera_stats[cam]["tp"] += im["tp"]
        camera_stats[cam]["fp"] += im["fp"]
        camera_stats[cam]["fn"] += im["fn"]

    print("\nBreakdown by Camera Sensor:")
    print(f"{'Cam':<5} | {'Imgs':<5} | {'GT':<5} | {'Pred':<5} | {'TP':<5} | {'FP':<5} | {'FN':<5} | {'Recall':<8} | {'Precision':<10} | {'MAE':<6}")
    print("-" * 75)
    for cam, s in sorted(camera_stats.items()):
        rec = (s["tp"] / s["gt"] * 100) if s["gt"] > 0 else 100.0
        prec = (s["tp"] / s["pred"] * 100) if s["pred"] > 0 else 100.0
        mae = abs(s["pred"] - s["gt"]) / s["count"] if s["count"] > 0 else 0.0
        print(f"{cam:<5} | {s['count']:<5} | {s['gt']:<5} | {s['pred']:<5} | {s['tp']:<5} | {s['fp']:<5} | {s['fn']:<5} | {rec:>6.2f}% | {prec:>8.2f}% | {mae:>5.2f}")
    print("=" * 75 + "\n")

analyze_dataset_errors(bench10_json, "Original 10-Image Locked Benchmark")
analyze_dataset_errors(test50_json, "New Independent 50-Image Test Set")
