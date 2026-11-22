"""
Utility script to create and seed a pristine synthetic demonstration database
at backend/data/demo_retail_inventory.db.

This leaves the historical production/forensic database (backend/data/retail_inventory.db)
completely untouched, while providing a clean, realistic retail environment
for portfolio reviews and live presentations.
"""

import sys
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.database import init_db
from app.utils.helpers import seed_demo_data


def generate_demo_database(output_path: Path | None = None) -> Path:
    if output_path is None:
        output_path = backend_dir / "data" / "demo_retail_inventory.db"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    engine = create_engine(f"sqlite:///{output_path.resolve()}", echo=False)
    init_db(engine)

    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        seed_demo_data(session)
        # Ensure SHELF-A1 has baseline physical stock of 20 / 20 for standard demonstration
        from app.models.inventory import Inventory
        from app.models.shelf import Shelf
        from app.models.product import Product

        inv_a1 = session.query(Inventory).filter(Inventory.shelf_location == "SHELF-A1").first()
        if inv_a1:
            inv_a1.current_stock = 20
            inv_a1.max_capacity = 20
            inv_a1.last_verified_stock = 20
            inv_a1.visible_facings = 20

        shelf_a1 = session.query(Shelf).filter(Shelf.shelf_code == "SHELF-A1").first()
        if shelf_a1:
            shelf_a1.capacity = 20
            shelf_a1.last_detected_count = 20
            shelf_a1.last_occupancy_rate = 100.0

        prod_a1 = session.query(Product).filter(Product.sku == "BEV-BOT-001").first()
        if prod_a1:
            prod_a1.max_capacity = 20
            prod_a1.standard_stock = 20

        session.commit()
        print(f"[OK] Successfully initialized and seeded synthetic demo database: {output_path}")
        print(f"     File size: {output_path.stat().st_size} bytes")
    finally:
        session.close()

    return output_path


if __name__ == "__main__":
    generate_demo_database()
