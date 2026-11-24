import time
import json
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, File, UploadFile, Form, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.config import settings
from app.database import get_db
from app.models.shelf import Shelf
from app.models.inventory import Inventory
from app.models.detection_history import DetectionHistory
from app.services.detection import YOLODetectionService, YOLODetector
from app.services.image_processing import OpenCVImageProcessor, ImageProcessor
from app.services.inventory_service import InventoryService
from app.services.alert_service import AlertService
from app.schemas.detection import (
    ImageDetectionResponse,
    VideoDetectionResponse,
    ShelfScanResponse,
)
from app.utils.helpers import generate_unique_filename

router = APIRouter(tags=["AI Detection"])

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}

MAX_IMAGE_UPLOAD_BYTES = 25 * 1024 * 1024   # 25 MB
MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB


async def stream_read_bounded(upload_file: UploadFile, max_bytes: int, label: str = "file") -> bytes:
    """Reads incoming file in bounded chunks, raising 413 if limit exceeded to prevent DoS memory exhaustion."""
    chunk_size = 1024 * 1024  # 1 MB
    chunks = []
    total = 0
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Uploaded {label} exceeds maximum allowable size of {max_bytes // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post(
    "/detect/image",
    response_model=ImageDetectionResponse,
    summary="Detect retail objects in an uploaded image",
)
async def detect_image(
    file: UploadFile = File(..., description="Shelf image file (JPEG, PNG, WebP)"),
    shelf_location: str = Form("Shelf 1 - Mineral Water", description="Shelf location / bay identifier"),
    confidence_threshold: float = Form(0.50, ge=0.05, le=1.0, description="Detection confidence threshold"),
    enhance_lighting: bool = Form(True, description="Apply CLAHE lighting contrast enhancement"),
    target_class: Optional[str] = Form(None, description="Optional target class e.g. 'bottle' or 'product_facing'"),
    detection_mode: str = Form("retail", description="Detection mode: 'retail' (custom packaging detector) or 'coco' (generic 80-class)"),
    db: Session = Depends(get_db),
):
    """
    Executes complete retail image intelligence:
    1. Validates and reads uploaded image using OpenCV
    2. Performs OpenCV CLAHE preprocessing for dim store aisles
    3. Runs YOLOv8 object localization and classification (retail packaging or COCO)
    4. Renders bounding boxes, confidence tags, and an analytical HUD banner
    5. Updates the database `inventory` table with latest detected counts
    6. Stores an audit record in `detection_history`
    7. Triggers and logs prioritized `stock_alerts` if out-of-stock or low-stock
    """
    start_time = time.time()

    ext = Path(file.filename or "image.jpg").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}",
        )

    contents = await stream_read_bounded(file, MAX_IMAGE_UPLOAD_BYTES, "image")
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        cv_img = ImageProcessor.read_image_from_bytes(contents)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to decode image: {str(e)}")

    if cv_img.shape[0] < 10 or cv_img.shape[1] < 10:
        raise HTTPException(status_code=400, detail="Image dimensions are too small (minimum 10x10 required).")

    # 1. CLAHE lighting equalization
    processed_img = ImageProcessor.enhance_shelf_lighting(cv_img) if enhance_lighting else cv_img

    # 2. Save original upload into both data/uploads and uploads/
    orig_filename = generate_unique_filename(f"raw_{shelf_location}", ext)
    orig_path = settings.UPLOAD_DIR / orig_filename
    with open(orig_path, "wb") as f:
        f.write(contents)

    # 3. Resolve target class if not specified
    mode = "retail" if detection_mode.lower() == "retail" else "coco"
    if not target_class:
        shelf_obj = db.query(Shelf).filter(Shelf.shelf_code == shelf_location).first()
        if shelf_obj and shelf_obj.target_coco_class and mode == "coco":
            target_class = shelf_obj.target_coco_class.lower()
        else:
            target_class = "product_facing" if mode == "retail" else "bottle"

    # 4. YOLO Object Detection
    detector = YOLODetector.get_instance(mode=mode)
    inference = detector.detect(
        source=processed_img,
        conf_threshold=confidence_threshold,
        iou_threshold=settings.DEFAULT_IOU_THRESHOLD,
        target_classes=[target_class] if target_class else None,
    )

    all_detections = inference["detections"]
    class_counts = inference["class_counts"]
    target_count = inference.get("target_count", 0)
    if target_count == 0 and len(all_detections) > 0:
        if mode == "retail":
            target_count = sum(1 for d in all_detections if d["class_name"].lower() in ("product_facing", target_class.lower()))
        else:
            target_count = sum(1 for d in all_detections if d["class_name"].lower() == target_class.lower())

    if mode == "retail":
        foreign_items = [d["class_name"] for d in all_detections if d["class_name"].lower() not in (target_class.lower(), "product_facing")]
    else:
        foreign_items = [d["class_name"] for d in all_detections if d["class_name"].lower() != target_class.lower()]

    # 5. Update Inventory in Database
    media_hash = hashlib.sha256(contents).hexdigest()
    inv_update = InventoryService.update_inventory_from_detection(
        db=db,
        shelf_location=shelf_location,
        detected_count=target_count,
        target_class=target_class,
        media_hash=media_hash,
    )

    # 6. Annotate Image with OpenCV (Bounding boxes + HUD Dashboard)
    shelf_meta = {
        "shelf_location": shelf_location,
        "capacity": inv_update["max_capacity"],
        "current_stock": inv_update["current_stock"],
        "detection_mode": mode,
        "is_video": False,
        "target_class": target_class,
    }
    annotated_cv = ImageProcessor.annotate_detections(
        image=processed_img,
        detections=all_detections,
        shelf_info=shelf_meta,
        target_class=target_class,
    )
    annotated_filename = generate_unique_filename(f"annotated_{shelf_location}", ".jpg")
    annotated_path = settings.OUTPUT_DIR / annotated_filename
    ImageProcessor.save_image(annotated_cv, annotated_path)

    # 7. Evaluate and Dispatch Stock Alerts
    alerts = AlertService.evaluate_and_generate_alerts(
        db=db,
        shelf_location=shelf_location,
        detected_count=target_count,
        capacity=inv_update["max_capacity"],
        foreign_items=foreign_items,
        product_id=inv_update.get("product_id"),
    )
    alert_messages = [a.message for a in alerts]

    processing_time = round((time.time() - start_time) * 1000, 2)

    # 8. Record in Detection History Table
    history_entry = DetectionHistory(
        media_type="IMAGE",
        shelf_location=shelf_location,
        file_path=orig_filename,
        annotated_path=annotated_filename,
        detected_items=json.dumps(class_counts),
        total_detected=len(all_detections),
        confidence_threshold=confidence_threshold,
        processing_time_ms=processing_time,
    )
    db.add(history_entry)
    db.commit()

    scan_occ = round((target_count / inv_update["max_capacity"] * 100.0), 1) if inv_update["max_capacity"] > 0 else 0.0
    if target_count == 0:
        scan_stat = "0_DETECTED"
    elif scan_occ < 30.0:
        scan_stat = "LOW_FACINGS"
    elif scan_occ > 100.0:
        scan_stat = "OVERSTOCKED"
    else:
        scan_stat = "STOCKED"

    empty_spaces = ImageProcessor.detect_empty_spaces(
        image_shape=processed_img.shape[:2],
        detections=all_detections,
        target_class=target_class,
    )
    empty_spaces_count = len(empty_spaces)
    estimated_missing_items = sum(s.get("estimated_missing", 1) for s in empty_spaces)

    return ImageDetectionResponse(
        media_type="IMAGE",
        detection_mode=mode,
        model_name=detector.model_name,
        shelf_location=shelf_location,
        original_image_url=f"/static/uploads/{orig_filename}",
        annotated_image_url=f"/static/outputs/{annotated_filename}",
        detected_items=class_counts,
        total_detected=len(all_detections),
        target_class=target_class,
        target_count=target_count,
        visible_facings=inv_update.get("visible_facings", target_count),
        estimated_minimum_stock=inv_update.get("estimated_minimum_stock", target_count),
        facing_status=inv_update.get("facing_status", "NORMAL"),
        confidence_status=inv_update.get("confidence_status", "CONFIRMED"),
        is_duplicate_scan=inv_update.get("is_duplicate_scan", False),
        verification_needed=inv_update.get("verification_needed", False),
        inventory_status=inv_update["status"],
        current_stock=inv_update["current_stock"],
        max_capacity=inv_update["max_capacity"],
        occupancy_rate=inv_update["occupancy_rate"],
        scan_occupancy_rate=scan_occ,
        scan_visual_status=scan_stat,
        foreign_items=foreign_items,
        foreign_count=len(foreign_items),
        empty_spaces_count=empty_spaces_count,
        estimated_missing_items=estimated_missing_items,
        empty_spaces=empty_spaces,
        detections=all_detections,
        alerts_triggered=alert_messages,
        processing_time_ms=processing_time,
    )


