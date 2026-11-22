from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    shelf_location = Column(String(100), nullable=False, index=True)
    current_stock = Column(Integer, default=0)
    last_verified_stock = Column(Integer, nullable=True)
    max_capacity = Column(Integer, default=20)
    visible_facings = Column(Integer, default=0)
    facing_capacity = Column(Integer, default=6)
    facing_status = Column(String(50), default="NORMAL")  # NORMAL, UNCONFIRMED_ZERO, CONFIRMED_FACINGS_EMPTY
    confidence_status = Column(String(50), default="CONFIRMED")  # CONFIRMED, UNCONFIRMED_ZERO, CONFIRMED_FACINGS_EMPTY, CONFIRMED_EMPTY
    consecutive_zero_scans = Column(Integer, default=0)
    last_scan_count = Column(Integer, default=0)
    last_image_hash = Column(String(64), nullable=True)
    verification_needed = Column(Boolean, default=False)
    status = Column(String(50), default="NORMAL")  # NORMAL, LOW_STOCK, OUT_OF_STOCK, OVERSTOCKED, UNCONFIRMED_STOCKOUT, FACINGS_EMPTY
    last_updated = Column(DateTime, default=utc_now, onupdate=utc_now)

    product = relationship("Product", back_populates="inventory_items")
    alerts = relationship("StockAlert", back_populates="inventory", cascade="all, delete-orphan")

    @property
    def occupancy_rate(self) -> float:
        if self.max_capacity <= 0:
            return 0.0
        return round((self.current_stock / self.max_capacity) * 100.0, 2)

    @property
    def facing_occupancy_rate(self) -> float:
        if self.facing_capacity <= 0:
            return 0.0
        return round((self.visible_facings / self.facing_capacity) * 100.0, 2)

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "product_sku": self.product.sku if self.product else None,
            "category": self.product.category if self.product else None,
            "shelf_location": self.shelf_location,
            "current_stock": self.current_stock,
            "last_verified_stock": self.last_verified_stock,
            "max_capacity": self.max_capacity,
            "visible_facings": self.visible_facings if self.visible_facings is not None else 0,
            "estimated_minimum_stock": self.visible_facings if self.visible_facings is not None else 0,
            "facing_capacity": self.facing_capacity if self.facing_capacity is not None else 6,
            "facing_status": self.facing_status or "NORMAL",
            "confidence_status": self.confidence_status or "CONFIRMED",
            "consecutive_zero_scans": self.consecutive_zero_scans or 0,
            "last_scan_count": self.last_scan_count or 0,
            "last_image_hash": self.last_image_hash,
            "verification_needed": bool(self.verification_needed),
            "occupancy_rate": self.occupancy_rate,
            "facing_occupancy_rate": self.facing_occupancy_rate,
            "status": self.status,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }
