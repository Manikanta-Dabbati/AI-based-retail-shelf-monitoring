"""
Regression test suite verifying the 10 realistic retail intelligence scenarios:
1. Fully stocked shelf bay.
2. Partially empty shelf bay.
3. Completely empty shelf bay (drop anomaly protection).
4. Visible products with unverified backstock (facing vs physical stock separation).
5. Repeated uploads of identical image (duplicate scan deduplication).
6. Two visually similar images of the same unchanged shelf bay.
7. Camera obstruction safety (preventing false physical stock wipes).
8. Poor illumination and CLAHE enhancement.
9. Shelf selection and planogram auto-initialization safety.
10. Products outside configured planogram (foreign/misplaced item detection).
"""

import hashlib
import cv2
import numpy as np
import pytest
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.services.inventory_service import InventoryService
from app.services.alert_service import AlertService
from app.services.image_processing import OpenCVImageProcessor
from app.config import settings
from app.database import SessionLocal


def test_scenario_1_fully_stocked_shelf():
    """Scenario 1: Fully stocked shelf bay (occupancy >= 80%) remains NORMAL with no alerts."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-1"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=20,
            last_verified_stock=20,
            max_capacity=20,
            visible_facings=6,
            confidence_status="CONFIRMED",
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Update from detection: 18 facings on capacity 20 -> 90% occupancy
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=18,
            target_class="product_facing",
            media_hash="hash_scen_1_stocked",
        )

        assert res["status"] == "NORMAL"
        assert res["confidence_status"] == "CONFIRMED_STOCKED"
        assert res["visible_facings"] == 18

        alerts = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=bay,
            detected_count=18,
            capacity=20,
        )
        assert len(alerts) == 0  # Zero alerts on fully stocked bay
    finally:
        db.close()


def test_scenario_2_partially_empty_shelf():
    """Scenario 2: Partially empty shelf bay (detected count <= low limit) triggers LOW_STOCK alert."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-2"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=4,
            last_verified_stock=4,
            max_capacity=20,
            visible_facings=4,
            confidence_status="CONFIRMED_STOCKED",
            status="LOW_STOCK",
        )
        db.add(inv)
        db.commit()

        # Update from detection: 4 units (20% occupancy < 30% low threshold)
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=4,
            target_class="product_facing",
            media_hash="hash_scen_2_low",
        )

        assert res["status"] == "LOW_STOCK"
        assert res["confidence_status"] == "CONFIRMED_STOCKED"
        assert res["visible_facings"] == 4

        alerts = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=bay,
            detected_count=4,
            capacity=20,
        )
        assert len(alerts) == 1
        assert alerts[0].alert_type == "LOW_STOCK"
        assert alerts[0].severity == "WARNING"
    finally:
        db.close()


def test_scenario_3_completely_empty_shelf_drop_anomaly():
    """Scenario 3: Single-scan zero drop protects physical inventory, 2nd distinct scan confirms facings empty."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-3"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=14,
            last_verified_stock=14,
            max_capacity=20,
            visible_facings=6,
            confidence_status="CONFIRMED",
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Scan 1: First 0 count -> UNCONFIRMED_ZERO
        res1 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            target_class="product_facing",
            media_hash="hash_scen_3_empty_1",
        )
        assert res1["current_stock"] == 14  # Protected! Not wiped!
        assert res1["visible_facings"] == 0
        assert res1["confidence_status"] == "UNCONFIRMED_ZERO"
        assert res1["status"] == "UNCONFIRMED_STOCKOUT"

        # Scan 2: Second distinct 0 count -> CONFIRMED_FACINGS_EMPTY
        res2 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            target_class="product_facing",
            media_hash="hash_scen_3_empty_2",
        )
        assert res2["current_stock"] == 14  # Physical stock still protected!
        assert res2["visible_facings"] == 0
        assert res2["confidence_status"] == "CONFIRMED_FACINGS_EMPTY"
        assert res2["status"] == "FACINGS_EMPTY"
    finally:
        db.close()


def test_scenario_4_visible_products_without_verified_backstock():
    """Scenario 4: Camera facings count (6) is separate from total backstock depth (20)."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-4"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=18,
            last_verified_stock=18,
            max_capacity=20,
            facing_capacity=6,
            visible_facings=6,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Associate audits only 8 physical units in backstock
        audited = InventoryService.record_physical_audit(
            db=db,
            shelf_location=bay,
            audited_stock=8,
            auditor_id="ASSOCIATE_JANE",
        )
        assert audited["current_stock"] == 8
        assert audited["last_verified_stock"] == 8
        # Visible facings remains 6 (camera observation untouched by manual audit)
        assert audited["visible_facings"] == 6
    finally:
        db.close()