@router.post(
    "/detect/video",
    response_model=VideoDetectionResponse,
    summary="Detect retail objects in an uploaded video file",
)
async def detect_video(
    file: UploadFile = File(..., description="Retail shelf video (MP4, AVI, MOV)"),
    shelf_location: str = Form("Shelf 1 - Mineral Water", description="Shelf location / bay identifier"),
    confidence_threshold: float = Form(0.50, ge=0.05, le=1.0, description="Detection confidence threshold"),
    target_class: Optional[str] = Form(None, description="Optional target object class e.g. 'bottle' or 'product_facing'"),
    detection_mode: str = Form("retail", description="Detection mode: 'retail' or 'coco'"),
    sample_interval: int = Form(5, ge=1, le=30, description="Process every Nth frame"),
    db: Session = Depends(get_db),
):
    """
    Performs video shelf intelligence:
    1. Reads video file and extracts frames using OpenCV
    2. Runs YOLOv8 inference across sampled keyframes (retail packaging or COCO)
    3. Annotates frames with OpenCV and generates processed output video
    4. Computes item occupancy rate and updates inventory
    5. Saves video audit in `detection_history`
    6. Dispatches stock alerts if thresholds breached
    """
    start_time = time.time()

    ext = Path(file.filename or "video.mp4").suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(ALLOWED_VIDEO_EXTENSIONS)}",
        )

    raw_video_filename = generate_unique_filename(f"raw_vid_{shelf_location}", ext)
    raw_video_path = settings.UPLOAD_DIR / raw_video_filename
    contents = await stream_read_bounded(file, MAX_VIDEO_UPLOAD_BYTES, "video")
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded video file is empty.")

    with open(raw_video_path, "wb") as f:
        f.write(contents)

    video_hash = hashlib.sha256(contents).hexdigest()

    mode = "retail" if detection_mode.lower() == "retail" else "coco"
    if not target_class:
        shelf_obj = db.query(Shelf).filter(Shelf.shelf_code == shelf_location).first()
        if shelf_obj and shelf_obj.target_coco_class and mode == "coco":
            target_class = shelf_obj.target_coco_class.lower()
        else:
            target_class = "product_facing" if mode == "retail" else "bottle"

    detector = YOLODetector.get_instance(mode=mode)
    annotated_video_filename = generate_unique_filename(f"annotated_vid_{shelf_location}", ".mp4")
    annotated_video_path = settings.OUTPUT_DIR / annotated_video_filename

    def run_frame_detection(frame):
        return detector.detect(
            source=frame,
            conf_threshold=confidence_threshold,
            iou_threshold=settings.DEFAULT_IOU_THRESHOLD,
            target_classes=[target_class] if target_class else None,
        )

    # Query bay metadata for accurate video HUD annotations
    inv_target = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).first()
    bay_cap = inv_target.max_capacity if inv_target else 20
    bay_stock = inv_target.current_stock if inv_target else None

    # Process video frames with OpenCV
    video_summary = ImageProcessor.process_video_feed(
        video_path=raw_video_path,
        output_video_path=annotated_video_path,
        detector_func=run_frame_detection,
        shelf_info={
            "shelf_location": shelf_location,
            "capacity": bay_cap,
            "current_stock": bay_stock,
            "detection_mode": mode,
            "is_video": True,
            "target_class": target_class,
        },
        target_class=target_class,
        sample_interval=sample_interval,
    )

    detected_count = video_summary["latest_target_count"]

    # Synchronize Inventory
    inv_update = InventoryService.update_inventory_from_detection(
        db=db,
        shelf_location=shelf_location,
        detected_count=detected_count,
        target_class=target_class,
        media_hash=video_hash,
    )

    # Trigger Alerts
    if mode == "retail":
        foreign_items = [k for k in video_summary["aggregated_classes"].keys() if k.lower() not in (target_class.lower(), "product_facing")]
    else:
        foreign_items = [k for k in video_summary["aggregated_classes"].keys() if k.lower() != target_class.lower()]

    alerts = AlertService.evaluate_and_generate_alerts(
        db=db,
        shelf_location=shelf_location,
        detected_count=detected_count,
        capacity=inv_update["max_capacity"],
        foreign_items=foreign_items,
        product_id=inv_update.get("product_id"),
    )
    alert_messages = [a.message for a in alerts]

    processing_time = round((time.time() - start_time) * 1000, 2)

    # Save in Detection History
    history_entry = DetectionHistory(
        media_type="VIDEO",
        shelf_location=shelf_location,
        file_path=raw_video_filename,
        annotated_path=annotated_video_filename,
        detected_items=json.dumps(video_summary["aggregated_classes"]),
        total_detected=detected_count,
        confidence_threshold=confidence_threshold,
        processing_time_ms=processing_time,
    )
    db.add(history_entry)
    db.commit()

    scan_occ = round((detected_count / inv_update["max_capacity"] * 100.0), 1) if inv_update["max_capacity"] > 0 else 0.0
    if detected_count == 0:
        scan_stat = "0_DETECTED"
    elif scan_occ < 30.0:
        scan_stat = "LOW_FACINGS"
    elif scan_occ > 100.0:
        scan_stat = "OVERSTOCKED"
    else:
        scan_stat = "STOCKED"

    return VideoDetectionResponse(
        media_type="VIDEO",
        detection_mode=mode,
        model_name=detector.model_name,
        shelf_location=shelf_location,
        original_video_url=f"/static/uploads/{raw_video_filename}",
        annotated_video_url=f"/static/outputs/{annotated_video_filename}",
        codec_used=video_summary.get("codec_used", "mp4v"),
        total_frames=video_summary["total_frames"],
        frames_processed=video_summary["frames_processed"],
        detected_items_summary=video_summary["aggregated_classes"],
        average_items_per_frame=video_summary["average_target_count"],
        peak_items_per_frame=video_summary.get("peak_target_count"),
        foreign_items=foreign_items,
        foreign_count=len(foreign_items),
        visible_facings=inv_update.get("visible_facings", detected_count),
        estimated_minimum_stock=inv_update.get("estimated_minimum_stock", detected_count),
        facing_status=inv_update.get("facing_status", "NORMAL"),
        confidence_status=inv_update.get("confidence_status", "CONFIRMED"),
        is_duplicate_scan=inv_update.get("is_duplicate_scan", False),
        verification_needed=inv_update.get("verification_needed", False),
        inventory_status=inv_update["status"],
        current_stock=inv_update["current_stock"],
        max_capacity=inv_update["max_capacity"],
        occupancy_rate=inv_update["occupancy_rate"],
        scan_occupancy_rate=scan_occ,
        scan_visual_status=scan_stat,
        alerts_triggered=alert_messages,
        processing_time_ms=processing_time,
    )


