from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Shelf(Base):
    __tablename__ = "shelves"

    id = Column(Integer, primary_key=True, index=True)
    shelf_code = Column(String(50), unique=True, index=True, nullable=False)
    aisle = Column(String(50), default="Aisle 1")
    bay = Column(String(50), default="Bay 1")
    level = Column(String(50), default="Level 1")
    capacity = Column(Integer, default=20)
    target_sku = Column(String(50), nullable=True)
    target_coco_class = Column(String(50), default="bottle")
    visible_facings = Column(Integer, default=0)
    confidence_status = Column(String(50), default="CONFIRMED")
    last_detected_count = Column(Integer, default=0)
    last_occupancy_rate = Column(Float, default=0.0)
    status = Column(String(50), default="NORMAL")
    last_checked_at = Column(DateTime, default=utc_now)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "shelf_code": self.shelf_code,
            "aisle": self.aisle,
            "bay": self.bay,
            "level": self.level,
            "capacity": self.capacity,
            "target_sku": self.target_sku,
            "target_coco_class": self.target_coco_class,
            "visible_facings": self.visible_facings if self.visible_facings is not None else 0,
            "confidence_status": self.confidence_status or "CONFIRMED",
            "last_detected_count": self.last_detected_count,
            "last_occupancy_rate": self.last_occupancy_rate,
            "status": self.status,
            "last_checked_at": self.last_checked_at.isoformat() if self.last_checked_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
