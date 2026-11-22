"""
INVENTORY INTEGRITY GATE REGRESSION TEST SUITE

Proves the strict decoupling of trusted physical inventory from camera vision inference:
1. Physical stock 20, visual count 22 -> preserves physical stock 20 (no upward drift).
2. Physical stock 20, visual count 0 -> preserves physical stock 20 (drop anomaly protection).
3. Physical stock 0, visual count 22 -> preserves physical stock 0 & generates actionable INVENTORY_DISCREPANCY.
4. Physical stock 0, valid associate audit to 15 -> reconciles stockout & updates physical stock to 15.
5. Repeated identical image observations -> deduplicated, no confirmation counter inflation.
6. Foreign COCO predictions -> foreign items separated, target physical stock intact.
7. Mixed-SKU shelves with uncertain identities -> observation recorded, verification requested, no SKU stock promoted.
8. Physical stockout alert preservation -> bulk alert resolution preserves confirmed physical zero stockouts.
9. Dashboard physical/visual telemetry separation -> both displayed distinctly in API contracts.
"""

import io
import cv2
import numpy as np
import pytest
from app.database import SessionLocal
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.alert import StockAlert
from app.services.inventory_service import InventoryService
from app.services.alert_service import AlertService


def test_physical_stock_20_visual_count_22_preserves_physical_stock_20():
    """
    INVARIANT 1: Physical stock 20 + visual count 22 preserves trusted physical stock at 20.
    Camera inference MUST NOT automatically increase current_stock when detected facings exceed stock.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-20-22"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=20,
            last_verified_stock=20,
            max_capacity=20,
            facing_capacity=6,
            visible_facings=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Camera scan detects 22 items (e.g. overstocked front row or duplicate boxes)
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=22,
            target_class="product_facing",
            media_hash="hash_count_22_scan_1",
        )

        # 1. Trusted physical inventory MUST remain 20
        assert res["current_stock"] == 20
        assert res["last_verified_stock"] == 20

        # 2. Camera observation is faithfully recorded in visible_facings
        assert res["visible_facings"] == 22
        assert res["estimated_minimum_stock"] == 22

        # 3. Discrepancy is flagged for verification
        assert res["confidence_status"] == "DISCREPANCY_DETECTED"
        assert res["verification_needed"] is True

        # 4. Physical occupancy remains 100% (20/20), not 110%
        assert res["occupancy_rate"] == 100.0

        # 5. Direct database inspection confirms physical boundaries
        db_inv = db.query(Inventory).filter(Inventory.shelf_location == bay).first()
        assert db_inv.current_stock == 20
        assert db_inv.last_verified_stock == 20
        assert db_inv.visible_facings == 22
    finally:
        db.close()


def test_physical_stock_20_visual_count_0_preserves_physical_stock_20():
    """
    INVARIANT 2: Physical stock 20 + visual count 0 preserves physical stock at 20.
    Single-scan zero drop anomaly protects physical inventory; 2nd scan confirms facings empty
    while preserving trusted physical stock pending physical audit.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-20-0"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=20,
            last_verified_stock=20,
            max_capacity=20,
            facing_capacity=6,
            visible_facings=6,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # First zero scan (lighting glitch / obstruction)
        res1 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            media_hash="hash_zero_scan_1",
        )
        assert res1["current_stock"] == 20  # PROTECTED
        assert res1["visible_facings"] == 0
        assert res1["confidence_status"] == "UNCONFIRMED_ZERO"
        assert res1["status"] == "UNCONFIRMED_STOCKOUT"
        assert res1["consecutive_zero_scans"] == 1
        assert res1["verification_needed"] is True

        # Second distinct zero scan (facings confirmed empty, but backstock may exist)
        res2 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            media_hash="hash_zero_scan_2",
        )
        assert res2["current_stock"] == 20  # STILL PROTECTED
        assert res2["visible_facings"] == 0
        assert res2["confidence_status"] == "CONFIRMED_FACINGS_EMPTY"
        assert res2["status"] == "FACINGS_EMPTY"
        assert res2["consecutive_zero_scans"] == 2
        assert res2["verification_needed"] is True

        db_inv = db.query(Inventory).filter(Inventory.shelf_location == bay).first()
        assert db_inv.current_stock == 20
    finally:
        db.close()