def test_scenario_5_repeated_uploads_of_identical_image():
    """Scenario 5: Repeated uploads of the exact same image hash are deduplicated and do not advance confirmations."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-5"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=10,
            last_verified_stock=10,
            max_capacity=20,
            consecutive_zero_scans=0,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # First scan with image A
        res_a = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            media_hash="sha256_scen_5_same_image",
        )
        assert res_a["is_duplicate_scan"] is False
        assert res_a["consecutive_zero_scans"] == 1

        # Second scan with SAME image A
        res_dup = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            media_hash="sha256_scen_5_same_image",
        )
        assert res_dup["is_duplicate_scan"] is True
        assert res_dup["consecutive_zero_scans"] == 1  # Did NOT advance!
    finally:
        db.close()


def test_scenario_6_two_visually_similar_images_of_unchanged_shelf():
    """Scenario 6: Two distinct images of unchanged shelf maintain stable NORMAL state without thrashing."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-6"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=15,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # First angle image
        res1 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=15,
            media_hash="hash_scen_6_angle_1",
        )
        assert res1["status"] == "NORMAL"

        # Second angle image (slightly different perspective, same count)
        res2 = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=14,
            media_hash="hash_scen_6_angle_2",
        )
        assert res2["status"] == "NORMAL"
        assert res2["confidence_status"] == "CONFIRMED_STOCKED"
    finally:
        db.close()


def test_scenario_7_camera_obstruction_safety():
    """Scenario 7: Camera obstruction (trolley / hand) causing 0 detection triggers warning, never wipes stock."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-7"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=18,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Obstructed camera detection yields 0 facings
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=bay,
            detected_count=0,
            media_hash="hash_scen_7_obstruction",
        )
        assert res["current_stock"] == 18  # Trusted stock remains intact
        assert res["status"] == "UNCONFIRMED_STOCKOUT"
        assert res["confidence_status"] == "UNCONFIRMED_ZERO"
    finally:
        db.close()


def test_scenario_8_poor_illumination_clahe_enhancement():
    """Scenario 8: CLAHE lighting enhancement enhances dim aisle image without altering image dimensions."""
    dark_shelf = np.zeros((480, 640, 3), dtype=np.uint8) + 30  # Dim dark aisle
    enhanced = OpenCVImageProcessor.enhance_shelf_lighting(dark_shelf)
    assert enhanced.shape == dark_shelf.shape
    assert enhanced.dtype == np.uint8
    assert np.mean(enhanced) >= np.mean(dark_shelf)  # Normalized luminosity


def test_scenario_9_unconfigured_shelf_selection_safety():
    """Scenario 9: Scanning a shelf location with no prior inventory record creates safe defaults."""
    db = SessionLocal()
    new_bay = "SHELF-UNCONFIGURED-BAY-99"
    try:
        res = InventoryService.update_inventory_from_detection(
            db=db,
            shelf_location=new_bay,
            detected_count=5,
            media_hash="hash_scen_9_new_bay",
        )
        assert res["shelf_location"] == new_bay
        assert res["visible_facings"] == 5
        assert res["max_capacity"] == 20
        assert res["status"] in ("LOW_STOCK", "NORMAL")
    finally:
        db.close()


def test_scenario_10_foreign_products_outside_configured_planogram():
    """Scenario 10: Foreign or misplaced objects are dispatched as MISPLACED_ITEM alerts without inflating count."""
    db = SessionLocal()
    bay = "SHELF-SCENARIO-10"
    try:
        inv = Inventory(
            shelf_location=bay,
            current_stock=10,
            max_capacity=20,
            status="NORMAL",
        )
        db.add(inv)
        db.commit()

        # Detection includes 10 target products and 2 foreign items (e.g. sandwich misplaced in beverage bay)
        alerts = AlertService.evaluate_and_generate_alerts(
            db=db,
            shelf_location=bay,
            detected_count=10,
            capacity=20,
            foreign_items=["sandwich", "sandwich"],
        )
        assert any(a.alert_type == "MISPLACED_ITEM" for a in alerts)
        assert any("Foreign objects" in a.message for a in alerts)
    finally:
        db.close()
