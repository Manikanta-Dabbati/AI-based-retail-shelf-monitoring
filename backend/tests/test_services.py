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
