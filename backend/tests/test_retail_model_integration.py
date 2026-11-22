import io
import cv2
import numpy as np
import pytest
from app.services.detection import (
    YOLODetector,
    is_valid_coco_class,
    is_valid_detection_class,
    ALL_SUPPORTED_DETECTION_CLASSES,
)


def test_class_validation_functions():
    """Verify class validation correctly differentiates COCO vs Retail classes."""
    # COCO classes
    assert is_valid_coco_class("bottle") is True
    assert is_valid_coco_class("apple") is True
    assert is_valid_coco_class("product_facing") is False
    assert is_valid_coco_class("flying_saucer") is False

    # Detection class in retail mode
    assert is_valid_detection_class("product_facing", mode="retail") is True
    assert is_valid_detection_class("bottle", mode="retail") is True
    assert is_valid_detection_class("flying_saucer", mode="retail") is False

    # Detection class in coco mode
    assert is_valid_detection_class("product_facing", mode="coco") is False
    assert is_valid_detection_class("bottle", mode="coco") is True


def test_retail_model_info_endpoint(client):
    """Verify /detect/model-info endpoint returns both retail and coco metadata and benchmarks."""
    # Default (retail) mode
    res = client.get("/detect/model-info")
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "retail"
    assert "retail_product_facing_best.pt" in data["model_name"]
    assert "88.96%" in data["benchmark_metrics"]["recall"]
    assert "81.43%" in data["benchmark_metrics"]["mAP50"]
    assert len(data["available_modes"]) == 2

    # COCO mode query
    res_coco = client.get("/detect/model-info?mode=coco")
    assert res_coco.status_code == 200
    data_coco = res_coco.json()
    assert data_coco["mode"] == "coco"
    assert "yolov8n.pt" in data_coco["model_name"]
    assert data_coco["classes_count"] == 80


def test_product_creation_with_product_facing(client):
    """Verify products can be registered with custom 'product_facing' detection class."""
    payload = {
        "sku": "RETAIL-FACING-SKU-001",
        "name": "Supermarket Cereal Box 500g",
        "category": "Packaged Goods",
        "price": 4.49,
        "expected_coco_class": "product_facing",
        "min_threshold": 3,
        "max_capacity": 15,
    }
    res = client.post("/products", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["sku"] == "RETAIL-FACING-SKU-001"
    assert data["expected_coco_class"] == "product_facing"


def test_image_detection_mode_selection(client):
    """Verify /detect/image accepts detection_mode and reports it in the response."""
    # Synthetic test image
    dummy_img = np.full((300, 400, 3), 180, dtype=np.uint8)
    _, encoded = cv2.imencode(".jpg", dummy_img)
    img_bytes = io.BytesIO(encoded.tobytes())

    # Detect in retail mode
    res_retail = client.post(
        "/detect/image",
        data={
            "shelf_location": "SHELF-RETAIL-MODE-TEST",
            "confidence_threshold": "0.35",
            "target_class": "product_facing",
            "detection_mode": "retail",
        },
        files={"file": ("test_shelf.jpg", img_bytes, "image/jpeg")},
    )
    assert res_retail.status_code == 200
    data_retail = res_retail.json()
    assert data_retail["detection_mode"] == "retail"
    assert "retail_product_facing_best.pt" in data_retail["model_name"]

    # Detect in coco mode
    img_bytes.seek(0)
    res_coco = client.post(
        "/detect/image",
        data={
            "shelf_location": "SHELF-COCO-MODE-TEST",
            "confidence_threshold": "0.35",
            "target_class": "bottle",
            "detection_mode": "coco",
        },
        files={"file": ("test_shelf_coco.jpg", img_bytes, "image/jpeg")},
    )
    assert res_coco.status_code == 200
    data_coco = res_coco.json()
    assert data_coco["detection_mode"] == "coco"
    assert "yolov8n.pt" in data_coco["model_name"]
