from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import (
    ROLE_ASSET_MANAGER,
    ROLE_SUPER_ADMIN,
    get_client_ip,
    get_current_user,
    is_department_manager,
    require_roles,
)
from app.models.entities import Asset, MaintenanceRecord, User
from app.schemas.schemas import MaintenanceCreate, MaintenanceUpdate
from app.services.audit_service import log_audit
from app.utils.formatters import serialize_maintenance

router = APIRouter(prefix="/maintenance", tags=["Maintenance"])


@router.get("/")
def list_maintenance(
    asset_id: Optional[int] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(MaintenanceRecord)
        .join(Asset, MaintenanceRecord.asset_id == Asset.id)
        .options(
            joinedload(MaintenanceRecord.asset).joinedload(Asset.current_department),
            joinedload(MaintenanceRecord.recorded_by),
        )
    )
    if asset_id is not None:
        q = q.filter(MaintenanceRecord.asset_id == asset_id)
    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(Asset.current_department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(Asset.current_department_id == department_id)
    if status_filter:
        q = q.filter(MaintenanceRecord.status == status_filter)
    if date_from:
        q = q.filter(MaintenanceRecord.maintenance_date >= date_from)
    if date_to:
        q = q.filter(MaintenanceRecord.maintenance_date <= date_to)

    rows = q.order_by(MaintenanceRecord.maintenance_date.desc(), MaintenanceRecord.created_at.desc()).all()
    if search:
        s = search.strip().lower()
        rows = [
            r
            for r in rows
            if (r.asset and (s in r.asset.asset_id.lower() or s in r.asset.name.lower()))
            or s in (r.maintenance_type or "").lower()
            or s in (r.description or "").lower()
        ]
    return [serialize_maintenance(r) for r in rows]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_maintenance(
    payload: MaintenanceCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset.status == "Disposed":
        raise HTTPException(
            status_code=400, detail="Cannot record maintenance for a disposed asset"
        )

    rec = MaintenanceRecord(
        asset_id=asset.id,
        maintenance_type=payload.maintenance_type,
        description=payload.description,
        maintenance_date=payload.maintenance_date or date.today(),
        completion_date=payload.completion_date,
        cost=payload.cost,
        performed_by=payload.performed_by,
        status=payload.status,
        recorded_by_id=current_user.id,
        notes=payload.notes,
    )
    if payload.status == "In Progress":
        asset.status = "Under Maintenance"

    db.add(rec)
    db.flush()
    log_audit(
        db,
        action="MAINTENANCE_RECORDED",
        entity_type="MaintenanceRecord",
        entity_id=asset.asset_id,
        details=f"Recorded {payload.maintenance_type} ({payload.status}) for '{asset.asset_id}' cost={payload.cost}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    rec = (
        db.query(MaintenanceRecord)
        .options(
            joinedload(MaintenanceRecord.asset).joinedload(Asset.current_department),
            joinedload(MaintenanceRecord.recorded_by),
        )
        .filter(MaintenanceRecord.id == rec.id)
        .first()
    )
    return serialize_maintenance(rec)


@router.put("/{record_id}")
def update_maintenance(
    record_id: int,
    payload: MaintenanceUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    rec = (
        db.query(MaintenanceRecord)
        .options(joinedload(MaintenanceRecord.asset))
        .filter(MaintenanceRecord.id == record_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Maintenance record not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(rec, k, v)

    asset = rec.asset
    if asset and asset.status != "Disposed":
        if rec.status == "In Progress":
            asset.status = "Under Maintenance"
        elif rec.status in ("Completed", "Cancelled"):
            # Only restore if no other in-progress maintenance exists
            other_active = (
                db.query(MaintenanceRecord)
                .filter(
                    MaintenanceRecord.asset_id == asset.id,
                    MaintenanceRecord.id != rec.id,
                    MaintenanceRecord.status == "In Progress",
                )
                .first()
            )
            if not other_active and asset.status == "Under Maintenance":
                asset.status = (
                    "Allocated" if asset.current_department_id else "Available"
                )
            if rec.status == "Completed" and not rec.completion_date:
                rec.completion_date = date.today()

    log_audit(
        db,
        action="MAINTENANCE_UPDATED",
        entity_type="MaintenanceRecord",
        entity_id=asset.asset_id if asset else record_id,
        details=f"Updated maintenance #{rec.id} status={rec.status} cost={rec.cost}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    rec = (
        db.query(MaintenanceRecord)
        .options(
            joinedload(MaintenanceRecord.asset).joinedload(Asset.current_department),
            joinedload(MaintenanceRecord.recorded_by),
        )
        .filter(MaintenanceRecord.id == rec.id)
        .first()
    )
    return serialize_maintenance(rec)