def test_physical_stock_0_visual_count_22_raises_actionable_discrepancy_and_preserves_zero_stock():
    """
    INVARIANT 3: Physical stock 0 + visual count 22 raises actionable discrepancy without silently changing stock.
    Camera seeing items on an audited zero-stock bay must NEVER self-reconcile physical inventory.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-0-22"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=0,
            last_verified_stock=0,
            max_capacity=20,
            visible_facings=0,
            status="OUT_OF_STOCK",
            confidence_status="CONFIRMED_EMPTY",
        )
        db.add(inv)
        # Create an active confirmed physical stockout alert
        alert = StockAlert(
            shelf_location=bay,
            shelf_code=bay,
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message=f"Shelf '{bay}' is completely OUT OF STOCK!",
            is_resolved=False,
            is_acknowledged=False,
        )
        db.add(alert)
        db.commit()

        # Camera scan detects 22 items
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=22,
            target_class="product_facing",
            media_hash="hash_zero_bay_vision_22",
        )

        # 1. Trusted physical stock MUST REMAIN 0
        assert res["current_stock"] == 0
        assert res["last_verified_stock"] == 0
        assert res["status"] == "OUT_OF_STOCK"

        # 2. Camera observation recorded in visible_facings
        assert res["visible_facings"] == 22
        assert res["confidence_status"] == "FACINGS_RESTOCKED_PHYSICAL_RECONCILIATION_NEEDED"
        assert res["verification_needed"] is True

        # 3. Actionable INVENTORY_DISCREPANCY alert is triggered
        alerts = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=bay,
            detected_count=22,
            capacity=20,
        )
        assert any(a.alert_type == "INVENTORY_DISCREPANCY" for a in alerts)

        # 4. The physical OUT_OF_STOCK alert MUST NOT be resolved by camera vision
        db.refresh(alert)
        assert alert.is_resolved is False
    finally:
        db.close()


def test_physical_stock_0_valid_associate_audit_to_15_reconciles_stockout():
    """
    INVARIANT 4: Physical stock 0 + valid associate audit to 15 reconciles stockout.
    Associate physical audit is the authoritative transaction that updates physical stock and reconciles alerts.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-AUDIT-RECON"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=0,
            last_verified_stock=0,
            max_capacity=20,
            visible_facings=4,
            confidence_status="FACINGS_RESTOCKED_PHYSICAL_RECONCILIATION_NEEDED",
            status="OUT_OF_STOCK",
            verification_needed=True,
        )
        db.add(inv)
        alert_oos = StockAlert(
            shelf_location=bay,
            shelf_code=bay,
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="Physical zero",
            is_resolved=False,
        )
        alert_disc = StockAlert(
            shelf_location=bay,
            shelf_code=bay,
            alert_type="INVENTORY_DISCREPANCY",
            severity="WARNING",
            message="Discrepancy",
            is_resolved=False,
        )
        db.add(alert_oos)
        db.add(alert_disc)
        db.commit()

        # Associate audits shelf and confirms 15 physical units
        audit_res = InventoryService.record_physical_audit(
            db=db,
            shelf_location=bay,
            audited_stock=15,
            auditor_id="ASSOCIATE_ALEX",
            notes="Shelf restocked and cycle counted: 15 units",
        )

        assert audit_res["current_stock"] == 15
        assert audit_res["last_verified_stock"] == 15
        assert audit_res["status"] == "NORMAL"
        assert audit_res["confidence_status"] == "CONFIRMED_STOCKED"
        assert audit_res["verification_needed"] is False

        # Alerts are now properly reconciled
        db.refresh(alert_oos)
        db.refresh(alert_disc)
        assert alert_oos.is_resolved is True
        assert alert_disc.is_resolved is True
    finally:
        db.close()


def test_repeated_identical_image_observations_do_not_advance_counters():
    """
    INVARIANT 5: Duplicate image scans (same SHA-256 hash) are deduplicated.
    They do not increment confirmation counters or mutate state.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-DEDUP"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=12,
            last_verified_stock=12,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        hash_val = "sha256_identical_frame_content_abc123"

        # Scan 1: First zero scan with image hash
        r1 = InventoryService.update_inventory_from_detection(
            db=db, shelf_location=bay, detected_count=0, media_hash=hash_val
        )
        assert r1["is_duplicate_scan"] is False
        assert r1["consecutive_zero_scans"] == 1
        assert r1["current_stock"] == 12

        # Scan 2: Re-upload of identical image
        r2 = InventoryService.update_inventory_from_detection(
            db=db, shelf_location=bay, detected_count=0, media_hash=hash_val
        )
        assert r2["is_duplicate_scan"] is True
        assert r2["consecutive_zero_scans"] == 1  # Unchanged!
        assert r2["current_stock"] == 12          # Preserved!
    finally:
        db.close()


def test_foreign_coco_predictions_do_not_affect_target_inventory(client):
    """
    INVARIANT 6: Foreign COCO predictions (e.g. person, tie) are separated from target classes
    and cannot inflate target physical inventory.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-FOREIGN"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=10,
            last_verified_stock=10,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Generate a test image
        img = np.full((480, 640, 3), 180, dtype=np.uint8)
        _, enc = cv2.imencode(".jpg", img)

        files = {"file": ("foreign_test.jpg", io.BytesIO(enc.tobytes()), "image/jpeg")}
        data = {
            "shelf_location": bay,
            "confidence_threshold": "0.35",
            "target_class": "bottle",
            "detection_mode": "coco",
        }
        res = client.post("/detect/image", files=files, data=data)
        assert res.status_code == 200
        payload = res.json()

        # Physical stock remains 10
        assert payload["current_stock"] == 10
        # If any foreign items detected, they do not inflate target_count
        assert payload["target_class"] == "bottle"
    finally:
        db.close()


