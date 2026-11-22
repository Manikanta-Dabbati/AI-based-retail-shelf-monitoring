from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.inventory import Inventory
from app.models.product import Product
from app.schemas.inventory import (
    InventoryItemResponse,
    InventorySummaryResponse,
    InventoryCreate,
    InventoryUpdate,
    InventoryAuditRequest,
)
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("", summary="Get inventory items and stock levels")
def get_inventory(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    shelf_location: Optional[str] = Query(None, description="Filter by shelf location"),
    status: Optional[str] = Query(None, description="Filter by status: NORMAL, LOW_STOCK, OUT_OF_STOCK, OVERSTOCKED"),
    db: Session = Depends(get_db),
):
    """
    Returns current inventory stock levels across all retail shelf locations.
    Includes linked product details, current count, max capacity, fill rate, and stock status.
    """
    items = InventoryService.get_inventory_items(
        db=db,
        skip=skip,
        limit=limit,
        shelf_location=shelf_location,
        status_filter=status,
    )
    return [item.to_dict() for item in items]


@router.get("/summary", response_model=InventorySummaryResponse, summary="Get storewide inventory summary")
def get_inventory_summary(db: Session = Depends(get_db)):
    """
    Returns high-level aggregate KPI metrics across the store:
    total stock count, overall capacity, occupancy rate, and count of out-of-stock bays.
    """
    summary = InventoryService.get_inventory_summary(db)
    return summary


@router.post("", response_model=InventoryItemResponse, status_code=status.HTTP_201_CREATED, summary="Create an inventory record")
def create_inventory(inv_in: InventoryCreate, db: Session = Depends(get_db)):
    """
    Explicitly registers or assigns an inventory slot on a shelf location.
    """
    existing = db.query(Inventory).filter(Inventory.shelf_location == inv_in.shelf_location.strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Inventory record for shelf location '{inv_in.shelf_location}' already exists.",
        )

    if inv_in.product_id:
        prod = db.query(Product).filter(Product.id == inv_in.product_id).first()
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product ID {inv_in.product_id} does not exist.")

    item = Inventory(
        product_id=inv_in.product_id,
        shelf_location=inv_in.shelf_location.strip(),
        current_stock=inv_in.current_stock,
        max_capacity=inv_in.max_capacity,
        status=inv_in.status,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item.to_dict()


@router.get("/{inventory_id}", summary="Get inventory item by ID")
def get_inventory_item(inventory_id: int, db: Session = Depends(get_db)):
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    return item.to_dict()


@router.put("/{inventory_id}", summary="Update inventory record")
def update_inventory_item(inventory_id: int, inv_in: InventoryUpdate, db: Session = Depends(get_db)):
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")

    update_data = inv_in.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(item, field, val)

    # Re-calculate status if stock or capacity changed
    status_str, _ = InventoryService.calculate_status(item.current_stock, item.max_capacity)
    item.status = status_str

    db.commit()
    db.refresh(item)
    return item.to_dict()


@router.post("/{inventory_id}/audit", summary="Submit physical associate inventory audit")
def audit_inventory_by_id(
    inventory_id: int,
    audit_in: InventoryAuditRequest,
    db: Session = Depends(get_db),
):
    """
    Submits a store associate physical shelf count.
    Updates trusted current_stock, last_verified_stock, clears verification_needed,
    resets consecutive_zero_scans, and dispatches or resolves stock alerts accordingly.
    """
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")

    res = InventoryService.record_physical_audit(
        db=db,
        shelf_location=item.shelf_location,
        audited_stock=audit_in.audited_stock,
        auditor_id=audit_in.auditor_id or "STORE_ASSOCIATE",
        notes=audit_in.notes,
    )
    return res


@router.post("/audit", summary="Submit physical associate inventory audit by shelf location")
def audit_inventory_by_location(
    audit_in: InventoryAuditRequest,
    db: Session = Depends(get_db),
):
    """
    Submits a store associate physical shelf count identifying the bay by shelf_location.
    """
    if not audit_in.shelf_location:
        raise HTTPException(status_code=400, detail="shelf_location is required.")

    try:
        res = InventoryService.record_physical_audit(
            db=db,
            shelf_location=audit_in.shelf_location,
            audited_stock=audit_in.audited_stock,
            auditor_id=audit_in.auditor_id or "STORE_ASSOCIATE",
            notes=audit_in.notes,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
