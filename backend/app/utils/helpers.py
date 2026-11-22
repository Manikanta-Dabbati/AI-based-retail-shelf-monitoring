import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.alert import StockAlert
from app.models.shelf import Shelf
import logging

logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)


def seed_demo_data(db: Session):
    """
    Seeds initial realistic retail store data (products, inventory, alerts)
    if the database is currently empty.
    """
    if db.query(Product).first():
        return  # Data already seeded

    logger.info("Seeding initial retail demonstration data...")

    # 1. Sample retail products
    demo_products = [
        Product(
            sku="BEV-BOT-001",
            name="Sparkling Mineral Water 500ml",
            category="Beverages",
            price=1.89,
            expected_coco_class="bottle",
            min_threshold=6,
            max_capacity=24,
            standard_stock=24,
            low_stock_threshold=6,
        ),
        Product(
            sku="BEV-BOT-002",
            name="Organic Green Tea 450ml",
            category="Beverages",
            price=2.49,
            expected_coco_class="bottle",
            min_threshold=5,
            max_capacity=20,
            standard_stock=20,
            low_stock_threshold=5,
        ),
        Product(
            sku="BEV-CUP-001",
            name="Artisan Cold Brew Cup 350ml",
            category="Beverages",
            price=3.99,
            expected_coco_class="cup",
            min_threshold=4,
            max_capacity=15,
            standard_stock=15,
            low_stock_threshold=4,
        ),
        Product(
            sku="SNK-APL-001",
            name="Fresh Honeycrisp Apple Pack",
            category="Produce",
            price=3.49,
            expected_coco_class="apple",
            min_threshold=5,
            max_capacity=18,
            standard_stock=18,
            low_stock_threshold=5,
        ),
        Product(
            sku="SNK-ORG-001",
            name="California Navel Oranges",
            category="Produce",
            price=2.99,
            expected_coco_class="orange",
            min_threshold=5,
            max_capacity=18,
            standard_stock=18,
            low_stock_threshold=5,
        ),
        Product(
            sku="GEN-BOK-001",
            name="Store Planner Notebook",
            category="Stationery",
            price=8.99,
            expected_coco_class="book",
            min_threshold=3,
            max_capacity=12,
            standard_stock=12,
            low_stock_threshold=3,
        ),
    ]
    db.add_all(demo_products)
    db.commit()

    # Query back inserted products for linking
    p1 = db.query(Product).filter(Product.sku == "BEV-BOT-001").first()
    p2 = db.query(Product).filter(Product.sku == "BEV-BOT-002").first()
    p3 = db.query(Product).filter(Product.sku == "BEV-CUP-001").first()
    p4 = db.query(Product).filter(Product.sku == "SNK-APL-001").first()
    p5 = db.query(Product).filter(Product.sku == "SNK-ORG-001").first()

    # 2. Sample Inventory Items
    demo_inventory = [
        Inventory(
            product_id=p1.id if p1 else None,
            shelf_location="SHELF-A1",
            current_stock=18,
            max_capacity=24,
            status="NORMAL",
            last_updated=utc_now(),
        ),
        Inventory(
            product_id=p2.id if p2 else None,
            shelf_location="SHELF-A2",
            current_stock=4,
            max_capacity=20,
            status="LOW_STOCK",
            last_updated=utc_now(),
        ),
        Inventory(
            product_id=p3.id if p3 else None,
            shelf_location="SHELF-A3",
            current_stock=0,
            max_capacity=15,
            status="OUT_OF_STOCK",
            last_updated=utc_now(),
        ),
        Inventory(
            product_id=p4.id if p4 else None,
            shelf_location="SHELF-B1",
            current_stock=14,
            max_capacity=18,
            status="NORMAL",
            last_updated=utc_now(),
        ),
        Inventory(
            product_id=p5.id if p5 else None,
            shelf_location="SHELF-B2",
            current_stock=5,
            max_capacity=18,
            status="LOW_STOCK",
            last_updated=utc_now(),
        ),
    ]
    db.add_all(demo_inventory)
    db.commit()

    # 3. Sample Shelves (compatibility)
    demo_shelves = [
        Shelf(
            shelf_code="SHELF-A1",
            aisle="Aisle 1 - Beverages",
            bay="Bay 1",
            level="Eye Level (Tier 2)",
            capacity=24,
            target_sku="BEV-BOT-001",
            target_coco_class="bottle",
            last_detected_count=18,
            last_occupancy_rate=75.0,
            status="NORMAL",
            last_checked_at=utc_now(),
        ),
        Shelf(
            shelf_code="SHELF-A2",
            aisle="Aisle 1 - Beverages",
            bay="Bay 2",
            level="Eye Level (Tier 2)",
            capacity=20,
            target_sku="BEV-BOT-002",
            target_coco_class="bottle",
            last_detected_count=4,
            last_occupancy_rate=20.0,
            status="LOW_STOCK",
            last_checked_at=utc_now(),
        ),
        Shelf(
            shelf_code="SHELF-A3",
            aisle="Aisle 1 - Beverages",
            bay="Bay 3",
            level="Grab & Go (Tier 1)",
            capacity=15,
            target_sku="BEV-CUP-001",
            target_coco_class="cup",
            last_detected_count=0,
            last_occupancy_rate=0.0,
            status="OUT_OF_STOCK",
            last_checked_at=utc_now(),
        ),
        Shelf(
            shelf_code="SHELF-B1",
            aisle="Aisle 2 - Fresh Produce",
            bay="Bay 1",
            level="Tier 1",
            capacity=18,
            target_sku="SNK-APL-001",
            target_coco_class="apple",
            last_detected_count=14,
            last_occupancy_rate=77.78,
            status="NORMAL",
            last_checked_at=utc_now(),
        ),
        Shelf(
            shelf_code="SHELF-B2",
            aisle="Aisle 2 - Fresh Produce",
            bay="Bay 2",
            level="Tier 1",
            capacity=18,
            target_sku="SNK-ORG-001",
            target_coco_class="orange",
            last_detected_count=5,
            last_occupancy_rate=27.78,
            status="LOW_STOCK",
            last_checked_at=utc_now(),
        ),
    ]
    db.add_all(demo_shelves)
    db.commit()

    # 4. Initial active Stock Alerts
    demo_alerts = [
        StockAlert(
            product_id=p3.id if p3 else None,
            shelf_location="SHELF-A3",
            shelf_code="SHELF-A3",
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="CRITICAL: Shelf 'SHELF-A3' is completely OUT OF STOCK! Immediate restock required.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=p2.id if p2 else None,
            shelf_location="SHELF-A2",
            shelf_code="SHELF-A2",
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="WARNING: Low stock detected on shelf 'SHELF-A2'. Remaining: 4/20 items.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=p5.id if p5 else None,
            shelf_location="SHELF-B2",
            shelf_code="SHELF-B2",
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="WARNING: Low stock detected on shelf 'SHELF-B2'. Remaining: 5/18 items.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
    ]
    db.add_all(demo_alerts)
    db.commit()

    logger.info("Demo retail products, inventory, and alerts seeded successfully.")


def generate_unique_filename(prefix: str, extension: str) -> str:
    """Generates a timestamped unique filename with UUID."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    uid = uuid.uuid4().hex[:8]
    ext = extension.lstrip(".")
    return f"{prefix}_{ts}_{uid}.{ext}"
