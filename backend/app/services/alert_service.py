from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.alert import StockAlert
from app.models.product import Product
from app.models.inventory import Inventory
import logging

logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)


class AlertService:
    """
    Stock Alert Service:
    Evaluates inventory states, generates alerts for critical out-of-stock and low-stock
    conditions, prevents duplicate notifications, and manages alert resolution.
    """

    @classmethod
    def evaluate_and_generate_alerts(
        cls,
        db: Session,
        shelf_location: str,
        detected_count: int,
        capacity: int,
        foreign_items: Optional[List[str]] = None,
        product_id: Optional[int] = None,
        product_sku: Optional[str] = None,
    ) -> List[StockAlert]:
        """
        Evaluates detected stock counts against shelf parameters and creates stock alerts.
        """
        generated_alerts: List[StockAlert] = []

        # Find inventory and product links if available
        inv = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).first()
        inv_id = inv.id if inv else None
        
        if not product_id and inv and inv.product_id:
            product_id = inv.product_id
        elif not product_id and product_sku:
            prod = db.query(Product).filter(Product.sku == product_sku).first()
            if prod:
                product_id = prod.id

        # 1. OUT OF STOCK / FACINGS EMPTY / UNCONFIRMED condition (0 items detected by camera)
        if detected_count <= 0:
            if inv and inv.confidence_status == "UNCONFIRMED_ZERO":
                msg = f"ANOMALY WARNING: Shelf '{shelf_location}' reported 0 detections in a single scan. Observation unconfirmed - verify camera line of sight or confirm empty shelf."
                alert = cls._create_if_not_duplicate(
                    db=db,
                    alert_type="UNCONFIRMED_STOCKOUT",
                    severity="WARNING",
                    message=msg,
                    shelf_location=shelf_location,
                    product_id=product_id,
                    inventory_id=inv_id,
                    confirmation_status="UNCONFIRMED_PENDING_VERIFICATION",
                )
                if alert:
                    generated_alerts.append(alert)
            elif inv and inv.confidence_status == "CONFIRMED_FACINGS_EMPTY":
                stock_val = inv.current_stock if inv.current_stock is not None else 0
                msg = f"FACINGS EMPTY: Confirmed front shelf facings are empty on '{shelf_location}'. Trusted physical stock ({stock_val} items) preserved. Associate replenishment or physical audit required."
                alert = cls._create_if_not_duplicate(
                    db=db,
                    alert_type="FACINGS_EMPTY",
                    severity="WARNING",
                    message=msg,
                    shelf_location=shelf_location,
                    product_id=product_id,
                    inventory_id=inv_id,
                    confirmation_status="CONFIRMED_FACINGS_EMPTY",
                )
                if alert:
                    generated_alerts.append(alert)
            else:
                msg = f"CRITICAL: Shelf '{shelf_location}' is completely OUT OF STOCK! Immediate restock required."
                alert = cls._create_if_not_duplicate(
                    db=db,
                    alert_type="OUT_OF_STOCK",
                    severity="CRITICAL",
                    message=msg,
                    shelf_location=shelf_location,
                    product_id=product_id,
                    inventory_id=inv_id,
                    confirmation_status="CONFIRMED",
                )
                if alert:
                    generated_alerts.append(alert)

        # 2. LOW STOCK condition (< 30% of capacity) - Guard against zero/negative capacity
        elif capacity > 0 and (detected_count / capacity) < 0.30:
            msg = f"WARNING: Low stock detected on shelf '{shelf_location}'. Remaining: {detected_count}/{capacity} items."
            alert = cls._create_if_not_duplicate(
                db=db,
                alert_type="LOW_STOCK",
                severity="WARNING",
                message=msg,
                shelf_location=shelf_location,
                product_id=product_id,
                inventory_id=inv_id,
                confirmation_status="CONFIRMED",
            )
            if alert:
                generated_alerts.append(alert)

        # 3. OVERSTOCKED condition (> 120% of capacity) - Guard against zero/negative capacity
        elif capacity > 0 and (detected_count / capacity) > 1.20:
            msg = f"INFO: Shelf '{shelf_location}' is overstocked: {detected_count}/{capacity} items."
            alert = cls._create_if_not_duplicate(
                db=db,
                alert_type="CAPACITY_EXCEEDED",
                severity="INFO",
                message=msg,
                shelf_location=shelf_location,
                product_id=product_id,
                inventory_id=inv_id,
                confirmation_status="CONFIRMED",
            )
            if alert:
                generated_alerts.append(alert)

        # 4. MISPLACED / FOREIGN ITEMS condition
        if foreign_items and len(foreign_items) > 0:
            foreign_str = ", ".join(sorted(set(foreign_items)))
            msg = f"MISPLACED ITEM: Foreign objects ({foreign_str}) detected on shelf '{shelf_location}'."
            alert = cls._create_if_not_duplicate(
                db=db,
                alert_type="MISPLACED_ITEM",
                severity="WARNING",
                message=msg,
                shelf_location=shelf_location,
                product_id=product_id,
                inventory_id=inv_id,
                confirmation_status="CONFIRMED",
            )
            if alert:
                generated_alerts.append(alert)

        # 5. INVENTORY DISCREPANCY condition: Physical stock is 0, but camera detected visible items
        if detected_count > 0 and inv and (inv.current_stock == 0 or inv.last_verified_stock == 0):
            msg = (
                f"DISCREPANCY WARNING: Shelf '{shelf_location}' has 0 trusted physical stock, "
                f"but camera localized {detected_count} visible items. Associate audit and reconciliation required."
            )
            alert = cls._create_if_not_duplicate(
                db=db,
                alert_type="INVENTORY_DISCREPANCY",
                severity="WARNING",
                message=msg,
                shelf_location=shelf_location,
                product_id=product_id,
                inventory_id=inv_id,
                confirmation_status="PENDING_PHYSICAL_RECONCILIATION",
            )
            if alert:
                generated_alerts.append(alert)

        # 6. MIXED-SKU BAY condition: Multiple configured products on this shelf bay
        all_shelf_items = db.query(Inventory).filter(Inventory.shelf_location == shelf_location).all()
        if len(all_shelf_items) > 1 and detected_count > 0:
            msg = (
                f"MIXED-SKU OBSERVATION: Shelf '{shelf_location}' has {len(all_shelf_items)} products mapped. "
                f"Camera localized {detected_count} facings. Associate physical audit required for per-SKU allocation."
            )
            alert = cls._create_if_not_duplicate(
                db=db,
                alert_type="MIXED_SKU_OBSERVATION",
                severity="INFO",
                message=msg,
                shelf_location=shelf_location,
                product_id=None,
                inventory_id=inv_id,
                confirmation_status="MIXED_SKU_PENDING_AUDIT",
            )
            if alert:
                generated_alerts.append(alert)

        return generated_alerts

    @classmethod
    def _create_if_not_duplicate(
        cls,
        db: Session,
        alert_type: str,
        severity: str,
        message: str,
        shelf_location: str,
        product_id: Optional[int] = None,
        inventory_id: Optional[int] = None,
        confirmation_status: str = "CONFIRMED",
    ) -> Optional[StockAlert]:
        """
        Deduplicates alerts: avoids inserting duplicate alerts for the same bay and type
        while an active unresolved alert already exists.
        """
        existing = db.query(StockAlert).filter(
            StockAlert.alert_type == alert_type,
            (StockAlert.shelf_location == shelf_location) | (StockAlert.shelf_code == shelf_location),
            StockAlert.is_resolved == False,
        ).first()

        if existing:
            return None

        alert = StockAlert(
            product_id=product_id,
            inventory_id=inventory_id,
            shelf_location=shelf_location,
            shelf_code=shelf_location,
            alert_type=alert_type,
            severity=severity,
            message=message,
            confirmation_status=confirmation_status,
            is_resolved=False,
            is_acknowledged=False,
            timestamp=utc_now(),
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        logger.info(f"Created StockAlert: [{severity}] {alert_type} on '{shelf_location}'")
        return alert

    @classmethod
    def resolve_alert(
        cls,
        db: Session,
        alert_id: int,
        resolved_by: Optional[str] = "STORE_STAFF",
        audit_note: Optional[str] = None,
    ) -> Optional[StockAlert]:
        """Marks an alert as resolved because the physical stock condition was corrected or audited."""
        from app.models.inventory import Inventory
        alert = db.query(StockAlert).filter(StockAlert.id == alert_id).first()
        if alert:
            bay = alert.shelf_location or alert.shelf_code
            inv = db.query(Inventory).filter(Inventory.shelf_location == bay).first() if bay else None
            is_confirmed_physical_zero = (
                alert.alert_type == "OUT_OF_STOCK" and
                inv is not None and
                (inv.last_verified_stock == 0 or inv.current_stock == 0)
            )

            actor = f"AUDITED_RECONCILIATION_{resolved_by or 'STORE_STAFF'}" if is_confirmed_physical_zero else (resolved_by or "STORE_STAFF")
            if audit_note:
                alert.message = f"{alert.message} [Resolution Audit: {audit_note}]"

            alert.is_resolved = True
            alert.is_acknowledged = True
            alert.resolved_at = utc_now()
            alert.resolved_by = actor
            if not alert.acknowledged_at:
                alert.acknowledged_at = alert.resolved_at
            db.commit()
            db.refresh(alert)
        return alert

    @classmethod
    def acknowledge_alert(cls, db: Session, alert_id: int) -> Optional[StockAlert]:
        """Marks an alert as acknowledged (seen by store staff) without falsely resolving it."""
        alert = db.query(StockAlert).filter(StockAlert.id == alert_id).first()
        if alert:
            alert.is_acknowledged = True
            alert.acknowledged_at = utc_now()
            db.commit()
            db.refresh(alert)
        return alert

    @classmethod
    def resolve_all_alerts(cls, db: Session, resolved_by: Optional[str] = "STORE_STAFF") -> Dict[str, Any]:
        """
        Resolves operational/warning alerts storewide.
        RULE: Confirmed physical OUT_OF_STOCK alerts on zero-stock bays are preserved pending an inventory audit,
        preventing bulk resolution from falsely implying physical replenishment.
        """
        from app.models.inventory import Inventory
        unresolved = db.query(StockAlert).filter(StockAlert.is_resolved == False).all()
        now = utc_now()
        resolved_count = 0
        preserved_stockouts = 0

        for a in unresolved:
            bay = a.shelf_location or a.shelf_code
            inv = db.query(Inventory).filter(Inventory.shelf_location == bay).first() if bay else None
            is_confirmed_physical_zero = (
                a.alert_type in ("OUT_OF_STOCK", "INVENTORY_DISCREPANCY") and
                inv is not None and
                (inv.last_verified_stock == 0 or inv.current_stock == 0)
            )

            if is_confirmed_physical_zero:
                # Do NOT falsely clear confirmed physical stockout in bulk; require physical audit
                preserved_stockouts += 1
                a.is_acknowledged = True
                if not a.acknowledged_at:
                    a.acknowledged_at = now
                continue

            a.is_resolved = True
            a.is_acknowledged = True
            a.resolved_at = now
            a.resolved_by = resolved_by
            if not a.acknowledged_at:
                a.acknowledged_at = now
            resolved_count += 1

        db.commit()
        return {
            "resolved_count": resolved_count,
            "preserved_stockouts": preserved_stockouts,
            "total_unresolved": len(unresolved),
        }

    @classmethod
    def acknowledge_all_alerts(cls, db: Session) -> int:
        """Acknowledges all active unacknowledged alerts storewide without resolving them."""
        unack = db.query(StockAlert).filter(StockAlert.is_acknowledged == False).all()
        now = utc_now()
        for a in unack:
            a.is_acknowledged = True
            a.acknowledged_at = now
        db.commit()
        return len(unack)

    @classmethod
    def get_alert_summary(cls, db: Session) -> Dict[str, int]:
        total = db.query(StockAlert).count()
        unresolved = db.query(StockAlert).filter(StockAlert.is_resolved == False).count()
        unack = db.query(StockAlert).filter(StockAlert.is_acknowledged == False).count()
        critical = db.query(StockAlert).filter(StockAlert.is_resolved == False, StockAlert.severity == "CRITICAL").count()
        warning = db.query(StockAlert).filter(StockAlert.is_resolved == False, StockAlert.severity == "WARNING").count()
        info = db.query(StockAlert).filter(StockAlert.is_resolved == False, StockAlert.severity == "INFO").count()

        return {
            "total_alerts": total,
            "unresolved_count": unresolved,
            "unacknowledged_count": unack,
            "unacknowledged": unack,
            "critical_count": critical,
            "warning_count": warning,
            "info_count": info,
        }
