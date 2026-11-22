import io
import cv2
import numpy as np
import pytest
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.services.inventory_service import InventoryService
from app.services.alert_service import AlertService
from app.services.image_processing import ImageProcessor
from app.config import settings


def test_unsupported_coco_class_rejected_422(client):
    """PRD-01: Verify that invalid or unsupported COCO classes are rejected with HTTP 422."""
    payload = {
        "sku": "INVALID-CLASS-SKU",
        "name": "Invalid Class Product",
        "category": "Snacks",
        "price": 1.99,
        "expected_coco_class": "flying_saucer",  # Not an 80 COCO class
        "min_threshold": 4,
        "max_capacity": 20,
    }
    res = client.post("/products", json=payload)
    assert res.status_code == 422
    data = res.json()
    assert "Unsupported detection class" in str(data)


def test_zero_capacity_boundary_safety():
    """ALT-01: Verify zero-capacity calculations do not raise ZeroDivisionError."""
    # InventoryService status calculation
    status_str, rate = InventoryService.calculate_status(detected_count=5, capacity=0)
    assert status_str == "UNKNOWN"
    assert rate == 0.0

    # Negative capacity
    status_neg, rate_neg = InventoryService.calculate_status(detected_count=5, capacity=-10)
    assert status_neg == "UNKNOWN"
    assert rate_neg == 0.0


def test_drop_anomaly_preserves_stock_then_confirms_facings_empty(client):
    """INV-02: Single scan zero detection preserves stock; 2nd scan with distinct media confirms facings empty without wiping physical stock."""
    from app.database import SessionLocal
    db = SessionLocal()
    shelf_bay = "SHELF-DROP-ANOMALY-TEST"

    try:
        # 1. Setup initially stocked shelf with 12 bottles
        inv = Inventory(
            shelf_location=shelf_bay,
            current_stock=12,
            last_verified_stock=12,
            max_capacity=20,
            visible_facings=6,
            confidence_status="CONFIRMED",
            consecutive_zero_scans=0,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # 2. Scan 1: First zero scan (distinct image hash 1)
        scan1 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=shelf_bay,
            detected_count=0,
            target_class="bottle",
            media_hash="hash_image_scan_1",
        )

        # Verify stock was NOT wiped to zero
        assert scan1["current_stock"] == 12
        assert scan1["visible_facings"] == 0
        assert scan1["confidence_status"] == "UNCONFIRMED_ZERO"
        assert scan1["status"] == "UNCONFIRMED_STOCKOUT"
        assert scan1["verification_needed"] is True
        assert scan1["is_duplicate_scan"] is False

        # Verify warning alert was generated, not critical
        alerts1 = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=shelf_bay,
            detected_count=0,
            capacity=20,
        )
        assert len(alerts1) == 1
        assert alerts1[0].alert_type == "UNCONFIRMED_STOCKOUT"
        assert alerts1[0].severity == "WARNING"

        # 3. Repeated Scan with SAME image hash (Duplicate observation)
        scan_dup = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=shelf_bay,
            detected_count=0,
            target_class="bottle",
            media_hash="hash_image_scan_1",
        )
        assert scan_dup["is_duplicate_scan"] is True
        assert scan_dup["consecutive_zero_scans"] == 1  # Did NOT advance confirmation count!
        assert scan_dup["current_stock"] == 12

        # 4. Scan 2: Second distinct scan (new image hash 2) -> CONFIRMED FACINGS EMPTY
        scan2 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=shelf_bay,
            detected_count=0,
            target_class="bottle",
            media_hash="hash_image_scan_2",
        )

        # CRITICAL TASK 2 VERIFICATION:
        # Two consecutive zero scans do NOT wipe physical inventory!
        # current_stock is preserved at 12, while confidence_status confirms facings are empty!
        assert scan2["current_stock"] == 12
        assert scan2["visible_facings"] == 0
        assert scan2["confidence_status"] == "CONFIRMED_FACINGS_EMPTY"
        assert scan2["status"] == "FACINGS_EMPTY"
        assert scan2["verification_needed"] is True
        assert scan2["is_duplicate_scan"] is False

        alerts2 = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=shelf_bay,
            detected_count=0,
            capacity=20,
        )
        assert any(a.alert_type == "FACINGS_EMPTY" and a.severity == "WARNING" for a in alerts2)

    finally:
        db.close()


