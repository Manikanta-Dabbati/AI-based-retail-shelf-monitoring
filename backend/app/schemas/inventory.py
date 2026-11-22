from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class InventoryBase(BaseModel):
    product_id: Optional[int] = Field(default=None, description="Linked product ID")
    shelf_location: str = Field(..., description="Shelf bay identifier e.g. 'Aisle 1 - Bay 1'")
    current_stock: int = Field(default=0, ge=0, description="Current trusted physical item count")
    last_verified_stock: Optional[int] = Field(default=None, description="Last physically verified count")
    max_capacity: int = Field(default=20, ge=1, description="Physical shelf slot capacity")
    visible_facings: Optional[int] = Field(default=0, ge=0, description="Front row facing count observed by camera")
    estimated_minimum_stock: Optional[int] = Field(default=0, ge=0, description="Camera-derived visible facings observation")
    facing_capacity: Optional[int] = Field(default=6, ge=1, description="Max visible front facings capacity")
    facing_status: Optional[str] = Field(default="NORMAL", description="NORMAL, UNCONFIRMED_ZERO, CONFIRMED_FACINGS_EMPTY")
    confidence_status: Optional[str] = Field(default="CONFIRMED", description="CONFIRMED, UNCONFIRMED_ZERO, CONFIRMED_FACINGS_EMPTY, CONFIRMED_EMPTY")
    verification_needed: Optional[bool] = Field(default=False, description="Flag indicating physical shelf audit requested")
    status: str = Field(default="NORMAL", description="NORMAL, LOW_STOCK, OUT_OF_STOCK, OVERSTOCKED, UNCONFIRMED_STOCKOUT, FACINGS_EMPTY")


class InventoryAuditRequest(BaseModel):
    shelf_location: Optional[str] = Field(default=None, description="Shelf location to audit")
    audited_stock: int = Field(..., ge=0, description="Physically verified actual unit count")
    auditor_id: Optional[str] = Field(default="STORE_ASSOCIATE", description="Staff identifier who verified")
    notes: Optional[str] = Field(default=None, description="Audit observations or restock notes")


class InventoryCreate(InventoryBase):
    pass


class InventoryUpdate(BaseModel):
    product_id: Optional[int] = None
    shelf_location: Optional[str] = None
    current_stock: Optional[int] = None
    max_capacity: Optional[int] = None
    status: Optional[str] = None


class InventoryItemResponse(InventoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    category: Optional[str] = None
    occupancy_rate: float = 0.0
    facing_occupancy_rate: Optional[float] = 0.0
    last_updated: Optional[datetime] = None


class InventorySummaryResponse(BaseModel):
    total_inventory_items: int
    total_units_on_shelf: int
    total_capacity: int
    overall_occupancy_rate: float
    out_of_stock_count: int
    low_stock_count: int
    normal_count: int
    items: List[InventoryItemResponse]


# Compatibility schemas for frontend & existing tests
class ShelfInventoryStatus(BaseModel):
    shelf_code: str
    aisle: str
    level: str
    target_sku: Optional[str] = None
    product_name: Optional[str] = None
    capacity: int
    detected_count: int
    occupancy_rate: float
    status: str
    last_checked_at: Optional[datetime] = None


class InventoryLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shelf_code: str
    product_sku: Optional[str] = None
    detected_count: int
    expected_capacity: int
    occupancy_rate: float
    status: str
    snapshot_filename: Optional[str] = None
    annotated_filename: Optional[str] = None
    timestamp: Optional[datetime] = None
