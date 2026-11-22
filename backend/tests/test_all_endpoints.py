import io
import cv2
import numpy as np
import pytest
from pathlib import Path


def test_products_crud(client):
    # 1. Create a product
    prod_payload = {
        "sku": "TEST-SKU-999",
        "name": "Sparkling Apple Juice 330ml",
        "category": "Beverages",
        "price": 2.75,
        "expected_coco_class": "bottle",
        "min_threshold": 4,
        "max_capacity": 20,
    }
    create_res = client.post("/products", json=prod_payload)
    assert create_res.status_code == 201
    prod = create_res.json()
    prod_id = prod["id"]
    assert prod["sku"] == "TEST-SKU-999"
    assert prod["price"] == 2.75

    # 2. Get list of products and verify existence
    list_res = client.get("/products")
    assert list_res.status_code == 200
    products = list_res.json()
    assert any(p["id"] == prod_id for p in products)

    # 3. Get specific product by ID
    get_res = client.get(f"/products/{prod_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Sparkling Apple Juice 330ml"

    # 4. Update product
    update_res = client.put(f"/products/{prod_id}", json={"price": 3.19, "name": "Premium Apple Juice 330ml"})
    assert update_res.status_code == 200
    assert update_res.json()["price"] == 3.19
    assert update_res.json()["name"] == "Premium Apple Juice 330ml"

    # 5. Delete product
    del_res = client.delete(f"/products/{prod_id}")
    assert del_res.status_code == 204

    # 6. Verify 404 after deletion
    not_found_res = client.get(f"/products/{prod_id}")
    assert not_found_res.status_code == 404


def test_inventory_endpoints(client):
    # Test GET /inventory
    res = client.get("/inventory")
    assert res.status_code == 200
    items = res.json()
    assert isinstance(items, list)
    assert len(items) > 0
    assert "shelf_location" in items[0]
    assert "current_stock" in items[0]
    assert "occupancy_rate" in items[0]

    # Test GET /inventory/summary
    summary_res = client.get("/inventory/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert "total_units_on_shelf" in summary
    assert "overall_occupancy_rate" in summary
    assert "out_of_stock_count" in summary


def test_alerts_endpoints(client):
    # Test GET /alerts
    res = client.get("/alerts")
    assert res.status_code == 200
    alerts = res.json()
    assert isinstance(alerts, list)
    assert len(alerts) > 0

    first_alert_id = alerts[0]["id"]

    # Test GET /alerts/summary
    sum_res = client.get("/alerts/summary")
    assert sum_res.status_code == 200
    summary = sum_res.json()
    assert "total_alerts" in summary

    # Test Acknowledge / Resolve Alert
    ack_res = client.post(f"/alerts/{first_alert_id}/acknowledge")
    assert ack_res.status_code == 200
    assert ack_res.json()["is_resolved"] is True or ack_res.json()["is_acknowledged"] is True


def test_detect_image_endpoint(client):
    # Create test image with shapes
    test_img = np.full((400, 600, 3), 180, dtype=np.uint8)
    cv2.rectangle(test_img, (60, 100), (120, 300), (30, 150, 60), -1)
    cv2.rectangle(test_img, (180, 100), (240, 300), (30, 150, 60), -1)

    _, encoded = cv2.imencode(".jpg", test_img)
    files = {"file": ("shelf_photo.jpg", io.BytesIO(encoded.tobytes()), "image/jpeg")}
    data = {
        "shelf_location": "SHELF-A1",
        "confidence_threshold": "0.25",
        "enhance_lighting": "true",
        "target_class": "bottle",
    }

    res = client.post("/detect/image", files=files, data=data)
    assert res.status_code == 200
    data = res.json()
    assert data["media_type"] == "IMAGE"
    assert data["shelf_location"] == "SHELF-A1"
    assert "detected_items" in data
    assert "inventory_status" in data
    assert "annotated_image_url" in data
    assert data["processing_time_ms"] > 0


def test_detect_video_endpoint(client, tmp_path):
    # Generate synthetic 10-frame test video
    video_file = tmp_path / "test_shelf.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(str(video_file), fourcc, 10.0, (320, 240))
    for _ in range(10):
        frame = np.full((240, 320, 3), 150, dtype=np.uint8)
        cv2.circle(frame, (160, 120), 40, (0, 200, 0), -1)
        out.write(frame)
    out.release()

    with open(video_file, "rb") as f:
        video_bytes = f.read()

    files = {"file": ("test_shelf.mp4", io.BytesIO(video_bytes), "video/mp4")}
    data = {
        "shelf_location": "SHELF-A2",
        "confidence_threshold": "0.25",
        "target_class": "bottle",
        "sample_interval": "2",
    }

    res = client.post("/detect/video", files=files, data=data)
    assert res.status_code == 200
    result = res.json()
    assert result["media_type"] == "VIDEO"
    assert result["shelf_location"] == "SHELF-A2"
    assert result["total_frames"] == 10
    assert result["frames_processed"] > 0
    assert "inventory_status" in result


def test_history_endpoint(client):
    res = client.get("/history")
    assert res.status_code == 200
    history_data = res.json()
    assert "total_records" in history_data
    assert "records" in history_data
    assert history_data["total_records"] > 0
    record = history_data["records"][0]
    assert "media_type" in record
    assert "shelf_location" in record
    assert "processing_time_ms" in record


def test_detect_results_and_model_info_endpoints(client):
    # Test GET /detect/model-info
    info_res = client.get("/detect/model-info")
    assert info_res.status_code == 200
    model_info = info_res.json()
    assert "model_name" in model_info
    assert "limitations" in model_info
    assert len(model_info["limitations"]) > 0

    # Test GET /detect/results
    results_res = client.get("/detect/results")
    assert results_res.status_code == 200
    res_data = results_res.json()
    assert "total_results" in res_data
    assert "results" in res_data
    assert len(res_data["results"]) > 0

    first_id = res_data["results"][0]["id"]
    single_res = client.get(f"/detect/results/{first_id}")
    assert single_res.status_code == 200
    assert single_res.json()["id"] == first_id


def test_detect_invalid_file_handling(client):
    # Test unsupported extension
    files = {"file": ("unsupported.pdf", io.BytesIO(b"%PDF-1.4 test"), "application/pdf")}
    res = client.post("/detect/image", files=files, data={"shelf_location": "SHELF-A1"})
    assert res.status_code == 400
    assert "Unsupported image format" in res.json()["detail"]

    # Test empty file
    empty_files = {"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")}
    empty_res = client.post("/detect/image", files=empty_files, data={"shelf_location": "SHELF-A1"})
    assert empty_res.status_code == 400

