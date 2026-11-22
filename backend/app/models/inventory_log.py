from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class InventoryLog(Base):
    __tablename__ = "inventory_logs"

    id = Column(Integer, primary_key=True, index=True)
    shelf_code = Column(String(50), index=True, nullable=False)
    product_sku = Column(String(50), nullable=True)
    detected_count = Column(Integer, nullable=False)
    expected_capacity = Column(Integer, nullable=False)
    occupancy_rate = Column(Float, default=0.0)
    status = Column(String(50), default="NORMAL")
    snapshot_filename = Column(String(255), nullable=True)
    annotated_filename = Column(String(255), nullable=True)
    timestamp = Column(DateTime, default=utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "shelf_code": self.shelf_code,
            "product_sku": self.product_sku,
            "detected_count": self.detected_count,
            "expected_capacity": self.expected_capacity,
            "occupancy_rate": round(self.occupancy_rate, 2),
            "status": self.status,
            "snapshot_filename": self.snapshot_filename,
            "annotated_filename": self.annotated_filename,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
