import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base Directory paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
WEIGHTS_DIR = BASE_DIR / "weights"

# Ensure runtime directories exist
for directory in [DATA_DIR, UPLOAD_DIR, OUTPUT_DIR, WEIGHTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

    PROJECT_NAME: str = "AI-Based Retail Shelf Monitoring & Inventory Intelligence System"
    API_V1_STR: str = "/api/v1"
    VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database Configuration
    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'retail_inventory.db'}"

    # YOLO & AI Configuration
    YOLO_MODEL_NAME: str = "yolov8n.pt"  # Pretrained YOLOv8 Nano model
    YOLO_WEIGHTS_PATH: str = str(WEIGHTS_DIR / "yolov8n.pt")
    RETAIL_MODEL_NAME: str = "retail_product_facing_best.pt"  # Custom Retail Product-Facing detector
    RETAIL_WEIGHTS_PATH: str = str(WEIGHTS_DIR / "retail_product_facing_best.pt")
    DEFAULT_DETECTION_MODE: str = "retail"  # Default mode: 'retail' (custom) or 'coco' (generic)
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.50
    DEFAULT_IOU_THRESHOLD: float = 0.45

    # Directory Paths
    BASE_DIR: Path = BASE_DIR
    UPLOAD_DIR: Path = UPLOAD_DIR
    OUTPUT_DIR: Path = OUTPUT_DIR
    WEIGHTS_DIR: Path = WEIGHTS_DIR

    # Shelf & Inventory Business Rules
    LOW_STOCK_PERCENTAGE: float = 0.30  # Below 30% capacity considered low stock
    OUT_OF_STOCK_THRESHOLD: int = 0     # 0 detected items = out of stock
    OVERSTOCK_PERCENTAGE: float = 1.20  # Above 120% capacity considered overstocked

    # CORS Settings
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*",
    ]


settings = Settings()
