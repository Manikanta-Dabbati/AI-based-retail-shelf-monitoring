from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models.detection_history import DetectionHistory
from app.schemas.history import HistoryListResponse, DetectionHistoryResponse

router = APIRouter(prefix="/history", tags=["Detection History"])


@router.get("", summary="Get historical detection audits")
def get_detection_history(
    media_type: Optional[str] = Query(None, description="Filter by IMAGE or VIDEO"),
    shelf_location: Optional[str] = Query(None, description="Filter by shelf location/code"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Retrieves chronological detection records from the database,
    including file paths, bounding box counts, detected item distributions,
    processing times, and timestamps.
    """
    query = db.query(DetectionHistory)

    if media_type:
        query = query.filter(DetectionHistory.media_type == media_type.upper())
    if shelf_location:
        query = query.filter(DetectionHistory.shelf_location.ilike(f"%{shelf_location}%"))

    total = query.count()
    records = query.order_by(desc(DetectionHistory.timestamp)).offset(skip).limit(limit).all()

    return {
        "total_records": total,
        "records": [r.to_dict() for r in records],
    }


@router.get("/{history_id}", summary="Get detection history details by ID")
def get_history_by_id(history_id: int, db: Session = Depends(get_db)):
    record = db.query(DetectionHistory).filter(DetectionHistory.id == history_id).first()
    if not record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Detection history record not found.")
    return record.to_dict()