def test_coco_classes_can_and_box_rejected_422(client):
    """PRD-01 & TASK 3: Explicitly verify 'can' and 'box' are rejected as non-COCO80 classes."""
    from ultralytics import YOLO
    model = YOLO("backend/weights/yolov8n.pt")
    assert "can" not in model.names.values()
    assert "box" not in model.names.values()

    # Reject 'can'
    res_can = client.post("/products", json={
        "sku": "BEV-CAN-TEST",
        "name": "Soda Can",
        "category": "Beverages",
        "price": 1.50,
        "expected_coco_class": "can",
        "min_threshold": 5,
        "max_capacity": 20,
    })
    assert res_can.status_code == 422
    assert "Unsupported detection class 'can'" in str(res_can.json())

    # Reject 'box'
    res_box = client.post("/products", json={
        "sku": "SNK-BOX-TEST",
        "name": "Cereal Box",
        "category": "Snacks",
        "price": 4.50,
        "expected_coco_class": "box",
        "min_threshold": 5,
        "max_capacity": 20,
    })
    assert res_box.status_code == 422
    assert "Unsupported detection class 'box'" in str(res_box.json())

    # Accept valid COCO classes 'bottle' and 'cup'
    res_bottle = client.post("/products", json={
        "sku": "BEV-BOT-VALID-01",
        "name": "Valid Spring Water Bottle",
        "category": "Beverages",
        "price": 1.99,
        "expected_coco_class": "bottle",
        "min_threshold": 5,
        "max_capacity": 20,
    })
    assert res_bottle.status_code == 201


def test_physical_inventory_audit_lifecycle(client):
    """TASK 2: Associate physical audit is the independent verification that adjusts trusted stock."""
    from app.database import SessionLocal
    db = SessionLocal()
    shelf_bay = "SHELF-AUDIT-TEST"

    try:
        inv = Inventory(
            shelf_location=shelf_bay,
            current_stock=10,
            last_verified_stock=10,
            max_capacity=20,
            visible_facings=0,
            facing_status="CONFIRMED_FACINGS_EMPTY",
            confidence_status="CONFIRMED_FACINGS_EMPTY",
            consecutive_zero_scans=2,
            verification_needed=True,
            status="FACINGS_EMPTY",
        )
        db.add(inv)
        db.commit()
        inv_id = inv.id

        # 1. Associate audits and confirms bay is physically OUT OF STOCK (0 items)
        audit_payload = {
            "audited_stock": 0,
            "auditor_id": "ASSOCIATE_SARAH",
            "notes": "Backstock checked, completely depleted",
        }
        res = client.post(f"/inventory/{inv_id}/audit", json=audit_payload)
        assert res.status_code == 200
        data = res.json()
        assert data["current_stock"] == 0
        assert data["last_verified_stock"] == 0
        assert data["status"] == "OUT_OF_STOCK"
        assert data["confidence_status"] == "CONFIRMED_EMPTY"
        assert data["verification_needed"] is False

        # 2. Restock audit: Associate restocks 18 units
        restock_payload = {
            "audited_stock": 18,
            "auditor_id": "ASSOCIATE_SARAH",
            "notes": "Full restock from warehouse delivery",
        }
        res_restock = client.post(f"/inventory/{inv_id}/audit", json=restock_payload)
        assert res_restock.status_code == 200
        data_restock = res_restock.json()
        assert data_restock["current_stock"] == 18
        assert data_restock["last_verified_stock"] == 18
        assert data_restock["status"] == "NORMAL"
        assert data_restock["confidence_status"] == "CONFIRMED_STOCKED"

    finally:
        db.close()


