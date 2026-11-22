from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models.alert import StockAlert
from app.schemas.alert import AlertResponse, AlertSummary, AlertCreate, AlertUpdate
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["Stock Alerts"])


@router.get("", summary="Get all stock alerts")
def get_alerts(
    unresolved_only: bool = Query(False, description="Filter for unresolved alerts"),
    unacknowledged_only: bool = Query(False, description="Filter for unacknowledged alerts"),
    severity: Optional[str] = Query(None, description="Filter by severity: CRITICAL, WARNING, INFO"),
    shelf_location: Optional[str] = Query(None, description="Filter by shelf location/code"),
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """
    Returns real-time retail alerts for out-of-stock items, low stock warnings,
    unconfirmed drops, and misplaced/foreign objects detected by YOLO computer vision.
    """
    query = db.query(StockAlert)

    if unresolved_only:
        query = query.filter(StockAlert.is_resolved == False)
    elif unacknowledged_only:
        query = query.filter(StockAlert.is_acknowledged == False)

    if severity:
        query = query.filter(StockAlert.severity == severity.upper())
    if shelf_location:
        query = query.filter(
            (StockAlert.shelf_location.ilike(f"%{shelf_location}%"))
            | (StockAlert.shelf_code.ilike(f"%{shelf_location}%"))
        )

    alerts = query.order_by(desc(StockAlert.timestamp)).offset(skip).limit(limit).all()
    return [a.to_dict() for a in alerts]


@router.get("/summary", response_model=AlertSummary, summary="Get stock alerts summary statistics")
def get_alert_summary(db: Session = Depends(get_db)):
    """
    Returns counts of active, unresolved, critical, warning, and info level alerts.
    """
    return AlertService.get_alert_summary(db)


@router.post("/{alert_id}/acknowledge", summary="Acknowledge an alert (staff saw it)")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """
    Marks an alert as acknowledged by a store clerk without falsely implying physical resolution.
    """
    alert = AlertService.acknowledge_alert(db, alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock alert ID {alert_id} not found.",
        )
    return alert.to_dict()


@router.post("/{alert_id}/resolve", summary="Resolve an alert (shelf problem fixed)")
@router.put("/{alert_id}/resolve", summary="Resolve an alert")
def resolve_alert(
    alert_id: int,
    audit_note: Optional[str] = Query(None, description="Optional audit note or reconciliation reference"),
    db: Session = Depends(get_db),
):
    """
    Marks an alert as resolved because the physical stock was replenished or verified.
    """
    alert = AlertService.resolve_alert(db, alert_id, resolved_by="STORE_STAFF", audit_note=audit_note)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock alert ID {alert_id} not found.",
        )
    return alert.to_dict()


@router.post("/acknowledge-all", summary="Acknowledge all pending alerts")
def acknowledge_all_alerts(db: Session = Depends(get_db)):
    """
    Marks all pending alerts as acknowledged without clearing physical resolution.
    """
    count = AlertService.acknowledge_all_alerts(db)
    return {"message": f"Successfully acknowledged {count} alerts."}


@router.post("/resolve-all", summary="Resolve all pending alerts")
def resolve_all_alerts(db: Session = Depends(get_db)):
    """
    Marks operational alerts as resolved storewide.
    Confirmed physical stockout alerts on zero-stock bays are preserved pending physical audit.
    """
    res = AlertService.resolve_all_alerts(db, resolved_by="STORE_STAFF")
    count = res["resolved_count"]
    preserved = res.get("preserved_stockouts", 0)
    if preserved > 0:
        msg = f"Successfully resolved {count} operational alerts. {preserved} physically verified stockout alerts preserved pending physical inventory audit."
    else:
        msg = f"Successfully resolved {count} alerts."
    return {
        "message": msg,
        "resolved_count": count,
        "preserved_stockouts": preserved,
    }
