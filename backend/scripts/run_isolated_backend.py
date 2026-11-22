#!/usr/bin/env python3
"""
Runs FastAPI backend against an isolated test SQLite database for browser end-to-end verification.
Ensures zero mutations to production retail_inventory.db.
"""

import os
import sys
import shutil
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

# Isolated test DB path
isolated_db_path = backend_dir / "data" / "isolated_browser_test.db"
if isolated_db_path.exists():
    try:
        isolated_db_path.unlink()
    except Exception:
        pass

# Force environment to use isolated database
os.environ["DATABASE_URL"] = f"sqlite:///{isolated_db_path}"

from app.database import engine, Base, SessionLocal, migrate_schema
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.services.inventory_service import InventoryService
from datetime import datetime, timezone

def utc_now():
    return datetime.now(timezone.utc)

# Create isolated tables and run migrations
Base.metadata.create_all(bind=engine)
migrate_schema(bind_engine=engine)

# Seed initial demonstration data
db = SessionLocal()
try:
    p1 = Product(
        sku="BEV-COLA-01",
        name="Coca-Cola 500ml",
        category="Beverages",
        price=1.99,
        expected_coco_class="bottle",
        min_threshold=4,
        max_capacity=20,
    )
    p2 = Product(
        sku="FRT-APP-01",
        name="Fresh Gala Apple",
        category="Produce",
        price=0.79,
        expected_coco_class="apple",
        min_threshold=5,
        max_capacity=25,
    )
    p3 = Product(
        sku="FRT-ORG-01",
        name="Navel Orange",
        category="Produce",
        price=0.89,
        expected_coco_class="orange",
        min_threshold=5,
        max_capacity=25,
    )
    p4 = Product(
        sku="SNK-CHIP-01",
        name="Crunchy Potato Crisps 150g",
        category="Snacks",
        price=2.49,
        expected_coco_class="product_facing",
        min_threshold=5,
        max_capacity=30,
    )
    db.add_all([p1, p2, p3, p4])
    db.commit()

    inv1 = Inventory(
        product_id=p1.id,
        shelf_location="SHELF-A1",
        current_stock=12,
        last_verified_stock=12,
        max_capacity=20,
        visible_facings=4,
        facing_capacity=6,
        confidence_status="CONFIRMED_STOCKED",
        status="NORMAL",
        last_updated=utc_now(),
    )
    inv2 = Inventory(
        product_id=p2.id,
        shelf_location="SHELF-A2",
        current_stock=2,
        last_verified_stock=2,
        max_capacity=25,
        visible_facings=2,
        facing_capacity=6,
        confidence_status="CONFIRMED_STOCKED",
        status="LOW_STOCK",
        last_updated=utc_now(),
    )
    inv3 = Inventory(
        product_id=p3.id,
        shelf_location="SHELF-A3",
        current_stock=0,
        last_verified_stock=0,
        max_capacity=25,
        visible_facings=0,
        facing_capacity=6,
        confidence_status="CONFIRMED_EMPTY",
        status="OUT_OF_STOCK",
        last_updated=utc_now(),
    )
    inv4 = Inventory(
        product_id=p4.id,
        shelf_location="SHELF-A4",
        current_stock=24,
        last_verified_stock=24,
        max_capacity=30,
        visible_facings=6,
        facing_capacity=6,
        confidence_status="CONFIRMED_STOCKED",
        status="NORMAL",
        last_updated=utc_now(),
    )
    db.add_all([inv1, inv2, inv3, inv4])
    db.commit()

    # Seed an alert for SHELF-A2 and SHELF-A3
    a1 = StockAlert(
        shelf_location="SHELF-A2",
        shelf_code="SHELF-A2",
        product_id=p2.id,
        alert_type="LOW_STOCK",
        severity="WARNING",
        message="Shelf SHELF-A2 low stock: 2/25 units remaining",
        is_acknowledged=False,
        is_resolved=False,
        timestamp=utc_now(),
    )
    a2 = StockAlert(
        shelf_location="SHELF-A3",
        shelf_code="SHELF-A3",
        product_id=p3.id,
        alert_type="OUT_OF_STOCK",
        severity="CRITICAL",
        message="Shelf SHELF-A3 out of stock: 0/25 units remaining",
        is_acknowledged=False,
        is_resolved=False,
        timestamp=utc_now(),
    )
    db.add_all([a1, a2])
    db.commit()
    print("Isolated test database seeded successfully at", isolated_db_path)
finally:
    db.close()

if __name__ == "__main__":
    import uvicorn
    from app.main import app
    print("Starting isolated FastAPI backend on http://127.0.0.1:8000...")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
