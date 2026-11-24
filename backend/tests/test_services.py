import sys
from pathlib import Path
import numpy as np

# Ensure backend root is in python path
backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.services.inventory_service import InventoryService
from app.services.image_processor import ImageProcessor


def test_inventory_status_calculation():
    # Empty shelf = OUT_OF_STOCK
    status, rate = InventoryService.calculate_status(detected_count=0, capacity=20)
    assert status == "OUT_OF_STOCK"
    assert rate == 0.0

    # Low stock (< 30%)
    status, rate = InventoryService.calculate_status(detected_count=4, capacity=20)
    assert status == "LOW_STOCK"
    assert rate == 20.0

    # Normal stock (e.g. 15 / 20 = 75%)
    status, rate = InventoryService.calculate_status(detected_count=15, capacity=20)
    assert status == "NORMAL"
    assert rate == 75.0

    # Overstock (> 120%)
    status, rate = InventoryService.calculate_status(detected_count=26, capacity=20)
    assert status == "OVERSTOCKED"
    assert rate == 130.0


def test_image_processor_pipeline():
    # Create synthetic test frame (400x600 BGR)
    fake_frame = np.full((400, 600, 3), 120, dtype=np.uint8)

    # Test lighting enhancement
    enhanced = ImageProcessor.enhance_shelf_lighting(fake_frame)
    assert enhanced.shape == fake_frame.shape

    # Test detection annotation & HUD banner
    detections = [
        {"x1": 50, "y1": 100, "x2": 120, "y2": 300, "confidence": 0.88, "class_name": "bottle"},
        {"x1": 150, "y1": 110, "x2": 210, "y2": 290, "confidence": 0.76, "class_name": "bottle"},
    ]
    shelf_meta = {
        "shelf_code": "SHELF-TEST",
        "capacity": 10,
        "occupancy_rate": 20.0,
        "status": "LOW_STOCK",
    }
    annotated = ImageProcessor.annotate_detections(
        image=enhanced,
        detections=detections,
        shelf_info=shelf_meta,
        target_class="bottle",
    )
    assert annotated.shape == fake_frame.shape
    assert annotated is not None


def test_empty_space_detection():
    # Two bottles with a gap large enough to fit 2 missing items
    # Box 1: x=50..150 (width 100), Box 2: x=350..450 (width 100) -> Gap: 200px -> ~2 items fit
    detections = [
        {"x1": 50, "y1": 100, "x2": 150, "y2": 300, "confidence": 0.92, "class_name": "bottle"},
        {"x1": 350, "y1": 105, "x2": 450, "y2": 295, "confidence": 0.89, "class_name": "bottle"},
    ]
    empty_spaces = ImageProcessor.detect_empty_spaces(
        image_shape=(600, 800),
        detections=detections,
        target_class="bottle",
    )
    assert len(empty_spaces) == 1
    assert empty_spaces[0]["x1"] == 150
    assert empty_spaces[0]["x2"] == 350
    assert empty_spaces[0]["estimated_missing"] == 2

    # Draw empty spaces and verify output integrity
    test_img = np.full((600, 800, 3), 50, dtype=np.uint8)
    drawn = ImageProcessor.draw_bounding_boxes(
        image=test_img,
        detections=detections,
        target_class="bottle",
        draw_empty_spaces=True,
    )
    assert drawn.shape == test_img.shape
    assert drawn is not None
