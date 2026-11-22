from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class StockAlert(Base):
    __tablename__ = "stock_alerts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id", ondelete="SET NULL"), nullable=True, index=True)
    shelf_location = Column(String(100), nullable=True, index=True)
    shelf_code = Column(String(50), nullable=True, index=True)  # Backward compatibility
    alert_type = Column(String(50), nullable=False)  # OUT_OF_STOCK, LOW_STOCK, MISPLACED_ITEM, CAPACITY_EXCEEDED
    severity = Column(String(20), default="WARNING")  # INFO, WARNING, CRITICAL
    message = Column(String(255), nullable=False)
    confirmation_status = Column(String(50), default="CONFIRMED")  # CONFIRMED, UNCONFIRMED_PENDING_VERIFICATION
    resolved_by = Column(String(100), nullable=True)  # e.g., "STORE_CLERK", "SYSTEM_VISION_RESTOCK_VERIFIED"
    is_resolved = Column(Boolean, default=False)
    is_acknowledged = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    timestamp = Column(DateTime, default=utc_now, index=True)

    product = relationship("Product", back_populates="alerts")
    inventory = relationship("Inventory", back_populates="alerts")

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "product_sku": self.product.sku if self.product else None,
            "inventory_id": self.inventory_id,
            "shelf_location": self.shelf_location or self.shelf_code,
            "shelf_code": self.shelf_code or self.shelf_location,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "message": self.message,
            "confirmation_status": self.confirmation_status or "CONFIRMED",
            "resolved_by": self.resolved_by,
            "is_resolved": bool(self.is_resolved),
            "is_acknowledged": bool(self.is_acknowledged),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


# Backward compatibility alias
Alert = StockAlert
