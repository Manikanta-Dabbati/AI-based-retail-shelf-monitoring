from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    category = Column(String(100), default="General Retail")
    price = Column(Float, default=0.0)
    expected_coco_class = Column(String(50), default="bottle")
    min_threshold = Column(Integer, default=5)
    max_capacity = Column(Integer, default=20)
    standard_stock = Column(Integer, default=20)
    low_stock_threshold = Column(Integer, default=5)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    inventory_items = relationship("Inventory", back_populates="product", cascade="all, delete-orphan")
    alerts = relationship("StockAlert", back_populates="product", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "sku": self.sku,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "expected_coco_class": self.expected_coco_class,
            "min_threshold": self.min_threshold,
            "max_capacity": self.max_capacity,
            "standard_stock": self.standard_stock,
            "low_stock_threshold": self.low_stock_threshold,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