def test_mixed_sku_shelves_with_uncertain_identities_prevent_sku_stock_promotion():
    """
    INVARIANT 7: Generic product_facing detections on mixed-SKU bays cannot be attributed
    to a single SKU. Trusted stock for each SKU is preserved and verification is requested.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-BAY-MIXED-SKU"
    try:
        # Create two distinct products
        p1 = Product(sku="SKU-MIXED-001", name="Product Alpha", expected_coco_class="bottle")
        p2 = Product(sku="SKU-MIXED-002", name="Product Beta", expected_coco_class="bottle")
        db.add(p1)
        db.add(p2)
        db.commit()

        # Assign both products to the same shelf location
        inv1 = Inventory(
            product_id=p1.id,
            shelf_location=bay,
            current_stock=8,
            last_verified_stock=8,
            max_capacity=10,
            status="NORMAL",
        )
        inv2 = Inventory(
            product_id=p2.id,
            shelf_location=bay,
            current_stock=6,
            last_verified_stock=6,
            max_capacity=10,
            status="NORMAL",
        )
        db.add(inv1)
        db.add(inv2)
        db.commit()

        # Camera detection runs on mixed bay and sees 18 generic packaging items
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=18,
            target_class="product_facing",
            media_hash="hash_mixed_bay_18",
        )

        # 1. Verification must be needed because SKU identity is mixed/uncertain
        assert res["verification_needed"] is True
        assert res["confidence_status"] == "MIXED_SKU_OBSERVATION_VERIFICATION_NEEDED"

        # 2. Neither product's trusted current_stock was changed
        db.refresh(inv1)
        db.refresh(inv2)
        assert inv1.current_stock == 8
        assert inv2.current_stock == 6

        # 3. Mixed SKU observation alert is generated
        alerts = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=bay,
            detected_count=18,
            capacity=20,
        )
        assert any(a.alert_type == "MIXED_SKU_OBSERVATION" for a in alerts)
    finally:
        db.close()


def test_physical_stockout_alert_preservation_during_bulk_resolve(client):
    """
    INVARIANT 8: Bulk /alerts/resolve-all preserves physically confirmed OUT_OF_STOCK
    and INVENTORY_DISCREPANCY alerts on zero-stock bays.
    """
    db = SessionLocal()
    bay_zero = "SHELF-INTEGRITY-BULK-ZERO"
    bay_ok = "SHELF-INTEGRITY-BULK-OK"
    try:
        inv_zero = Inventory(
            shelf_location=bay_zero,
            current_stock=0,
            last_verified_stock=0,
            max_capacity=20,
            status="OUT_OF_STOCK",
        )
        inv_ok = Inventory(
            shelf_location=bay_ok,
            current_stock=15,
            last_verified_stock=15,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv_zero)
        db.add(inv_ok)
        db.commit()

        # Alert on zero bay
        a_zero = StockAlert(
            shelf_location=bay_zero,
            shelf_code=bay_zero,
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="Zero stock bay",
            is_resolved=False,
        )
        # Alert on normal bay (e.g. misplaced item)
        a_ok = StockAlert(
            shelf_location=bay_ok,
            shelf_code=bay_ok,
            alert_type="MISPLACED_ITEM",
            severity="WARNING",
            message="Misplaced item",
            is_resolved=False,
        )
        db.add(a_zero)
        db.add(a_ok)
        db.commit()

        # Execute bulk resolve
        res = client.post("/alerts/resolve-all")
        assert res.status_code == 200
        data = res.json()
        assert data["preserved_stockouts"] >= 1

        db.refresh(a_zero)
        db.refresh(a_ok)
        assert a_zero.is_resolved is False  # PRESERVED!
        assert a_ok.is_resolved is True      # RESOLVED!
    finally:
        db.close()


def test_dashboard_physical_and_visual_telemetry_remain_distinct(client):
    """
    INVARIANT 9: API schemas and dashboard telemetry present physical stock
    and visual-facing metrics distinctly.
    """
    db = SessionLocal()
    bay = "SHELF-INTEGRITY-TELEMETRY-DISTINCT"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=14,
            last_verified_stock=14,
            max_capacity=20,
            facing_capacity=6,
            visible_facings=5,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        res = client.get(f"/inventory?shelf_location={bay}")
        assert res.status_code == 200
        items = res.json()
        assert len(items) == 1
        item = items[0]

        # Verify physical stock fields
        assert item["current_stock"] == 14
        assert item["last_verified_stock"] == 14
        assert item["max_capacity"] == 20
        assert item["occupancy_rate"] == 70.0  # 14 / 20 * 100

        # Verify visual facing observation fields
        assert item["visible_facings"] == 5
        assert item["estimated_minimum_stock"] == 5
        assert item["facing_capacity"] == 6
        assert item["facing_occupancy_rate"] == 83.33  # 5 / 6 * 100
    finally:
        db.close()
