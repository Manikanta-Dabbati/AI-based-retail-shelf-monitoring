import json
from datetime import datetime, timezone
from typing import Dict, Any
from sqlalchemy import Column, Integer, String, Float, DateTime
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class DetectionHistory(Base):
    __tablename__ = "detection_history"

    id = Column(Integer, primary_key=True, index=True)
    media_type = Column(String(20), default="IMAGE")  # IMAGE or VIDEO
    shelf_location = Column(String(100), nullable=True, index=True)
    file_path = Column(String(255), nullable=False)
    annotated_path = Column(String(255), nullable=True)
    detected_items = Column(String(1000), default="{}")  # Stored as JSON string
    total_detected = Column(Integer, default=0)
    confidence_threshold = Column(Float, default=0.50)
    processing_time_ms = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=utc_now, index=True)

    def get_detected_items_dict(self) -> Dict[str, int]:
        try:
            return json.loads(self.detected_items) if self.detected_items else {}
        except Exception:
            return {}

    def set_detected_items_dict(self, items: Dict[str, int]):
        self.detected_items = json.dumps(items)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "media_type": self.media_type,
            "shelf_location": self.shelf_location,
            "file_path": self.file_path,
            "annotated_path": self.annotated_path,
            "detected_items": self.get_detected_items_dict(),
            "total_detected": self.total_detected,
            "confidence_threshold": self.confidence_threshold,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
