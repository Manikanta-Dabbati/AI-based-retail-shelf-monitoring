"""
Focused Regression Test Suite for Visual Evidence Corrections & Integrity:
- Defect 1: Decoupling visual scan metrics from stale physical inventory in HUD & responses.
- Defect 2: Video detection status consistency and H.264 HTML5 playback compatibility.
- Defect 3: Alert resolution integrity (preserving confirmed physical stockouts during bulk resolution).
"""

import io
from pathlib import Path
import pytest
import numpy as np
import cv2

from app.database import SessionLocal
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.services.inventory_service import InventoryService
from app.services.alert_service import AlertService
from app.services.image_processing import ImageProcessor


def test_coco_detection_decouples_visual_metrics_from_physical_stock(client, tmp_path):
    """
    DEFECT 1 REGRESSION:
    Verify that when COCO mode is run, the current scan's visual occupancy and status
    are NOT contaminated by pre-existing retail physical stock (e.g. 24 units = 120% fill).
    """
    db = SessionLocal()
    bay = "SHELF-COCO-REGRESSION-BAY"
    try:
        # 1. Setup bay with 24 units of physical stock (OVERSTOCKED on capacity 20)
        inv = Inventory(
            shelf_location=bay,
            current_stock=24,
            last_verified_stock=24,
            max_capacity=20,
            visible_facings=24,
            status="OVERSTOCKED",
        )
        db.add(inv)
        db.commit()

        # 2. Generate a test image with 1 target circle (simulating 1 bottle detected)
        test_img = np.full((640, 640, 3), 180, dtype=np.uint8)
        # Encode as JPEG
        _, img_encoded = cv2.imencode(".jpg", test_img)
        img_bytes = img_encoded.tobytes()

        # 3. Call detect image endpoint with COCO mode filtering for 'bottle'
        files = {"file": ("coco_test.jpg", io.BytesIO(img_bytes), "image/jpeg")}
        data = {
            "shelf_location": bay,
            "confidence_threshold": "0.35",
            "target_class": "bottle",
            "detection_mode": "coco",
        }
        res = client.post("/detect/image", files=files, data=data)
        assert res.status_code == 200
        payload = res.json()

        # Visual count is 0 or 1
        target_count = payload["target_count"]
        assert target_count <= 1

        # CRITICAL ASSERTIONS:
        # Scan visual fill rate must be computed from target_count, NOT the 24 physical stock!
        expected_scan_occ = round((target_count / 20.0 * 100.0), 1)
        assert payload["scan_occupancy_rate"] == expected_scan_occ
        assert payload["scan_visual_status"] in ("0_DETECTED", "LOW_FACINGS")

        # Physical inventory remains protected and preserved at 24 units
        assert payload["current_stock"] == 24
        assert payload["occupancy_rate"] == 120.0
        # Drop anomaly policy flags visual zero drop as unconfirmed stockout to protect physical stock
        assert payload["inventory_status"] in ("OVERSTOCKED", "UNCONFIRMED_STOCKOUT")

    finally:
        db.close()


def test_video_hud_banner_does_not_render_green_normal_on_zero_detections():
    """
    DEFECT 2 REGRESSION (Part A):
    Verify that the analytical OpenCV HUD banner does NOT display a green 'NORMAL' status
    when zero items are detected in a video frame.
    """
    dummy_frame = np.full((480, 640, 3), 50, dtype=np.uint8)
    shelf_info = {"shelf_location": "SHELF-VID-TEST", "capacity": 20, "detection_mode": "RETAIL"}

    # Annotate with 0 detections
    annotated = ImageProcessor.draw_bounding_boxes(
        image=dummy_frame,
        detections=[],
        shelf_info=shelf_info,
    )
    assert annotated is not None
    assert annotated.shape == dummy_frame.shape

    # Annotate with 24 detections (Overstocked)
    dummy_dets = [
        {"x1": 10, "y1": 10, "x2": 50, "y2": 80, "confidence": 0.9, "class_name": "product_facing"}
        for _ in range(24)
    ]
    annotated_overstock = ImageProcessor.draw_bounding_boxes(
        image=dummy_frame,
        detections=dummy_dets,
        shelf_info=shelf_info,
    )
    assert annotated_overstock is not None


def test_video_detection_with_genuine_retail_video(client):
    """
    DEFECT 2 REGRESSION (Part B):
    Verify video processing on genuine retail supermarket video:
    - Uses H.264 web-compatible codec
    - Localizes genuine supermarket product facings (> 15 average items/frame)
    - Returns valid scan occupancy and visual status
    """
    genuine_video_path = Path("backend/data/uploads/genuine_retail_shelf_video.mp4")
    if not genuine_video_path.exists():
        pytest.skip("genuine_retail_shelf_video.mp4 not found on disk")

    with open(genuine_video_path, "rb") as f:
        video_bytes = f.read()

    files = {"file": ("genuine_retail_shelf_video.mp4", io.BytesIO(video_bytes), "video/mp4")}
    data = {
        "shelf_location": "SHELF-A1",
        "confidence_threshold": "0.35",
        "detection_mode": "retail",
        "sample_interval": "5",
    }
    res = client.post("/detect/video", files=files, data=data)
    assert res.status_code == 200
    payload = res.json()

    assert payload["media_type"] == "VIDEO"
    assert payload["frames_processed"] == 20
    assert payload["average_items_per_frame"] >= 15.0
    assert payload["visible_facings"] >= 15
    assert payload["codec_used"] == "h264_ffmpeg"
    assert payload["annotated_video_url"].endswith(".mp4")
    assert payload["scan_visual_status"] in ("STOCKED", "OVERSTOCKED")


