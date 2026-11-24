from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    class_id: int
    class_name: str


class DetectionResult(BaseModel):
    total_detected: int
    class_counts: Dict[str, int]
    target_count: int
    boxes: List[BoundingBox]


class ImageDetectionResponse(BaseModel):
    media_type: str = "IMAGE"
    detection_mode: Optional[str] = "retail"
    model_name: Optional[str] = None
    shelf_location: str
    original_image_url: str
    annotated_image_url: str
    detected_items: Dict[str, int]
    total_detected: int
    target_class: Optional[str] = None
    target_count: int
    visible_facings: Optional[int] = 0
    estimated_minimum_stock: Optional[int] = 0
    estimated_minimum_stock: Optional[int] = 0
    facing_status: Optional[str] = "NORMAL"
    confidence_status: Optional[str] = "CONFIRMED"
    is_duplicate_scan: Optional[bool] = False
    verification_needed: Optional[bool] = False
    inventory_status: str
    current_stock: int
    max_capacity: int
    occupancy_rate: float
    scan_occupancy_rate: Optional[float] = None
    scan_visual_status: Optional[str] = None
    foreign_items: Optional[List[str]] = []
    foreign_count: Optional[int] = 0
    empty_spaces_count: Optional[int] = 0
    estimated_missing_items: Optional[int] = 0
    empty_spaces: Optional[List[Dict[str, Any]]] = []
    detections: List[BoundingBox]
    alerts_triggered: List[str]
    processing_time_ms: float


class VideoDetectionResponse(BaseModel):
    media_type: str = "VIDEO"
    detection_mode: Optional[str] = "retail"
    model_name: Optional[str] = None
    shelf_location: str
    original_video_url: str
    annotated_video_url: Optional[str] = None
    codec_used: Optional[str] = "mp4v"
    total_frames: int
    frames_processed: int
    detected_items_summary: Dict[str, int]
    average_items_per_frame: float
    peak_items_per_frame: Optional[int] = None
    foreign_items: Optional[List[str]] = []
    foreign_count: Optional[int] = 0
    visible_facings: Optional[int] = 0
    estimated_minimum_stock: Optional[int] = 0
    facing_status: Optional[str] = "NORMAL"
    confidence_status: Optional[str] = "CONFIRMED"
    is_duplicate_scan: Optional[bool] = False
    verification_needed: Optional[bool] = False
    inventory_status: str
    current_stock: int
    max_capacity: int
    occupancy_rate: float
    scan_occupancy_rate: Optional[float] = None
    scan_visual_status: Optional[str] = None
    alerts_triggered: List[str]
    processing_time_ms: float


class ShelfScanResponse(BaseModel):
    shelf_code: str
    detection_mode: Optional[str] = "retail"
    model_name: Optional[str] = None
    target_sku: Optional[str] = None
    target_class: str
    detected_count: int
    capacity: int
    occupancy_rate: float
    status: str
    annotated_image_url: str
    original_image_url: str
    processing_time_ms: float
    detections: List[BoundingBox]
    alerts_triggered: List[str]
