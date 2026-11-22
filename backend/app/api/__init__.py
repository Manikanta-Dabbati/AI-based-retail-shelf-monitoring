from fastapi import APIRouter
from app.api.health import router as health_router
from app.api.products import router as products_router
from app.api.inventory import router as inventory_router
from app.api.alerts import router as alerts_router
from app.api.detection import router as detection_router
from app.api.history import router as history_router
from app.api.shelves import router as shelves_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(products_router)
api_router.include_router(inventory_router)
api_router.include_router(alerts_router)
api_router.include_router(detection_router)
api_router.include_router(history_router)
api_router.include_router(shelves_router)

__all__ = [
    "api_router",
    "health_router",
    "products_router",
    "inventory_router",
    "alerts_router",
    "detection_router",
    "history_router",
    "shelves_router",
]
