from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple
from sqlalchemy.orm import Session
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.shelf import Shelf
from app.models.inventory_log import InventoryLog
from app.config import settings
import logging

logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)


class InventoryService:
    """
    Inventory intelligence service:
    Calculates stock levels, updates inventory records in the database,
    evaluates out-of-stock / low-stock conditions, and provides store analytics.
    """

    @staticmethod
    def calculate_status(detected_count: int, capacity: int, min_threshold: Optional[int] = None) -> Tuple[str, float]:
        """
        Determines the inventory status and occupancy rate percentage.
        Handles zero or invalid capacity safely without division-by-zero.
        """
        if capacity <= 0:
            return "UNKNOWN", 0.0

        occupancy_rate = (detected_count / capacity) * 100.0
        low_limit = min_threshold if min_threshold is not None else int(capacity * settings.LOW_STOCK_PERCENTAGE)

        if detected_count <= settings.OUT_OF_STOCK_THRESHOLD:
            status = "OUT_OF_STOCK"
        elif detected_count <= low_limit or occupancy_rate < (settings.LOW_STOCK_PERCENTAGE * 100):
            status = "LOW_STOCK"
        elif occupancy_rate >= (settings.OVERSTOCK_PERCENTAGE * 100):
            status = "OVERSTOCKED"
        else:
            status = "NORMAL"

        return status, round(occupancy_rate, 2)

    @classmethod
    def auto_resolve_restocked_alerts(cls, db: Session, shelf_location: str):
        """
        Automatically marks active visual alerts (LOW_STOCK, UNCONFIRMED_STOCKOUT, FACINGS_EMPTY)
        as resolved when computer vision detects that front facings are restocked.
        RULE: If the shelf has 0 physical stock (last_verified_stock == 0 or current_stock == 0),
        OUT_OF_STOCK and INVENTORY_DISCREPANCY alerts MUST NOT be auto-resolved by camera vision.
        They require associate physical audit and reconciliation.
        """
        from app.models.alert import StockAlert
        inv = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).first()
        is_physically_zero = (inv is not None and (inv.last_verified_stock == 0 or inv.current_stock == 0))

        resolvable_types = ["LOW_STOCK", "UNCONFIRMED_STOCKOUT", "FACINGS_EMPTY"]
        if not is_physically_zero:
            resolvable_types.extend(["OUT_OF_STOCK", "INVENTORY_DISCREPANCY", "MIXED_SKU_OBSERVATION"])

        active_stock_alerts = db.query(StockAlert).filter(
            (StockAlert.shelf_location == shelf_location) | (StockAlert.shelf_code == shelf_location),
            StockAlert.is_resolved == False,
            StockAlert.alert_type.in_(resolvable_types),
        ).all()

        for alert in active_stock_alerts:
            alert.is_resolved = True
            alert.resolved_at = utc_now()
            alert.resolved_by = "SYSTEM_VISION_RESTOCK_VERIFIED"
        
        if active_stock_alerts:
            logger.info(f"Auto-resolved {len(active_stock_alerts)} restock alerts on '{shelf_location}'.")

    @classmethod
    def update_inventory_from_detection(
        cls,
        db: Session,
        shelf_location: str,
        detected_count: int,
        target_class: Optional[str] = None,
        product_id: Optional[int] = None,
        facing_capacity: Optional[int] = 6,
        media_hash: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Synchronizes YOLO detection results into the database `inventory` table.
        CRITICAL ARCHITECTURAL BOUNDARY:
        Camera inference updates visual telemetry:
          - visible_facings
          - facing_status
          - confidence_status
          - consecutive_zero_scans
          - verification_needed
          - last_scan_count
          - last_image_hash
        Camera inference MUST NOT modify trusted physical stock (`current_stock` or `last_verified_stock`).
        Authoritative physical stock modifications are strictly restricted to associate physical audits,
        POS/WMS settlement integrations, or explicit manual inventory reconciliation workflows.
        """
        # 1. Lookup all inventory items for this shelf location
        all_shelf_items = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).all()
        inv = all_shelf_items[0] if all_shelf_items else None
        is_mixed_sku = len(all_shelf_items) > 1

        # 2. Planogram / SKU attribution
        # Generic product_facing detections cannot be uniquely bound to an individual SKU on mixed bays
        if is_mixed_sku:
            product_id = None
            product = None
        else:
            if not product_id and inv and inv.product_id:
                product_id = inv.product_id
            elif not product_id and target_class and target_class.lower() not in ("product_facing", "retail_object", "facing"):
                matched_prod = db.query(Product).filter(Product.expected_coco_class == target_class.lower()).first()
                if matched_prod:
                    product_id = matched_prod.id
            product = db.query(Product).filter(Product.id == product_id).first() if product_id else (inv.product if inv else None)

        capacity = inv.max_capacity if inv else (product.max_capacity if product else 20)
        min_threshold = product.min_threshold if product else None
        shelf_facing_cap = inv.facing_capacity if (inv and inv.facing_capacity) else (facing_capacity or 6)

        prev_stock = inv.current_stock if inv else 0
        consecutive_zeros = inv.consecutive_zero_scans if inv else 0

        # Check for duplicate image scan
        is_duplicate_scan = False
        if media_hash and inv and inv.last_image_hash and media_hash == inv.last_image_hash:
            is_duplicate_scan = True
            logger.info(f"Duplicate scan detected on '{shelf_location}' (hash={media_hash[:10]}). Scan confirmation unchanged.")

        # 3. Confirmation Policy and Drop Anomaly Protection
        if detected_count == 0:
            if is_duplicate_scan:
                # Repeated upload of the same image must NOT count as an independent physical confirmation
                confidence_status = inv.confidence_status or "UNCONFIRMED_ZERO"
                status = inv.status or "UNCONFIRMED_STOCKOUT"
                facing_status = inv.facing_status or "UNCONFIRMED_ZERO"
                verification_needed = bool(inv.verification_needed)
            elif inv and prev_stock > 0 and consecutive_zeros == 0:
                # Drop Anomaly: Previously stocked shelf detected 0 in a single scan.
                # Mark as unconfirmed to protect physical inventory from lighting/camera glitches.
                confidence_status = "UNCONFIRMED_ZERO"
                facing_status = "UNCONFIRMED_ZERO"
                status = "UNCONFIRMED_STOCKOUT"
                consecutive_zeros = 1
                verification_needed = True
            elif inv and prev_stock > 0 and consecutive_zeros >= 1:
                # 2nd+ consecutive distinct zero scan: Visual front facings are confirmed empty!
                # Trusted physical stock is preserved because products may exist behind visible facings or in backstock.
                confidence_status = "CONFIRMED_FACINGS_EMPTY"
                facing_status = "CONFIRMED_FACINGS_EMPTY"
                status = "FACINGS_EMPTY"
                consecutive_zeros += 1
                verification_needed = True
            else:
                # Shelf was already 0 stock (e.g. from prior physical audit, or brand new empty bay)
                confidence_status = "CONFIRMED_EMPTY"
                facing_status = "CONFIRMED_FACINGS_EMPTY"
                status = "OUT_OF_STOCK"
                if not is_duplicate_scan:
                    consecutive_zeros += 1
                verification_needed = False
        else:
            consecutive_zeros = 0
            facing_status = "NORMAL"

            # Determine visual status from detected facings
            visual_status, _ = cls.calculate_status(
                detected_count=detected_count,
                capacity=capacity,
                min_threshold=min_threshold,
            )

            # Check if shelf is a mixed-SKU bay
            if is_mixed_sku:
                confidence_status = "MIXED_SKU_OBSERVATION_VERIFICATION_NEEDED"
                verification_needed = True
                status = inv.status if inv else "NORMAL"
            # Check if shelf previously had a physically verified zero-stock baseline
            elif inv and inv.last_verified_stock == 0:
                # Facings are visually observed, but trusted physical inventory was audited as 0.
                # Must NOT overwrite physical stock; flag reconciliation needed!
                confidence_status = "FACINGS_RESTOCKED_PHYSICAL_RECONCILIATION_NEEDED"
                verification_needed = True
                status = "OUT_OF_STOCK"
            # Check if visual facings exceed trusted physical stock (Discrepancy)
            elif inv and detected_count > prev_stock:
                confidence_status = "DISCREPANCY_DETECTED"
                verification_needed = True
                status = inv.status or "NORMAL"
            elif not inv:
                confidence_status = "UNCONFIGURED_INITIAL_SCAN"
                verification_needed = True
                status = visual_status
            else:
                confidence_status = "CONFIRMED_STOCKED"
                verification_needed = False
                status = inv.status or "NORMAL"

        if not inv:
            # For newly detected shelves with no prior inventory record:
            # Physical stock starts at 0 until verified by associate physical audit
            visual_status, _ = cls.calculate_status(
                detected_count=detected_count,
                capacity=capacity,
                min_threshold=min_threshold,
            )
            inv = Inventory(
                product_id=product_id,
                shelf_location=shelf_location,
                current_stock=0,
                last_verified_stock=None,
                max_capacity=capacity,
                visible_facings=detected_count,
                facing_capacity=shelf_facing_cap,
                facing_status=facing_status if detected_count == 0 else "NORMAL",
                confidence_status=confidence_status if detected_count == 0 else "UNCONFIGURED_INITIAL_SCAN",
                consecutive_zero_scans=consecutive_zeros,
                last_scan_count=detected_count,
                last_image_hash=media_hash,
                verification_needed=True,
                status=status if detected_count == 0 else visual_status,
                last_updated=utc_now(),
            )
            db.add(inv)
        else:
            if product_id:
                inv.product_id = product_id
            # NOTE: inv.current_stock and inv.last_verified_stock are PRESERVED!
            # Camera scans strictly update visual telemetry below:
            inv.visible_facings = detected_count
            inv.facing_capacity = shelf_facing_cap
            inv.facing_status = facing_status if detected_count == 0 else "NORMAL"
            inv.confidence_status = confidence_status
            inv.consecutive_zero_scans = consecutive_zeros
            inv.last_scan_count = detected_count
            if media_hash and not is_duplicate_scan:
                inv.last_image_hash = media_hash
            inv.verification_needed = verification_needed
            inv.status = status
            inv.last_updated = utc_now()

        # Check if visual restock qualifies to resolve operational alerts
        visual_status, _ = cls.calculate_status(
            detected_count=detected_count,
            capacity=capacity,
            min_threshold=min_threshold,
        )
        if detected_count > 0 and visual_status in ("NORMAL", "OVERSTOCKED"):
            cls.auto_resolve_restocked_alerts(db, shelf_location)

        # Synchronize backward-compatible Shelf table if present
        shelf = db.query(Shelf).filter(
            (Shelf.shelf_code == shelf_location) | (Shelf.aisle == shelf_location)
        ).first()
        if shelf:
            shelf.last_detected_count = detected_count
            shelf.visible_facings = detected_count
            shelf.confidence_status = confidence_status
            shelf.last_occupancy_rate = round((detected_count / shelf.capacity * 100.0), 2) if shelf.capacity > 0 else 0.0
            shelf.status = status
            shelf.last_checked_at = utc_now()
            db.add(shelf)

        db.commit()
        db.refresh(inv)

        return {
            "inventory_id": inv.id,
            "product_id": inv.product_id,
            "product_name": product.name if product else None,
            "product_sku": product.sku if product else None,
            "shelf_location": inv.shelf_location,
            "current_stock": inv.current_stock,
            "last_verified_stock": inv.last_verified_stock,
            "visible_facings": inv.visible_facings,
            "estimated_minimum_stock": inv.visible_facings,
            "facing_capacity": inv.facing_capacity,
            "facing_status": inv.facing_status,
            "confidence_status": inv.confidence_status,
            "consecutive_zero_scans": inv.consecutive_zero_scans,
            "is_duplicate_scan": is_duplicate_scan,
            "verification_needed": bool(inv.verification_needed),
            "max_capacity": inv.max_capacity,
            "occupancy_rate": inv.occupancy_rate,
            "status": inv.status,
            "last_updated": inv.last_updated.isoformat() if inv.last_updated else None,
        }

    @classmethod
    def record_physical_audit(
        cls,
        db: Session,
        shelf_location: str,
        audited_stock: int,
        auditor_id: str = "STORE_ASSOCIATE",
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Records an associate's physical inventory audit on a shelf bay.
        Adjusts trusted physical stock, updates last_verified_stock,
        resets consecutive_zero_scans, and dispatches or resolves alerts.
        """
        inv = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).first()
        if not inv:
            raise ValueError(f"Shelf location '{shelf_location}' not found in inventory.")

        inv.current_stock = audited_stock
        inv.last_verified_stock = audited_stock
        inv.verification_needed = False
        inv.consecutive_zero_scans = 0
        inv.last_updated = utc_now()

        capacity = inv.max_capacity or 20
        min_threshold = inv.product.min_threshold if inv.product else None

        from app.services.alert_service import AlertService
        if audited_stock <= 0:
            inv.status = "OUT_OF_STOCK"
            inv.confidence_status = "CONFIRMED_EMPTY"
            inv.facing_status = "CONFIRMED_FACINGS_EMPTY"
            inv.visible_facings = 0
            # Trigger confirmed out-of-stock alert
            AlertService.evaluate_and_generate_alerts(
                db=db,
                shelf_location=shelf_location,
                detected_count=0,
                capacity=capacity,
                product_id=inv.product_id,
            )
        else:
            status, _ = cls.calculate_status(audited_stock, capacity, min_threshold)
            inv.status = status
            inv.confidence_status = "CONFIRMED_STOCKED"
            cls.auto_resolve_restocked_alerts(db, shelf_location)

        db.commit()
        db.refresh(inv)
        logger.info(f"Physical inventory audit completed by {auditor_id} on '{shelf_location}': stock={audited_stock}")
        return inv.to_dict()

    @classmethod
    def get_inventory_items(
        cls,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        shelf_location: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> List[Inventory]:
        """Queries inventory records with optional filters."""
        query = db.query(Inventory)
        if shelf_location:
            query = query.filter(Inventory.shelf_location.ilike(f"%{shelf_location}%"))
        if status_filter:
            query = query.filter(Inventory.status == status_filter.upper())
        return query.offset(skip).limit(limit).all()

    @classmethod
    def get_inventory_summary(cls, db: Session) -> Dict[str, Any]:
        """
        Calculates storewide aggregate metrics:
        total stock, occupancy percentage, empty shelves count, and low stock warnings.
        """
        inv_items = db.query(Inventory).all()
        total_products = db.query(Product).count()

        total_units = sum(i.current_stock for i in inv_items)
        total_capacity = sum(i.max_capacity for i in inv_items)
        overall_occupancy = round((total_units / total_capacity * 100), 2) if total_capacity > 0 else 0.0

        out_of_stock = sum(1 for i in inv_items if i.status == "OUT_OF_STOCK")
        low_stock = sum(1 for i in inv_items if i.status == "LOW_STOCK")
        normal = sum(1 for i in inv_items if i.status == "NORMAL")

        items_data = [i.to_dict() for i in inv_items]

        # Also populate legacy 'shelves' key so existing frontend dashboard doesn't break
        shelves_compat = []
        for i in inv_items:
            shelves_compat.append({
                "shelf_code": i.shelf_location,
                "aisle": i.shelf_location,
                "level": "Tier 1",
                "target_sku": i.product.sku if i.product else None,
                "product_name": i.product.name if i.product else None,
                "capacity": i.max_capacity,
                "detected_count": i.current_stock,
                "occupancy_rate": i.occupancy_rate,
                "status": i.status,
                "last_checked_at": i.last_updated,
            })

        return {
            "total_inventory_items": len(inv_items),
            "total_shelves": len(inv_items),
            "monitored_products": total_products,
            "total_units_on_shelf": total_units,
            "total_items_on_shelf": total_units,
            "total_capacity": total_capacity,
            "overall_occupancy_rate": overall_occupancy,
            "out_of_stock_count": out_of_stock,
            "out_of_stock_shelves": out_of_stock,
            "low_stock_count": low_stock,
            "low_stock_shelves": low_stock,
            "normal_count": normal,
            "normal_shelves": normal,
            "items": items_data,
            "shelves": shelves_compat,
        }

    # Backward compatibility for existing audit logging test
    @classmethod
    def record_shelf_audit(
        cls,
        db: Session,
        shelf_code: str,
        detected_count: int,
        snapshot_filename: Optional[str] = None,
        annotated_filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        cls.update_inventory_from_detection(
            db=db,
            shelf_location=shelf_code,
            detected_count=detected_count,
        )
        calc_status, calc_rate = cls.calculate_status(detected_count, 20)
        log = InventoryLog(
            shelf_code=shelf_code,
            detected_count=detected_count,
            expected_capacity=20,
            occupancy_rate=calc_rate,
            status=calc_status,
            snapshot_filename=snapshot_filename,
            annotated_filename=annotated_filename,
            timestamp=utc_now(),
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return {"log_id": log.id}
