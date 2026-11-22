import pytest
import numpy as np
from pathlib import Path
import sys

# Ensure backend root is in sys.path
backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from scripts.evaluate_shelf_accuracy import (
    calculate_iou,
    match_detections,
    compute_ap,
)


def test_iou_non_overlapping():
    """Case 1: Completely non-overlapping boxes return 0.0 IoU."""
    b1 = [0.0, 0.0, 10.0, 10.0]
    b2 = [20.0, 20.0, 30.0, 30.0]
    assert calculate_iou(b1, b2) == 0.0


def test_iou_partially_overlapping():
    """Case 2: Partially overlapping boxes return exact IoU."""
    # Box 1: [0, 0, 10, 10] area = 100
    # Box 2: [5, 0, 15, 10] area = 100
    # Intersection: [5, 0, 10, 10] area = 5 * 10 = 50
    # Union: 100 + 100 - 50 = 150
    # IoU: 50 / 150 = 1/3 ~ 0.3333
    b1 = [0.0, 0.0, 10.0, 10.0]
    b2 = [5.0, 0.0, 15.0, 10.0]
    assert pytest.approx(calculate_iou(b1, b2), rel=1e-4) == 50.0 / 150.0


def test_iou_identical_boxes():
    """Case 3: Identical boxes return exactly 1.0 IoU."""
    b1 = [10.0, 20.0, 50.0, 80.0]
    assert calculate_iou(b1, b1) == 1.0


def test_iou_invalid_bounding_boxes():
    """Case 4: Inverted or zero-area boxes return 0.0 IoU without exception."""
    # Inverted coordinates: x2 < x1
    b_inv = [50.0, 20.0, 10.0, 80.0]
    b_norm = [10.0, 20.0, 50.0, 80.0]
    assert calculate_iou(b_inv, b_norm) == 0.0

    # Zero area box: x1 == x2
    b_zero = [10.0, 20.0, 10.0, 80.0]
    assert calculate_iou(b_zero, b_norm) == 0.0


