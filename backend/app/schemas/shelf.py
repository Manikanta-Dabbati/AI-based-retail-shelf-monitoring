from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ShelfBase(BaseModel):
    shelf_code: str = Field(..., description="Unique identifier for shelf bay")
    aisle: str = Field(default="Aisle 1", description="Store aisle")
    bay: str = Field(default="Bay 1", description="Shelf bay position")
    level: str = Field(default="Level 1", description="Shelf tier / level")
    capacity: int = Field(default=20, ge=1, description="Max physical product slots")
    target_sku: Optional[str] = Field(default=None, description="Assigned product SKU")
    target_coco_class: str = Field(default="bottle", description="Expected object class to detect")


class ShelfCreate(ShelfBase):
    pass


class ShelfUpdate(BaseModel):
    aisle: Optional[str] = None
    bay: Optional[str] = None
    level: Optional[str] = None
    capacity: Optional[int] = None
    target_sku: Optional[str] = None
    target_coco_class: Optional[str] = None
    status: Optional[str] = None


class ShelfResponse(ShelfBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_detected_count: int = 0
    last_occupancy_rate: float = 0.0
    status: str = "NORMAL"
    last_checked_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
