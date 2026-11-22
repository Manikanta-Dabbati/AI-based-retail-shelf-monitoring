import io
import cv2
import numpy as np
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.models.detection_history import DetectionHistory
from app.database import SessionLocal


def test_scenario_image_upload_and_yolo_detection(client):
    """Scenario 1 & 2: Test image upload and YOLO detection."""
    # Create test image with bottles
    img = np.full((480, 640, 3), 190, dtype=np.uint8)
    # Draw bottle-like vertical rectangles
    cv2.rectangle(img, (100, 150), (160, 380), (40, 160, 80), -1)
    cv2.rectangle(img, (220, 150), (280, 380), (40, 160, 80), -1)

    _, encoded = cv2.imencode(".jpg", img)
    files = {"file": ("shelf_test.jpg", io.BytesIO(encoded.tobytes()), "image/jpeg")}
    data = {
        "shelf_location": "SHELF-SCENARIO-1",
        "confidence_threshold": "0.20",
        "enhance_lighting": "true",
        "target_class": "bottle",
    }

    res = client.post("/detect/image", files=files, data=data)
    assert res.status_code == 200
    res_json = res.json()
    assert res_json["media_type"] == "IMAGE"
    assert "annotated_image_url" in res_json
    assert res_json["processing_time_ms"] > 0
    assert "detections" in res_json


def test_scenario_empty_shelf_out_of_stock_alert(client):
    """Scenario 6: Test empty shelf detection and Critical Out-of-Stock alert."""
    # Completely blank image (empty shelf)
    empty_img = np.full((400, 500, 3), 240, dtype=np.uint8)
    _, encoded = cv2.imencode(".jpg", empty_img)

    files = {"file": ("empty_shelf.jpg", io.BytesIO(encoded.tobytes()), "image/jpeg")}
    data = {
        "shelf_location": "SHELF-EMPTY-TEST",
        "confidence_threshold": "0.35",
        "target_class": "bottle",
    }

    res = client.post("/detect/image", files=files, data=data)
    assert res.status_code == 200
    res_json = res.json()

    # 0 items detected
    assert res_json["target_count"] == 0
    assert res_json["inventory_status"] == "OUT_OF_STOCK"
    assert res_json["occupancy_rate"] == 0.0

    # Critical alert triggered
    assert any("OUT OF STOCK" in a for a in res_json["alerts_triggered"])

    # Verify directly in database
    db = SessionLocal()
    try:
        inv = db.query(Inventory).filter(Inventory.shelf_location == "SHELF-EMPTY-TEST").first()
        assert inv is not None
        assert inv.current_stock == 0
        assert inv.status == "OUT_OF_STOCK"

        alert = db.query(StockAlert).filter(
            StockAlert.shelf_location == "SHELF-EMPTY-TEST",
            StockAlert.alert_type == "OUT_OF_STOCK",
        ).first()
        assert alert is not None
        assert alert.severity == "CRITICAL"
    finally:
        db.close()


def test_scenario_inventory_updates_and_history(client):
    """Scenario 3, 4, 5, 7: Test inventory updates, low stock and history."""
    # Verify inventory summary reflects changes
    inv_res = client.get("/inventory/summary")
    assert inv_res.status_code == 200
    summary = inv_res.json()
    assert summary["out_of_stock_count"] >= 1

    # Verify history logs exist
    hist_res = client.get("/history?limit=10")
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert history["total_records"] > 0
    assert any(r["shelf_location"] == "SHELF-EMPTY-TEST" for r in history["records"])