def test_perfect_detection_matching():
    """Case 5: Perfect detection (all GT matched with 1.0 IoU, no FPs, no FNs)."""
    gt = [
        {"box": [0, 0, 10, 10], "class_id": 0},
        {"box": [20, 20, 30, 30], "class_id": 0},
    ]
    preds = [
        {"box": [0, 0, 10, 10], "confidence": 0.95, "class_id": 0},
        {"box": [20, 20, 30, 30], "confidence": 0.90, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 2
    assert res["fp"] == 0
    assert res["fn"] == 0
    assert res["precision"] == 1.0
    assert res["recall"] == 1.0
    assert res["f1"] == 1.0


def test_complete_detection_failure():
    """Case 6: Complete failure (predictions far from GT, 0 TPs, all FPs, all FNs)."""
    gt = [
        {"box": [0, 0, 10, 10], "class_id": 0},
        {"box": [20, 20, 30, 30], "class_id": 0},
    ]
    preds = [
        {"box": [100, 100, 110, 110], "confidence": 0.95, "class_id": 0},
        {"box": [200, 200, 210, 210], "confidence": 0.90, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 0
    assert res["fp"] == 2
    assert res["fn"] == 2
    assert res["precision"] == 0.0
    assert res["recall"] == 0.0
    assert res["f1"] == 0.0


def test_one_missed_object():
    """Case 7: One missed object (2 GTs, 1 prediction matching GT 1)."""
    gt = [
        {"box": [0, 0, 10, 10], "class_id": 0},
        {"box": [50, 50, 60, 60], "class_id": 0},
    ]
    preds = [
        {"box": [0, 0, 10, 10], "confidence": 0.95, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 1
    assert res["fp"] == 0
    assert res["fn"] == 1
    assert res["precision"] == 1.0
    assert res["recall"] == 0.5
    assert pytest.approx(res["f1"], rel=1e-4) == (2 * 1.0 * 0.5) / 1.5


def test_one_false_positive():
    """Case 8: One false positive (1 GT, 2 predictions: 1 match, 1 background)."""
    gt = [
        {"box": [0, 0, 10, 10], "class_id": 0},
    ]
    preds = [
        {"box": [0, 0, 10, 10], "confidence": 0.95, "class_id": 0},
        {"box": [500, 500, 510, 510], "confidence": 0.80, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 1
    assert res["fp"] == 1
    assert res["fn"] == 0
    assert res["precision"] == 0.5
    assert res["recall"] == 1.0


def test_duplicate_predictions_on_single_object():
    """Case 9: Duplicate predictions on one GT object (highest conf gets TP, second gets FP)."""
    gt = [
        {"box": [0, 0, 20, 20], "class_id": 0},
    ]
    preds = [
        {"box": [0, 0, 20, 20], "confidence": 0.95, "class_id": 0},  # Winner: TP
        {"box": [1, 1, 20, 20], "confidence": 0.70, "class_id": 0},  # Duplicate: FP
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 1
    assert res["fp"] == 1
    assert res["fn"] == 0
    # Winner pair: pred 0 matched with GT 0
    assert res["matched_pairs"][0][0] == 0
    assert res["matched_pairs"][0][1] == 0


def test_wrong_class_detection():
    """Case 10: Wrong class detection (class_aware=True rejects mismatch; class_aware=False accepts spatial overlap)."""
    gt = [
        {"box": [0, 0, 20, 20], "class_id": 1},
    ]
    preds = [
        {"box": [0, 0, 20, 20], "confidence": 0.90, "class_id": 0},
    ]

    # Class-aware: class 0 does not match class 1 -> 0 TP, 1 FP, 1 FN
    res_aware = match_detections(preds, gt, iou_threshold=0.50, class_aware=True)
    assert res_aware["tp"] == 0
    assert res_aware["fp"] == 1
    assert res_aware["fn"] == 1

    # Class-agnostic: spatial overlap matches regardless of class -> 1 TP, 0 FP, 0 FN
    res_agnostic = match_detections(preds, gt, iou_threshold=0.50, class_aware=False)
    assert res_agnostic["tp"] == 1
    assert res_agnostic["fp"] == 0
    assert res_agnostic["fn"] == 0


def test_empty_labeled_image():
    """Case 11: Empty labeled image (0 GTs, but predictions exist -> all predictions are FPs)."""
    gt = []
    preds = [
        {"box": [10, 10, 30, 30], "confidence": 0.85, "class_id": 0},
        {"box": [50, 50, 70, 70], "confidence": 0.65, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 0
    assert res["fp"] == 2
    assert res["fn"] == 0
    assert res["precision"] == 0.0
    assert res["recall"] == 0.0


def test_image_containing_no_predictions():
    """Case 12: Image containing no predictions (GTs exist -> all GTs are FNs)."""
    gt = [
        {"box": [10, 10, 30, 30], "class_id": 0},
        {"box": [50, 50, 70, 70], "class_id": 0},
    ]
    preds = []
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 0
    assert res["fp"] == 0
    assert res["fn"] == 2
    assert res["precision"] == 0.0
    assert res["recall"] == 0.0


def test_threshold_boundaries():
    """Case 13: Exact IoU threshold boundary test (IoU == 0.50 matches, IoU == 0.499 fails)."""
    # Box 1: [0, 0, 10, 10] area = 100
    # To get IoU = 0.50:
    # Union = 100 + 100 - inter = 200 - inter
    # inter / (200 - inter) = 0.50 => inter = 100 - 0.5*inter => 1.5*inter = 100 => inter = 66.6667
    gt = [{"box": [0.0, 0.0, 10.0, 10.0], "class_id": 0}]

    # Pred 1: width 10, height 5 -> intersection = 50, area = 50, union = 100, IoU = 50/100 = 0.50
    pred_exact_half = [{"box": [0.0, 0.0, 10.0, 5.0], "confidence": 0.90, "class_id": 0}]
    assert calculate_iou(pred_exact_half[0]["box"], gt[0]["box"]) == 0.50

    res_match = match_detections(pred_exact_half, gt, iou_threshold=0.50)
    assert res_match["tp"] == 1
    assert res_match["fp"] == 0

    res_strict = match_detections(pred_exact_half, gt, iou_threshold=0.51)
    assert res_strict["tp"] == 0
    assert res_strict["fp"] == 1
    assert res_strict["fn"] == 1


def test_multiple_objects_greedy_assignment():
    """Case 14: Multiple objects in image verify greedy assignment maximizes high-confidence IoUs."""
    # Two GT boxes
    gt = [
        {"box": [0, 0, 10, 10], "class_id": 0},
        {"box": [5, 0, 15, 10], "class_id": 0},
    ]
    # Prediction 1 (conf 0.99) overlaps both, closer to GT 0
    # Prediction 2 (conf 0.80) closer to GT 1
    preds = [
        {"box": [1, 0, 9, 10], "confidence": 0.99, "class_id": 0},
        {"box": [6, 0, 14, 10], "confidence": 0.80, "class_id": 0},
    ]
    res = match_detections(preds, gt, iou_threshold=0.50)
    assert res["tp"] == 2
    assert res["fp"] == 0
    assert res["fn"] == 0