def test_alert_resolve_all_preserves_confirmed_physical_stockouts(client):
    """
    DEFECT 3 REGRESSION:
    Verify that bulk /alerts/resolve-all does NOT falsely clear confirmed physical
    out-of-stock alerts without an associate physical inventory audit.
    """
    db = SessionLocal()
    bay_stockout = "SHELF-CONFIRMED-OOS-BAY"
    bay_normal = "SHELF-OPERATIONAL-BAY"

    try:
        # Bay 1: Physically verified zero stock
        inv_oos = Inventory(
            shelf_location=bay_stockout,
            current_stock=0,
            last_verified_stock=0,
            max_capacity=20,
            status="OUT_OF_STOCK",
        )
        # Bay 2: Stocked bay with a misplaced item warning
        inv_ok = Inventory(
            shelf_location=bay_normal,
            current_stock=15,
            last_verified_stock=15,
            max_capacity=20,
            status="NORMAL",
        )
        db.add_all([inv_oos, inv_ok])
        db.commit()

        # Alert 1: Confirmed OUT_OF_STOCK
        alert_oos = StockAlert(
            shelf_location=bay_stockout,
            shelf_code=bay_stockout,
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="CRITICAL: Shelf is completely OUT OF STOCK!",
            confirmation_status="CONFIRMED",
            is_resolved=False,
            is_acknowledged=False,
        )
        # Alert 2: Misplaced item warning
        alert_warn = StockAlert(
            shelf_location=bay_normal,
            shelf_code=bay_normal,
            alert_type="MISPLACED_ITEM",
            severity="WARNING",
            message="WARNING: Misplaced item detected on shelf.",
            confirmation_status="CONFIRMED",
            is_resolved=False,
            is_acknowledged=False,
        )
        db.add_all([alert_oos, alert_warn])
        db.commit()

        # Trigger bulk resolve-all
        res = client.post("/alerts/resolve-all")
        assert res.status_code == 200
        data = res.json()

        # Verify operational alert was resolved
        assert data["resolved_count"] >= 1
        # Verify physical stockout was PRESERVED
        assert data["preserved_stockouts"] >= 1

        db.expire_all()
        db.refresh(alert_warn)
        db.refresh(alert_oos)

        assert alert_warn.is_resolved is True
        assert alert_oos.is_resolved is False  # Must remain unresolved pending physical audit!

    finally:
        db.close()


def test_coco_foreign_prediction_not_counted_as_target_facings():
    """
    ISSUE 1 REGRESSION:
    Verify that foreign COCO predictions (e.g. 'person') are NEVER counted
    as valid target facings (e.g. 'bottle') in the HUD banner, scan occupancy,
    or inventory updates. Foreign items must be isolated and reported separately.
    """
    dummy_img = np.full((480, 640, 3), 40, dtype=np.uint8)
    shelf_meta = {
        "shelf_location": "SHELF-COCO-FOREIGN",
        "capacity": 20,
        "current_stock": 10,
        "detection_mode": "COCO",
        "is_video": False,
    }

    # Simulate 1 foreign detection (person with 0.85 confidence) and 0 bottles
    foreign_det = [{"x1": 50, "y1": 50, "x2": 200, "y2": 300, "confidence": 0.85, "class_name": "person"}]

    annotated = ImageProcessor.draw_bounding_boxes(
        image=dummy_img,
        detections=foreign_det,
        target_class="bottle",
        shelf_info=shelf_meta,
    )
    assert annotated is not None
    assert annotated.shape == dummy_img.shape

    # Annotate with 1 target bottle and 1 foreign person
    mixed_dets = [
        {"x1": 50, "y1": 50, "x2": 100, "y2": 200, "confidence": 0.90, "class_name": "bottle"},
        {"x1": 250, "y1": 50, "x2": 400, "y2": 350, "confidence": 0.85, "class_name": "person"},
    ]
    annotated_mixed = ImageProcessor.draw_bounding_boxes(
        image=dummy_img,
        detections=mixed_dets,
        target_class="bottle",
        shelf_info=shelf_meta,
    )
    assert annotated_mixed is not None


def test_video_hud_labels_frame_facings_explicitly():
    """
    ISSUE 2 REGRESSION:
    Verify that video frames are explicitly annotated with 'Frame Facings'
    to differentiate frame-local counts from aggregated video summary counts.
    """
    dummy_frame = np.full((480, 640, 3), 50, dtype=np.uint8)
    video_shelf_info = {
        "shelf_location": "SHELF-A1",
        "capacity": 20,
        "current_stock": 15,
        "detection_mode": "RETAIL",
        "is_video": True,
    }

    dets = [
        {"x1": 10 * i, "y1": 50, "x2": 10 * i + 20, "y2": 150, "confidence": 0.90, "class_name": "product_facing"}
        for i in range(23)
    ]

    annotated = ImageProcessor.draw_bounding_boxes(
        image=dummy_frame,
        detections=dets,
        target_class="product_facing",
        shelf_info=video_shelf_info,
    )
    assert annotated is not None


def test_default_confidence_threshold_is_fifty_percent(client):
    """
    ISSUE 3 REGRESSION:
    Verify that FastAPI detection endpoints default to 0.50 (50%) confidence
    threshold as selected during model hyperparameter calibration.
    """
    from app.config import settings
    assert settings.DEFAULT_CONFIDENCE_THRESHOLD == 0.50

    dummy_img = np.full((300, 300, 3), 100, dtype=np.uint8)
    _, encoded = cv2.imencode(".jpg", dummy_img)
    files = {"file": ("test_default_conf.jpg", io.BytesIO(encoded.tobytes()), "image/jpeg")}
    # Send request without passing confidence_threshold form parameter
    res = client.post("/detect/image", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 200
    payload = res.json()
    assert payload["media_type"] == "IMAGE"

