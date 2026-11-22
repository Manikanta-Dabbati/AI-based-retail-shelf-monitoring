from datetime import datetime, timezone
import sys
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.config import settings
from app.database import get_db
from app.services.yolo_detector import YOLODetector

router = APIRouter(prefix="/health", tags=["System Health"])


@router.get("", summary="System Health Check")
def health_check(db: Session = Depends(get_db)):
    """
    Validates backend API health, database connectivity, and YOLO AI model readiness.
    """
    # 1. Database check
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # 2. YOLO model status check
    detector = YOLODetector.get_instance()
    yolo_status = "ready" if detector.is_ready() else "initialization_failed"

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version.split()[0],
        "subsystems": {
            "api": "operational",
            "database": db_status,
            "yolo_detector": yolo_status,
        },
    }
