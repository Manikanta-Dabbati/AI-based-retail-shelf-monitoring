from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator
from app.services.detection import COCO_ALL_80_CLASSES


class ProductBase(BaseModel):
    sku: str = Field(..., description="Unique Stock Keeping Unit, e.g. BEV-BOT-001")
    name: str = Field(..., description="Product display name, e.g. Mineral Water 500ml")
    category: str = Field(default="Beverages", description="Product category")
    price: float = Field(default=1.99, ge=0.0, description="Retail price per unit in USD")
    expected_coco_class: str = Field(default="bottle", description="Associated COCO object class name")
    min_threshold: int = Field(default=5, ge=0, description="Minimum threshold triggering low-stock alert")
    max_capacity: int = Field(default=20, ge=1, description="Standard maximum capacity on shelf")

    @field_validator("expected_coco_class")
    @classmethod
    def validate_coco_class(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned not in COCO_ALL_80_CLASSES and cleaned != "product_facing":
            supported_sample = ", ".join(COCO_ALL_80_CLASSES[:15])
            raise ValueError(
                f"Unsupported detection class '{v}'. Pretrained YOLOv8 detects 80 standard COCO classes (e.g., {supported_sample}...) or custom 'product_facing'."
            )
        return cleaned


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    expected_coco_class: Optional[str] = None
    min_threshold: Optional[int] = None
    max_capacity: Optional[int] = None

    @field_validator("expected_coco_class")
    @classmethod
    def validate_coco_class(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = v.strip().lower()
        if cleaned not in COCO_ALL_80_CLASSES and cleaned != "product_facing":
            supported_sample = ", ".join(COCO_ALL_80_CLASSES[:15])
            raise ValueError(
                f"Unsupported detection class '{v}'. Pretrained YOLOv8 detects 80 standard COCO classes (e.g., {supported_sample}...) or custom 'product_facing'."
            )
        return cleaned


class ProductResponse(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    standard_stock: Optional[int] = None
    low_stock_threshold: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
