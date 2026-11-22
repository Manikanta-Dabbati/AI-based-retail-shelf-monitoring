from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict


class DetectionHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    media_type: str
    shelf_location: Optional[str] = None
    file_path: str
    annotated_path: Optional[str] = None
    detected_items: Dict[str, int] = {}
    total_detected: int = 0
    confidence_threshold: float = 0.50
    processing_time_ms: float = 0.0
    timestamp: Optional[datetime] = None


class HistoryListResponse(BaseModel):
    total_records: int
    records: List[DetectionHistoryResponse]
