"""Exercise the actual ledger service without model downloads or persistent data."""
import os
os.environ["DATABASE_URL"]="sqlite:///:memory:"
from app.database import Base,engine,SessionLocal
import app.models
from app.models.inventory import Inventory
from app.services.inventory_service import InventoryService
Base.metadata.create_all(engine)
for physical, observed in [(20,22),(20,0),(0,22)]:
    with SessionLocal() as db:
        bay=f"sample-{physical}-{observed}"
        db.add(Inventory(shelf_location=bay,current_stock=physical,last_verified_stock=physical,max_capacity=20,facing_capacity=6,visible_facings=physical,status="NORMAL"))
        db.commit()
        result=InventoryService.update_inventory_from_detection(db=db,shelf_location=bay,detected_count=observed,target_class="product_facing",media_hash=bay)
        row=db.query(Inventory).filter_by(shelf_location=bay).one()
        assert row.current_stock==physical
        assert row.last_verified_stock==physical
        assert row.visible_facings==observed
print("Three camera-count scenarios preserved the physical ledger.")
