import io
import cv2
import numpy as np


def test_shelf_scan_flow(client):
    # 1. First ensure tables and sample shelves exist
    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200

    # 2. Query shelves to pick a target
    shelves_resp = client.get("/api/v1/shelves")
    assert shelves_resp.status_code == 200
    shelves = shelves_resp.json()
    assert len(shelves) > 0
    target_shelf = shelves[0]["shelf_code"]

    # 3. Create a synthetic retail image (draw test shapes simulating shelf items)
    test_img = np.full((480, 640, 3), 200, dtype=np.uint8)
    cv2.rectangle(test_img, (80, 150), (140, 380), (50, 80, 220), -1)
    cv2.rectangle(test_img, (200, 150), (260, 380), (50, 80, 220), -1)
    cv2.rectangle(test_img, (320, 150), (380, 380), (50, 80, 220), -1)

    # Encode to JPEG
    _, encoded = cv2.imencode(".jpg", test_img)
    img_bytes = encoded.tobytes()

    # 4. Post image to detection endpoint
    files = {
        "file": ("test_shelf.jpg", io.BytesIO(img_bytes), "image/jpeg"),
    }
    data = {
        "shelf_code": target_shelf,
        "confidence_threshold": "0.25",
        "enhance_lighting": "true",
    }

    response = client.post("/api/v1/detection/shelf-scan", files=files, data=data)
    assert response.status_code == 200
    res_data = response.json()

    assert res_data["shelf_code"] == target_shelf
    assert "detected_count" in res_data
    assert "occupancy_rate" in res_data
    assert "status" in res_data
    assert "annotated_image_url" in res_data
    assert res_data["processing_time_ms"] > 0