def test_oversized_image_upload_rejected_413(client):
    """TASK 7 & SEC-02: Image upload exceeding 25MB is rejected with HTTP 413."""
    # Create virtual byte stream slightly exceeding 25MB
    large_size = 25 * 1024 * 1024 + 1024
    large_bytes = io.BytesIO(b"0" * large_size)

    files = {"file": ("oversized.jpg", large_bytes, "image/jpeg")}
    res = client.post("/detect/image", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 413
    assert "exceeds maximum allowable size of 25 MB" in res.json()["detail"]


def test_oversized_video_upload_rejected_413(client):
    """TASK 7 & SEC-02: Video upload exceeding 100MB is rejected with HTTP 413."""
    large_size = 100 * 1024 * 1024 + 1024
    large_bytes = io.BytesIO(b"0" * large_size)

    files = {"file": ("oversized.mp4", large_bytes, "video/mp4")}
    res = client.post("/detect/video", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 413
    assert "exceeds maximum allowable size of 100 MB" in res.json()["detail"]


def test_invalid_image_format_rejected_400(client):
    """TASK 7: Unsupported file extensions return HTTP 400."""
    files = {"file": ("malicious.exe", io.BytesIO(b"MZ12345"), "application/x-msdownload")}
    res = client.post("/detect/image", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 400
    assert "Unsupported image format" in res.json()["detail"]


def test_repeated_schema_migrations_preserve_data(tmp_path):
    """TASK 7: Repeated execution of migrate_schema preserves existing records and tables."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database import Base, migrate_schema

    db_path = tmp_path / "legacy_test.db"
    test_engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=test_engine)

    # Insert a product and inventory row
    TestSession = sessionmaker(bind=test_engine)
    session = TestSession()
    prod = Product(
        sku="TEST-SKU-MIGRATE",
        name="Migration Test Item",
        category="Test",
        price=5.00,
        expected_coco_class="bottle",
    )
    session.add(prod)
    session.commit()

    inv = Inventory(
        product_id=prod.id,
        shelf_location="SHELF-MIGRATE-01",
        current_stock=8,
        max_capacity=20,
    )
    session.add(inv)
    session.commit()
    session.close()

    # Execute migrate_schema multiple times
    migrate_schema(bind_engine=test_engine)
    migrate_schema(bind_engine=test_engine)
    migrate_schema(bind_engine=test_engine)

    # Verify rows still exist with all expected columns
    session = TestSession()
    inv_read = session.query(Inventory).filter(Inventory.shelf_location == "SHELF-MIGRATE-01").first()
    assert inv_read is not None
    assert inv_read.current_stock == 8
    assert inv_read.visible_facings == 0
    assert inv_read.confidence_status == "CONFIRMED"
    session.close()


def test_alert_acknowledgement_does_not_resolve(client):
    """ALT-02: Acknowledging an alert does NOT mark it as resolved."""
    from app.database import SessionLocal
    db = SessionLocal()

    try:
        alert = AlertService._create_if_not_duplicate(
            db=db,
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="Test low stock alert for acknowledgement test",
            shelf_location="SHELF-ACK-TEST",
        )
        assert alert is not None
        alert_id = alert.id

        # 1. Acknowledge the alert
        ack_res = client.post(f"/alerts/{alert_id}/acknowledge")
        assert ack_res.status_code == 200
        ack_data = ack_res.json()
        assert ack_data["is_acknowledged"] is True
        assert ack_data["is_resolved"] is False  # Acknowledged must NOT resolve!

        # Expire local session cache to read freshly committed transaction from API
        db.expire_all()
        db_alert = db.query(StockAlert).filter(StockAlert.id == alert_id).first()
        assert db_alert.is_acknowledged is True
        assert db_alert.is_resolved is False

        # 2. Resolve the alert
        res_res = client.post(f"/alerts/{alert_id}/resolve")
        assert res_res.status_code == 200
        res_data = res_res.json()
        assert res_data["is_resolved"] is True

        db.expire_all()
        db.refresh(db_alert)
        assert db_alert.is_resolved is True
        assert db_alert.resolved_by == "STORE_STAFF"

    finally:
        db.close()


def test_auto_resolve_alerts_on_restock(client):
    """ALT-02: Vision detection confirming NORMAL stock automatically resolves historical alerts."""
    from app.database import SessionLocal
    db = SessionLocal()
    bay = "SHELF-RESTOCK-AUTO-TEST"

    try:
        # Create an unresolved out-of-stock alert
        alert = StockAlert(
            shelf_location=bay,
            shelf_code=bay,
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="Shelf empty",
            is_resolved=False,
            is_acknowledged=False,
        )
        db.add(alert)
        db.commit()

        # Update inventory with restocked count (18 of 20 = 90% = NORMAL)
        InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=18,
            target_class="bottle",
        )

        # Verify alert was auto-resolved
        db.refresh(alert)
        assert alert.is_resolved is True
        assert alert.resolved_by == "SYSTEM_VISION_RESTOCK_VERIFIED"
        assert alert.resolved_at is not None

    finally:
        db.close()


def test_video_counting_peak_not_inflated_by_frames(tmp_path):
    """VID-01: Detections across video frames are not summed cumulatively as physical inventory."""
    video_file = tmp_path / "steady_shelf.mp4"
    out_video_file = tmp_path / "annotated_steady.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(str(video_file), fourcc, 10.0, (320, 240))
    for _ in range(8):
        frame = np.full((240, 320, 3), 160, dtype=np.uint8)
        out.write(frame)
    out.release()

    # Mock detector that consistently sees exactly 3 bottles per frame
    def mock_detector(frame):
        return {
            "detections": [
                {"class_name": "bottle", "confidence": 0.85, "x1": 10, "y1": 20, "x2": 50, "y2": 100},
                {"class_name": "bottle", "confidence": 0.82, "x1": 60, "y1": 20, "x2": 100, "y2": 100},
                {"class_name": "bottle", "confidence": 0.79, "x1": 110, "y1": 20, "x2": 150, "y2": 100},
            ],
            "total_detected": 3,
        }

    summary = ImageProcessor.process_video_feed(
        video_path=video_file,
        output_video_path=out_video_file,
        detector_func=mock_detector,
        target_class="bottle",
        sample_interval=1,
    )

    # Detections should report 3 bottles, NOT 3 * 8 = 24 bottles!
    assert summary["frames_processed"] == 8
    assert summary["aggregated_classes"]["bottle"] == 3
    assert summary["representative_target_count"] == 3
    assert summary["average_target_count"] == 3.0
    assert summary["latest_target_count"] == 3


def test_upload_image_too_small_rejected_400(client):
    """SEC-02: Corrupted or degenerate images (<10x10) are rejected."""
    tiny_img = np.full((5, 5, 3), 100, dtype=np.uint8)
    _, encoded = cv2.imencode(".jpg", tiny_img)

    files = {"file": ("tiny.jpg", io.BytesIO(encoded.tobytes()), "image/jpeg")}
    res = client.post("/detect/image", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 400
    assert "dimensions are too small" in res.json()["detail"]


def test_visual_restock_does_not_autoresolve_physically_verified_zero(client):
    """
    GOAL OBJ-3: Visual restocking must NOT auto-resolve a physically verified zero-stock
    condition without associate physical reconciliation.
    """
    from app.database import SessionLocal
    db = SessionLocal()
    bay = "SHELF-PHYSICAL-ZERO-BAY"

    try:
        # 1. Setup inventory bay
        inv = Inventory(
            shelf_location=bay,
            current_stock=10,
            last_verified_stock=10,
            max_capacity=20,
            visible_facings=6,
            confidence_status="CONFIRMED",
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # 2. Associate conducts physical audit confirming ZERO stock
        audit_res = InventoryService.record_physical_audit(
            db=db,
            shelf_location=bay,
            audited_stock=0,
            auditor_id="ASSOCIATE-JANE",
            notes="Shelf completely emptied for cycle count",
        )
        assert audit_res["current_stock"] == 0
        assert audit_res["last_verified_stock"] == 0
        assert audit_res["status"] == "OUT_OF_STOCK"

        # Check that an OUT_OF_STOCK alert was generated
        active_alert = db.query(StockAlert).filter(
            StockAlert.shelf_location == bay,
            StockAlert.alert_type == "OUT_OF_STOCK",
            StockAlert.is_resolved == False,
        ).first()
        assert active_alert is not None

        # 3. Camera subsequently sees 4 bottles on shelf (front facings placed)
        vision_res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=4,
            target_class="bottle",
            media_hash="hash_restock_vision_1",
        )

        # Visible facings are updated
        assert vision_res["visible_facings"] == 4
        # BUT confidence status flags reconciliation needed because physical audit had zeroed it
        assert vision_res["confidence_status"] == "FACINGS_RESTOCKED_PHYSICAL_RECONCILIATION_NEEDED"
        assert vision_res["verification_needed"] is True

        # CRITICAL ASSERTION: The physically verified OUT_OF_STOCK alert must NOT be auto-resolved!
        db.expire_all()
        db.refresh(active_alert)
        assert active_alert.is_resolved is False

        # 4. Associate physically reconciles the bay (reconciliation audit)
        recon_res = InventoryService.record_physical_audit(
            db=db,
            shelf_location=bay,
            audited_stock=14,
            auditor_id="ASSOCIATE-JANE",
            notes="Restocked and verified 14 units",
        )
        assert recon_res["current_stock"] == 14
        assert recon_res["last_verified_stock"] == 14
        assert recon_res["verification_needed"] is False

        # NOW the OUT_OF_STOCK alert is properly resolved!
        db.expire_all()
        db.refresh(active_alert)
        assert active_alert.is_resolved is True
        assert active_alert.resolved_by == "SYSTEM_VISION_RESTOCK_VERIFIED"

    finally:
        db.close()

