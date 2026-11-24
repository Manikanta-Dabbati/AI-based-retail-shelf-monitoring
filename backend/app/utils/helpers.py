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


def seed_demo_data(db: Session, force_reset: bool = False):
    """
    Seeds initial realistic retail store data (10 shelves, products, inventory, alerts)
    with clear, human-understandable names.
    """
    shelf_count = db.query(Shelf).count()
    if shelf_count >= 10 and not force_reset:
        return  # Already seeded with 10 shelves

    logger.info("Seeding/updating retail store demonstration data with 10 understandable shelves...")

    # Clear old demo data so we upgrade cleanly to 10 shelves
    try:
        db.query(StockAlert).delete()
        db.query(Inventory).delete()
        db.query(Shelf).delete()
        db.query(Product).delete()
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning(f"Note during database refresh: {e}")

    # 1. 10 Clear, Understandable Retail Products
    demo_products = [
        Product(
            sku="WATER-500ML",
            name="Sparkling Mineral Water (500ml)",
            category="Beverages",
            price=1.89,
            expected_coco_class="bottle",
            min_threshold=6,
            max_capacity=24,
            standard_stock=24,
            low_stock_threshold=6,
        ),
        Product(
            sku="GREENTEA-450ML",
            name="Organic Green Tea (450ml)",
            category="Beverages",
            price=2.49,
            expected_coco_class="bottle",
            min_threshold=5,
            max_capacity=20,
            standard_stock=20,
            low_stock_threshold=5,
        ),
        Product(
            sku="COFFEE-350ML",
            name="Cold Brew Iced Coffee (350ml)",
            category="Beverages",
            price=3.99,
            expected_coco_class="cup",
            min_threshold=4,
            max_capacity=15,
            standard_stock=15,
            low_stock_threshold=4,
        ),
        Product(
            sku="APPLES-6PK",
            name="Fresh Honeycrisp Apples (Pack of 6)",
            category="Fruits & Produce",
            price=3.49,
            expected_coco_class="apple",
            min_threshold=5,
            max_capacity=18,
            standard_stock=18,
            low_stock_threshold=5,
        ),
        Product(
            sku="ORANGES-6PK",
            name="California Sweet Oranges (Pack of 6)",
            category="Fruits & Produce",
            price=2.99,
            expected_coco_class="orange",
            min_threshold=5,
            max_capacity=18,
            standard_stock=18,
            low_stock_threshold=5,
        ),
        Product(
            sku="CHIPS-150G",
            name="Classic Crispy Potato Chips (150g)",
            category="Snacks",
            price=2.29,
            expected_coco_class="sandwich",
            min_threshold=5,
            max_capacity=20,
            standard_stock=20,
            low_stock_threshold=5,
        ),
        Product(
            sku="COOKIES-200G",
            name="Chocolate Chip Cookies (200g)",
            category="Snacks & Bakery",
            price=3.19,
            expected_coco_class="cake",
            min_threshold=4,
            max_capacity=16,
            standard_stock=16,
            low_stock_threshold=4,
        ),
        Product(
            sku="BREAD-400G",
            name="Whole Wheat Sandwich Bread (400g)",
            category="Bakery",
            price=2.79,
            expected_coco_class="sandwich",
            min_threshold=4,
            max_capacity=15,
            standard_stock=15,
            low_stock_threshold=4,
        ),
        Product(
            sku="SANDWICH-FRESH",
            name="Fresh Turkey Club Sandwich",
            category="Fresh Deli",
            price=4.99,
            expected_coco_class="sandwich",
            min_threshold=3,
            max_capacity=12,
            standard_stock=12,
            low_stock_threshold=3,
        ),
        Product(
            sku="JUICE-1L",
            name="Pure Orange Juice Bottle (1L)",
            category="Beverages",
            price=3.69,
            expected_coco_class="bottle",
            min_threshold=5,
            max_capacity=20,
            standard_stock=20,
            low_stock_threshold=5,
        ),
    ]
    db.add_all(demo_products)
    db.commit()

    # Query back inserted products
    products_by_sku = {p.sku: p for p in db.query(Product).all()}

    # 2. 10 Understandable Shelves & Inventory
    shelf_definitions = [
        {
            "code": "Shelf 1 - Mineral Water",
            "aisle": "Aisle 1 - Beverages",
            "bay": "Bay 1",
            "level": "Middle Shelf (Eye Level)",
            "sku": "WATER-500ML",
            "coco": "bottle",
            "capacity": 24,
            "current_stock": 18,
            "facings": 18,
            "status": "NORMAL",
        },
        {
            "code": "Shelf 2 - Green Tea",
            "aisle": "Aisle 1 - Beverages",
            "bay": "Bay 2",
            "level": "Middle Shelf (Eye Level)",
            "sku": "GREENTEA-450ML",
            "coco": "bottle",
            "capacity": 20,
            "current_stock": 4,
            "facings": 4,
            "status": "LOW_STOCK",
        },
        {
            "code": "Shelf 3 - Iced Coffee",
            "aisle": "Aisle 1 - Beverages",
            "bay": "Bay 3",
            "level": "Top Shelf",
            "sku": "COFFEE-350ML",
            "coco": "cup",
            "capacity": 15,
            "current_stock": 0,
            "facings": 0,
            "status": "OUT_OF_STOCK",
        },
        {
            "code": "Shelf 4 - Fresh Apples",
            "aisle": "Aisle 2 - Fresh Produce",
            "bay": "Bay 1",
            "level": "Lower Shelf",
            "sku": "APPLES-6PK",
            "coco": "apple",
            "capacity": 18,
            "current_stock": 14,
            "facings": 14,
            "status": "NORMAL",
        },
        {
            "code": "Shelf 5 - Fresh Oranges",
            "aisle": "Aisle 2 - Fresh Produce",
            "bay": "Bay 2",
            "level": "Lower Shelf",
            "sku": "ORANGES-6PK",
            "coco": "orange",
            "capacity": 18,
            "current_stock": 5,
            "facings": 5,
            "status": "LOW_STOCK",
        },
        {
            "code": "Shelf 6 - Potato Chips",
            "aisle": "Aisle 3 - Snacks & Treats",
            "bay": "Bay 1",
            "level": "Middle Shelf",
            "sku": "CHIPS-150G",
            "coco": "sandwich",
            "capacity": 20,
            "current_stock": 16,
            "facings": 16,
            "status": "NORMAL",
        },
        {
            "code": "Shelf 7 - Chocolate Cookies",
            "aisle": "Aisle 3 - Snacks & Treats",
            "bay": "Bay 2",
            "level": "Eye Level",
            "sku": "COOKIES-200G",
            "coco": "cake",
            "capacity": 16,
            "current_stock": 12,
            "facings": 12,
            "status": "NORMAL",
        },
        {
            "code": "Shelf 8 - Sandwich Bread",
            "aisle": "Aisle 4 - Bakery & Bread",
            "bay": "Bay 1",
            "level": "Middle Shelf",
            "sku": "BREAD-400G",
            "coco": "sandwich",
            "capacity": 15,
            "current_stock": 3,
            "facings": 3,
            "status": "LOW_STOCK",
        },
        {
            "code": "Shelf 9 - Deli Sandwiches",
            "aisle": "Aisle 4 - Bakery & Bread",
            "bay": "Bay 2",
            "level": "Top Shelf (Grab & Go)",
            "sku": "SANDWICH-FRESH",
            "coco": "sandwich",
            "capacity": 12,
            "current_stock": 0,
            "facings": 0,
            "status": "OUT_OF_STOCK",
        },
        {
            "code": "Shelf 10 - Fresh Juices",
            "aisle": "Aisle 1 - Beverages",
            "bay": "Bay 4",
            "level": "Eye Level",
            "sku": "JUICE-1L",
            "coco": "bottle",
            "capacity": 20,
            "current_stock": 15,
            "facings": 15,
            "status": "NORMAL",
        },
    ]

    demo_inventory = []
    demo_shelves = []

    for s in shelf_definitions:
        prod = products_by_sku.get(s["sku"])
        inv = Inventory(
            product_id=prod.id if prod else None,
            shelf_location=s["code"],
            current_stock=s["current_stock"],
            max_capacity=s["capacity"],
            visible_facings=s["facings"],
            status=s["status"],
            last_updated=utc_now(),
        )
        demo_inventory.append(inv)

        sh = Shelf(
            shelf_code=s["code"],
            aisle=s["aisle"],
            bay=s["bay"],
            level=s["level"],
            capacity=s["capacity"],
            target_sku=s["sku"],
            target_coco_class=s["coco"],
            last_detected_count=s["facings"],
            last_occupancy_rate=round((s["facings"] / s["capacity"]) * 100, 1),
            status=s["status"],
            last_checked_at=utc_now(),
        )
        demo_shelves.append(sh)

    db.add_all(demo_inventory)
    db.add_all(demo_shelves)
    db.commit()

    # 3. Active Restock Alerts for the Out-of-Stock and Low-Stock Shelves
    demo_alerts = [
        StockAlert(
            product_id=products_by_sku.get("COFFEE-350ML").id if products_by_sku.get("COFFEE-350ML") else None,
            shelf_location="Shelf 3 - Iced Coffee",
            shelf_code="Shelf 3 - Iced Coffee",
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="CRITICAL: 'Shelf 3 - Iced Coffee' is completely OUT OF STOCK! Immediate restock required.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=products_by_sku.get("SANDWICH-FRESH").id if products_by_sku.get("SANDWICH-FRESH") else None,
            shelf_location="Shelf 9 - Deli Sandwiches",
            shelf_code="Shelf 9 - Deli Sandwiches",
            alert_type="OUT_OF_STOCK",
            severity="CRITICAL",
            message="CRITICAL: 'Shelf 9 - Deli Sandwiches' is completely OUT OF STOCK! Immediate restock required.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=products_by_sku.get("GREENTEA-450ML").id if products_by_sku.get("GREENTEA-450ML") else None,
            shelf_location="Shelf 2 - Green Tea",
            shelf_code="Shelf 2 - Green Tea",
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="WARNING: Low stock on 'Shelf 2 - Green Tea'. Only 4 of 20 items left.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=products_by_sku.get("ORANGES-6PK").id if products_by_sku.get("ORANGES-6PK") else None,
            shelf_location="Shelf 5 - Fresh Oranges",
            shelf_code="Shelf 5 - Fresh Oranges",
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="WARNING: Low stock on 'Shelf 5 - Fresh Oranges'. Only 5 of 18 items left.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
        StockAlert(
            product_id=products_by_sku.get("BREAD-400G").id if products_by_sku.get("BREAD-400G") else None,
            shelf_location="Shelf 8 - Sandwich Bread",
            shelf_code="Shelf 8 - Sandwich Bread",
            alert_type="LOW_STOCK",
            severity="WARNING",
            message="WARNING: Low stock on 'Shelf 8 - Sandwich Bread'. Only 3 of 15 items left.",
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        ),
    ]
    db.add_all(demo_alerts)
    db.commit()

    logger.info("Demo retail products, inventory, and alerts seeded successfully with 10 understandable shelves.")


def generate_unique_filename(prefix: str, extension: str) -> str:
    """Generates a timestamped unique filename with UUID."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    uid = uuid.uuid4().hex[:8]
    ext = extension.lstrip(".")
    return f"{prefix}_{ts}_{uid}.{ext}"
