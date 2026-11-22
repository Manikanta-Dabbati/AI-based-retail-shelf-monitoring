from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class AlertBase(BaseModel):
    product_id: Optional[int] = Field(default=None, description="Linked product ID")
    shelf_location: Optional[str] = Field(default=None, description="Shelf location e.g. 'Aisle 1 - Bay 1'")
    shelf_code: Optional[str] = Field(default=None, description="Shelf code identifier")
    alert_type: str = Field(..., description="OUT_OF_STOCK, LOW_STOCK, MISPLACED_ITEM, CAPACITY_EXCEEDED")
    severity: str = Field(default="WARNING", description="CRITICAL, WARNING, INFO")
    message: str = Field(..., description="Descriptive alert text")


class AlertCreate(AlertBase):
    pass


class AlertUpdate(BaseModel):
    is_resolved: Optional[bool] = True
    is_acknowledged: Optional[bool] = True


class AlertResponse(AlertBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    confirmation_status: Optional[str] = "CONFIRMED"
    resolved_by: Optional[str] = None
    is_resolved: bool = False
    is_acknowledged: bool = False
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    timestamp: Optional[datetime] = None


class AlertSummary(BaseModel):
    total_alerts: int
    unresolved_count: int
    unacknowledged: int
    critical_count: int
    warning_count: int
    info_count: int