@router.get(
    "/detect/results",
    summary="Get chronological detection results and metrics",
)
def get_detection_results(
    media_type: Optional[str] = Query(None, description="Filter by IMAGE or VIDEO"),
    shelf_location: Optional[str] = Query(None, description="Filter by shelf location"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Returns chronological computer vision detection results from the database,
    including detected object breakdown, total localized units, processing latency,
    and links to original and annotated images/videos.
    """
    query = db.query(DetectionHistory)

    if media_type:
        query = query.filter(DetectionHistory.media_type == media_type.upper())
    if shelf_location:
        query = query.filter(DetectionHistory.shelf_location.ilike(f"%{shelf_location}%"))

    total = query.count()
    records = query.order_by(desc(DetectionHistory.timestamp)).offset(skip).limit(limit).all()

    formatted_results = []
    for r in records:
        r_dict = r.to_dict()
        r_dict["original_url"] = f"/static/uploads/{r.file_path}" if r.file_path else None
        r_dict["annotated_url"] = f"/static/outputs/{r.annotated_path}" if r.annotated_path else None
        formatted_results.append(r_dict)

    detector = YOLODetector.get_instance()

    return {
        "total_results": total,
        "returned_count": len(formatted_results),
        "model_info": detector.get_model_info(),
        "results": formatted_results,
    }


@router.get(
    "/detect/results/{result_id}",
    summary="Get single detection result details by ID",
)
def get_detection_result_by_id(result_id: int, db: Session = Depends(get_db)):
    """
    Retrieves full details for a specific detection result record.
    """
    record = db.query(DetectionHistory).filter(DetectionHistory.id == result_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Detection result ID {result_id} not found.",
        )

    r_dict = record.to_dict()
    r_dict["original_url"] = f"/static/uploads/{record.file_path}" if record.file_path else None
    r_dict["annotated_url"] = f"/static/outputs/{record.annotated_path}" if record.annotated_path else None
    return r_dict


@router.get(
    "/detect/model-info",
    summary="Get YOLOv8 model parameters and capability boundaries",
)
def get_model_info(mode: str = Query("retail", description="Model mode ('retail' or 'coco')")):
    """
    Returns YOLOv8 architecture information, active device, and explicit documentation
    of generic pretrained model boundaries vs custom retail product-facing detector.
    """
    detector = YOLODetector.get_instance(mode=mode)
    return detector.get_model_info()


# Backward-compatible shelf scan endpoint
@router.post(
    "/detection/shelf-scan",
    response_model=ShelfScanResponse,
    summary="Scan shelf image (compatibility endpoint)",
)
async def scan_shelf_image(
    shelf_code: str = Form(...),
    confidence_threshold: float = Form(0.30),
    enhance_lighting: bool = Form(True),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    result = await detect_image(
        file=file,
        shelf_location=shelf_code,
        confidence_threshold=confidence_threshold,
        enhance_lighting=enhance_lighting,
        target_class=None,
        detection_mode="retail",
        db=db,
    )

    return ShelfScanResponse(
        shelf_code=shelf_code,
        detection_mode=result.detection_mode,
        model_name=result.model_name,
        target_sku=None,
        target_class=result.target_class or "product_facing",
        detected_count=result.target_count,
        capacity=result.max_capacity,
        occupancy_rate=result.occupancy_rate,
        status=result.inventory_status,
        annotated_image_url=result.annotated_image_url,
        original_image_url=result.original_image_url,
        processing_time_ms=result.processing_time_ms,
        detections=result.detections,
        alerts_triggered=result.alerts_triggered,
    )
