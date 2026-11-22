from contextlib import asynccontextmanager
import logging
import sys
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import init_db, SessionLocal
from app.api import (
    api_router,
    health_router,
    products_router,
    inventory_router,
    alerts_router,
    detection_router,
    history_router,
    shelves_router,
)
from app.utils.helpers import seed_demo_data
from app.services.yolo_detector import YOLODetector

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("retail_intelligence")

tags_metadata = [
    {
        "name": "Products",
        "description": "CRUD operations for retail products catalog, SKUs, and expected COCO detection classes.",
    },
    {
        "name": "Inventory",
        "description": "Real-time shelf inventory stock levels, capacity auditing, and storewide analytics.",
    },
    {
        "name": "AI Detection",
        "description": "Ultralytics YOLOv8 inference & OpenCV pipeline for retail shelf images and video streams.",
    },
    {
        "name": "Stock Alerts",
        "description": "Automated out-of-stock, low-stock, and misplaced item alert lifecycle management.",
    },
    {
        "name": "Detection History",
        "description": "Historical audit logs of all image and video detections with timestamps and metrics.",
    },
    {
        "name": "System Health",
        "description": "Operational health check verifying FastAPI, SQLite database, and YOLO model readiness.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle manager:
    - Runs schema migrations and creates all database tables
    - Seeds baseline retail products, inventory, and alerts
    - Pre-warms the YOLOv8 object detection model
    """
    logger.info("Initializing Retail Shelf Intelligence System backend...")
    
    # 1. Initialize SQLite Database Schema
    init_db()
    
    # 2. Seed realistic demo retail dataset
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()

    # 3. Pre-load YOLO model singleton
    try:
        logger.info("Pre-warming YOLO object detector...")
        YOLODetector.get_instance(model_name=settings.YOLO_MODEL_NAME)
    except Exception as e:
        logger.warning(f"Non-fatal warning during YOLO pre-warm: {e}")

    logger.info("Backend service is fully initialized and ready to accept requests.")
    yield
    logger.info("Shutting down Retail Shelf Intelligence System backend...")


# Initialize FastAPI instance with Swagger OpenAPI documentation
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="""
## AI-Based Retail Shelf Monitoring and Inventory Intelligence System API

An enterprise AI platform for real-time supermarket shelf auditing, out-of-stock detection, and planogram intelligence.

### Technology Stack:
- **FastAPI**: High-performance asynchronous REST API framework
- **YOLOv8 (Ultralytics)**: Pretrained deep learning object detection
- **OpenCV**: CLAHE lighting enhancement, bounding boxes, and HUD overlays
- **PyTorch**: Deep learning inference runtime
- **SQLAlchemy & SQLite**: Relational database ORM and transactional persistence
- **React.js + Vite**: Modern management dashboard

### Key Modules:
- **Products**: Register, update, and manage retail SKUs mapped to COCO classes.
- **Inventory**: Real-time shelf fill rates, stock counts, and capacity monitoring.
- **AI Detection**: Image and video analysis with YOLO & OpenCV.
- **Stock Alerts**: Deduplicated critical notifications when shelves empty out.
- **Detection History**: Chronological audit trail with bounding box archives.
    """,
    openapi_tags=tags_metadata,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------
# Exception Handling & Validation Handlers
# ---------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handles Pydantic validation errors with structured JSON response."""
    errors = []
    for err in exc.errors():
        loc = " -> ".join(str(l) for l in err.get("loc", []))
        errors.append({
            "field": loc,
            "message": err.get("msg"),
            "type": err.get("type"),
        })
    logger.warning(f"Validation error on {request.method} {request.url.path}: {errors}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Request payload validation failed.",
            "errors": errors,
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Uniform HTTP error handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status_code": exc.status_code,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catches uncaught exceptions and logs diagnostic information."""
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An internal server error occurred.",
            "error_message": str(exc),
        },
    )


# ---------------------------------------------------------
# Configure CORS for React/Vite Frontend
# ---------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------
# Serve Static Uploaded and Annotated Images/Videos
# ---------------------------------------------------------
app.mount("/static/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/static/outputs", StaticFiles(directory=str(settings.OUTPUT_DIR)), name="outputs")

# ---------------------------------------------------------
# Mount API Routers (Both Direct Endpoints & /api/v1 Prefix)
# ---------------------------------------------------------
# 1. Direct routes as explicitly requested (/products, /inventory, /alerts, /detect/image, /detect/video, /history)
app.include_router(products_router)
app.include_router(inventory_router)
app.include_router(alerts_router)
app.include_router(detection_router)
app.include_router(history_router)
app.include_router(health_router)

# 2. Versioned routes for React Frontend & reverse proxy (/api/v1/...)
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["System Health"])
def root():
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online",
        "documentation": "/docs",
        "redoc": "/redoc",
        "api_v1": settings.API_V1_STR,
        "endpoints": {
            "health": "/health",
            "products": "/products",
            "inventory": "/inventory",
            "alerts": "/alerts",
            "detect_image": "/detect/image",
            "detect_video": "/detect/video",
            "history": "/history",
        },
    }
