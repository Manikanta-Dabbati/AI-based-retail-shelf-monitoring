#!/usr/bin/env python3
"""
Retail Shelf Accuracy & Computer Vision Benchmark Evaluation Tool.

Evaluates YOLOv8 object detection accuracy and count estimation against
real-world retail ground-truth annotations.

Metrics evaluated:
- Precision, Recall, F1-Score (at configurable IoU threshold, default 0.50)
- Mean Average Precision (mAP@50 and mAP@50:95)
- Count Mean Absolute Error (MAE) and Root Mean Squared Error (RMSE)
- False Positives (over-detections/hallucinations) and False Negatives (missed facings)
- CLAHE lighting enhancement comparative benchmark (Raw vs CLAHE)
- Class-aware vs Class-agnostic product facing localization
- Inference latency statistics (min, max, mean ms)
"""

import os
import sys
import time
import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import numpy as np
import cv2

# Ensure backend root is in sys.path
backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from app.services.detection import YOLODetector, COCO_ALL_80_CLASSES
from app.services.image_processing import OpenCVImageProcessor
from app.config import settings


def calculate_iou(box1: List[float], box2: List[float]) -> float:
    """Calculates Intersection over Union (IoU) between two boxes [x1, y1, x2, y2]."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    inter_area = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    box1_area = max(0.0, box1[2] - box1[0]) * max(0.0, box1[3] - box1[1])
    box2_area = max(0.0, box2[2] - box2[0]) * max(0.0, box2[3] - box2[1])
    union_area = box1_area + box2_area - inter_area

    if union_area <= 0.0:
        return 0.0
    return inter_area / union_area


def match_detections(
    predictions: List[Dict[str, Any]],
    ground_truths: List[Dict[str, Any]],
    iou_threshold: float = 0.50,
    class_aware: bool = False,
) -> Dict[str, Any]:
    """
    Matches predictions to ground truths using standard greedy matching:
    1. Sorts predictions by confidence descending.
    2. Matches each prediction to the unmatched ground truth with highest IoU >= iou_threshold.
    3. Guarantees:
       - Every TP corresponds to one unique prediction and one unique GT.
       - Each prediction is matched to at most one GT.
       - Each GT is matched at most once.
       - TP + FN == len(ground_truths).
       - TP + FP == len(predictions).
    """
    sorted_preds = sorted(predictions, key=lambda x: x.get("confidence", 0.0), reverse=True)
    matched_gt_indices = set()
    matched_pairs = []
    unmatched_pred_indices = []

    for p_idx, p in enumerate(sorted_preds):
        p_box = p["box"]
        best_iou = 0.0
        best_gt_idx = -1

        for g_idx, g in enumerate(ground_truths):
            if g_idx in matched_gt_indices:
                continue
            if class_aware and p.get("class_id") != g.get("class_id"):
                continue
            iou = calculate_iou(p_box, g["box"])
            if iou > best_iou:
                best_iou = iou
                best_gt_idx = g_idx

        if best_iou >= iou_threshold and best_gt_idx >= 0:
            matched_gt_indices.add(best_gt_idx)
            matched_pairs.append((p_idx, best_gt_idx, best_iou))
        else:
            unmatched_pred_indices.append(p_idx)

    tp = len(matched_pairs)
    fp = len(unmatched_pred_indices)
    fn = len(ground_truths) - tp

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "matched_pairs": matched_pairs,
        "unmatched_pred_indices": unmatched_pred_indices,
        "unmatched_gt_indices": [i for i in range(len(ground_truths)) if i not in matched_gt_indices],
    }


def parse_yolo_annotation(label_path: Path, img_w: int, img_h: int) -> List[Dict[str, Any]]:
    """Parses standard YOLO format txt: class_id x_center y_center width height (normalized)."""
    boxes = []
    if not label_path.exists():
        return boxes

    with open(label_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 5:
                class_id = int(parts[0])
                xc, yc, w, h = map(float, parts[1:5])
                x1 = (xc - w / 2.0) * img_w
                y1 = (yc - h / 2.0) * img_h
                x2 = (xc + w / 2.0) * img_w
                y2 = (yc + h / 2.0) * img_h
                boxes.append({
                    "class_id": class_id,
                    "box": [max(0.0, x1), max(0.0, y1), min(float(img_w), x2), min(float(img_h), y2)],
                })
    return boxes


def compute_ap(recalls: np.ndarray, precisions: np.ndarray) -> float:
    """Computes Average Precision (AP) using standard 101-point COCO interpolation."""
    mrec = np.concatenate(([0.0], recalls, [1.0]))
    mpre = np.concatenate(([1.0], precisions, [0.0]))

    # Compute envelope (running maximum from right to left)
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])

    # 101-point interpolation
    recall_thresholds = np.linspace(0.0, 1.0, 101)
    interpolated_precisions = []
    for r in recall_thresholds:
        idx = np.where(mrec >= r)[0]
        if len(idx) > 0:
            interpolated_precisions.append(mpre[idx[0]])
        else:
            interpolated_precisions.append(0.0)

    return float(np.mean(interpolated_precisions))


def evaluate_dataset_pass(
    images: List[Path],
    detector: YOLODetector,
    conf_threshold: float,
    iou_threshold: float,
    use_clahe: bool = False,
    class_aware: bool = False,
) -> Dict[str, Any]:
    """
    Executes a complete evaluation pass across the image list.
    Computes precision, recall, F1, count MAE/RMSE, mAP50, and mAP50-95.
    """
    total_gt_count = 0
    all_predictions = []  # List of dicts: {img_idx, box, conf, class_id}
    all_ground_truths = []  # List of dicts: {img_idx, box, class_id, matched}
    count_errors = []
    latencies = []
    per_image_results = []

    iou_thresholds = np.linspace(0.50, 0.95, 10)  # Standard COCO thresholds for mAP50:95

    for img_idx, img_path in enumerate(images):
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        h, w = img.shape[:2]

        # Apply CLAHE if enabled
        if use_clahe:
            img = OpenCVImageProcessor.enhance_shelf_lighting(img)

        # Parse ground truth
        txt_path = img_path.with_suffix(".txt")
        gt_boxes = parse_yolo_annotation(txt_path, w, h)
        img_gt_count = len(gt_boxes)
        total_gt_count += img_gt_count

        for g in gt_boxes:
            all_ground_truths.append({
                "img_idx": img_idx,
                "box": g["box"],
                "class_id": g["class_id"],
            })

        # Run model inference
        t0 = time.time()
        res = detector.detect(img, conf_threshold=conf_threshold)
        lat_ms = (time.time() - t0) * 1000.0
        latencies.append(lat_ms)

        pred_boxes = res.get("detections", [])
        img_pred_count = len(pred_boxes)
        count_err = abs(img_pred_count - img_gt_count)
        count_errors.append(count_err)

        for p in pred_boxes:
            all_predictions.append({
                "img_idx": img_idx,
                "box": [p["x1"], p["y1"], p["x2"], p["y2"]],
                "conf": p["confidence"],
                "class_id": p.get("class_id", 0),
                "class_name": p.get("class_name", "item"),
            })

        # Single image TP / FP / FN at target iou_threshold using greedy matching
        preds_for_match = [
            {
                "box": [p["x1"], p["y1"], p["x2"], p["y2"]],
                "confidence": p.get("confidence", 0.0),
                "class_id": p.get("class_id", 0),
            }
            for p in pred_boxes
        ]
        match_res = match_detections(
            predictions=preds_for_match,
            ground_truths=gt_boxes,
            iou_threshold=iou_threshold,
            class_aware=class_aware,
        )
        img_tp = match_res["tp"]
        img_fp = match_res["fp"]
        img_fn = match_res["fn"]

        per_image_results.append({
            "image": img_path.name,
            "gt_count": img_gt_count,
            "pred_count": img_pred_count,
            "count_error": count_err,
            "tp": img_tp,
            "fp": img_fp,
            "fn": img_fn,
            "latency_ms": round(lat_ms, 2),
        })

    # Global TP, FP, FN at primary IoU threshold
    tot_tp = sum(r["tp"] for r in per_image_results)
    tot_fp = sum(r["fp"] for r in per_image_results)
    tot_fn = sum(r["fn"] for r in per_image_results)

    precision = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    recall = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    mae = float(np.mean(count_errors)) if count_errors else 0.0
    rmse = float(np.sqrt(np.mean(np.array(count_errors) ** 2))) if count_errors else 0.0

    # Sort all predictions by confidence descending for mAP calculation
    sorted_preds = sorted(all_predictions, key=lambda x: x["conf"], reverse=True)

    def evaluate_at_iou(target_iou: float) -> float:
        """Computes AP at a single IoU threshold."""
        if not all_ground_truths:
            return 0.0

        # Track which GT boxes have been matched (img_idx, gt_idx)
        matched_gt_set = set()
        tp_arr = np.zeros(len(sorted_preds))
        fp_arr = np.zeros(len(sorted_preds))

        for p_idx, p in enumerate(sorted_preds):
            p_img = p["img_idx"]
            p_box = p["box"]

            best_iou = 0.0
            best_gt_id = -1

            # Search GT boxes for this image
            for g_id, g in enumerate(all_ground_truths):
                if g["img_idx"] != p_img:
                    continue
                if class_aware and p["class_id"] != g["class_id"]:
                    continue
                iou = calculate_iou(p_box, g["box"])
                if iou > best_iou:
                    best_iou = iou
                    best_gt_id = g_id

            if best_iou >= target_iou and best_gt_id >= 0:
                if best_gt_id not in matched_gt_set:
                    tp_arr[p_idx] = 1.0
                    matched_gt_set.add(best_gt_id)
                else:
                    fp_arr[p_idx] = 1.0  # Duplicate detection is FP
            else:
                fp_arr[p_idx] = 1.0

        cum_tp = np.cumsum(tp_arr)
        cum_fp = np.cumsum(fp_arr)
        rec = cum_tp / total_gt_count if total_gt_count > 0 else np.zeros_like(cum_tp)
        prec = cum_tp / (cum_tp + cum_fp)

        return compute_ap(rec, prec)

    map50 = evaluate_at_iou(0.50)
    aps_50_95 = [evaluate_at_iou(iou_th) for iou_th in iou_thresholds]
    map50_95 = float(np.mean(aps_50_95))

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "map50": round(map50, 4),
        "map50_95": round(map50_95, 4),
        "count_mae": round(mae, 2),
        "count_rmse": round(rmse, 2),
        "true_positives": tot_tp,
        "false_positives": tot_fp,
        "false_negatives": tot_fn,
        "total_gt": total_gt_count,
        "total_preds": len(all_predictions),
        "mean_latency_ms": round(float(np.mean(latencies)), 2) if latencies else 0.0,
        "min_latency_ms": round(float(np.min(latencies)), 2) if latencies else 0.0,
        "max_latency_ms": round(float(np.max(latencies)), 2) if latencies else 0.0,
        "per_image": per_image_results,
    }


def run_benchmark(
    data_dir: Path,
    conf_threshold: float = 0.35,
    iou_threshold: float = 0.50,
    compare_clahe: bool = True,
    class_aware: bool = False,
    weights_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Runs the benchmark across images in data_dir."""
    print("=" * 75)
    print("RETAIL SHELF ACCURACY & COUNT BENCHMARK EVALUATOR")
    print("=" * 75)
    print(f"Target Directory:       {data_dir.resolve()}")
    print(f"Model Weights:          {weights_path or settings.YOLO_MODEL_NAME}")
    print(f"Confidence Threshold:   {conf_threshold}")
    print(f"IoU Matching Threshold: {iou_threshold}")
    print(f"Evaluation Mode:        {'Class-Aware' if class_aware else 'Class-Agnostic Product Localization'}")
    print("-" * 75)

    image_exts = {".jpg", ".jpeg", ".png", ".webp"}
    images = sorted([p for p in data_dir.glob("*") if p.suffix.lower() in image_exts])

    if not images:
        print(f"[ERROR] No image files found in {data_dir}.")
        return {"status": "NO_IMAGES", "message": f"No image files found in {data_dir}."}

    label_files = [p for p in data_dir.glob("*.txt")] + [p for p in data_dir.glob("*.json")]
    if not label_files:
        print("[AUDIT NOTICE] No ground-truth annotations (.txt) found in dataset directory.")
        print("Status: ENGINEERING VERIFIED — REAL-WORLD ACCURACY NOT YET ESTABLISHED.")
        return {
            "status": "ENGINEERING_VERIFIED_NO_GROUND_TRUTH",
            "total_images": len(images),
            "ground_truth_present": False,
        }

    if weights_path:
        w_path = Path(weights_path)
        detector = YOLODetector(model_name=w_path.name, weights_dir=w_path.parent)
    else:
        detector = YOLODetector.get_instance(model_name=settings.YOLO_MODEL_NAME)

    print(f"Loaded {len(images)} benchmark images with ground truth annotations.")
    print("Running Pass 1: Raw Image Pipeline...")
    raw_results = evaluate_dataset_pass(
        images, detector, conf_threshold, iou_threshold, use_clahe=False, class_aware=class_aware
    )

    clahe_results = None
    if compare_clahe:
        print("Running Pass 2: CLAHE Lighting Enhancement Pipeline...")
        clahe_results = evaluate_dataset_pass(
            images, detector, conf_threshold, iou_threshold, use_clahe=True, class_aware=class_aware
        )

    # Display Results Table
    print("\n" + "=" * 75)
    print("BENCHMARK EVALUATION RESULTS")
    print("=" * 75)
    if compare_clahe and clahe_results:
        print(f"{'Metric':<25} | {'Raw Pipeline':<15} | {'CLAHE Enhanced':<15} | {'Delta':<10}")
        print("-" * 75)
        metrics_to_show = [
            ("Precision", "precision", "%", 100),
            ("Recall", "recall", "%", 100),
            ("F1-Score", "f1_score", "%", 100),
            ("mAP@50", "map50", "%", 100),
            ("mAP@50-95", "map50_95", "%", 100),
            ("Count MAE", "count_mae", " units", 1),
            ("Count RMSE", "count_rmse", " units", 1),
            ("True Positives (TP)", "true_positives", "", 1),
            ("False Positives (FP)", "false_positives", "", 1),
            ("False Negatives (FN)", "false_negatives", "", 1),
            ("Mean Latency", "mean_latency_ms", " ms", 1),
        ]
        for name, key, unit, scale in metrics_to_show:
            val_raw = raw_results[key] * scale
            val_clahe = clahe_results[key] * scale
            diff = val_clahe - val_raw
            sign = "+" if diff >= 0 else ""
            print(f"{name:<25} | {val_raw:>12.2f}{unit:<3} | {val_clahe:>12.2f}{unit:<3} | {sign}{diff:>7.2f}{unit:<2}")
    else:
        print(f"  Precision:       {raw_results['precision'] * 100:.2f}%")
        print(f"  Recall:          {raw_results['recall'] * 100:.2f}%")
        print(f"  F1 Score:        {raw_results['f1_score'] * 100:.2f}%")
        print(f"  mAP@50:          {raw_results['map50'] * 100:.2f}%")
        print(f"  mAP@50-95:       {raw_results['map50_95'] * 100:.2f}%")
        print(f"  Count MAE:       {raw_results['count_mae']} units")
        print(f"  Count RMSE:      {raw_results['count_rmse']} units")
        print(f"  Mean Latency:    {raw_results['mean_latency_ms']} ms")

    print("=" * 75)

    # Detailed Per-Image Breakdown Table
    print("\n" + "=" * 90)
    print("DETAILED PER-IMAGE BREAKDOWN (RAW PIPELINE)")
    print("=" * 90)
    print(f"{'#':<3} | {'Image File':<42} | {'GT':<4} | {'Pred':<4} | {'TP':<4} | {'FP':<4} | {'FN':<4} | {'Error':<5}")
    print("-" * 90)
    for idx, r in enumerate(raw_results["per_image"]):
        img_name = r["image"] if len(r["image"]) <= 42 else r["image"][:39] + "..."
        print(f"{idx+1:<3} | {img_name:<42} | {r['gt_count']:<4} | {r['pred_count']:<4} | {r['tp']:<4} | {r['fp']:<4} | {r['fn']:<4} | {r['count_error']:<5}")
    print("-" * 90)
    print(f"{'TOT':<3} | {'Total Across Benchmark':<42} | {raw_results['total_gt']:<4} | {raw_results['total_preds']:<4} | {raw_results['true_positives']:<4} | {raw_results['false_positives']:<4} | {raw_results['false_negatives']:<4} | MAE={raw_results['count_mae']}")
    print("=" * 90)

    report = {
        "status": "EVALUATION_COMPLETE",
        "dataset_dir": str(data_dir.resolve()),
        "total_evaluated_images": len(images),
        "evaluation_mode": "class_aware" if class_aware else "class_agnostic",
        "raw_pipeline": raw_results,
        "clahe_pipeline": clahe_results,
    }

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate YOLO retail shelf accuracy.")
    parser.add_argument("--data-dir", type=str, default="backend/data/benchmark_retail_shelf", help="Directory containing images and labels.")
    parser.add_argument("--weights", type=str, default="", help="Path to custom model weights (e.g. backend/weights/retail_product_facing_best.pt).")
    parser.add_argument("--conf", type=float, default=0.35, help="Confidence threshold.")
    parser.add_argument("--iou", type=float, default=0.50, help="IoU matching threshold.")
    parser.add_argument("--no-clahe-compare", action="store_true", help="Skip CLAHE comparison pass.")
    parser.add_argument("--class-aware", action="store_true", help="Evaluate class-aware instead of class-agnostic.")
    parser.add_argument("--out-json", type=str, default="", help="Optional JSON file to save results.")
    args = parser.parse_args()

    target_dir = Path(args.data_dir)
    res = run_benchmark(
        target_dir,
        conf_threshold=args.conf,
        iou_threshold=args.iou,
        compare_clahe=not args.no_clahe_compare,
        class_aware=args.class_aware,
        weights_path=args.weights or None,
    )

    if args.out_json and "raw_pipeline" in res:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
        print(f"Results exported to {args.out_json}")
