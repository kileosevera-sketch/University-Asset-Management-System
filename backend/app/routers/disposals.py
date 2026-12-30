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
    require_roles,
)
from app.models.entities import Asset, AssetAllocation, DisposalRecord, User
from app.schemas.schemas import DisposalCreate
from app.services.audit_service import log_audit
from app.utils.formatters import serialize_disposal

router = APIRouter(prefix="/disposals", tags=["Asset Disposals"])


@router.get("/")
def list_disposals(
    search: Optional[str] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(DisposalRecord).options(
        joinedload(DisposalRecord.asset).joinedload(Asset.category),
        joinedload(DisposalRecord.approved_by),
        joinedload(DisposalRecord.recorded_by),
    )
    if date_from:
        q = q.filter(DisposalRecord.disposal_date >= date_from)
    if date_to:
        q = q.filter(DisposalRecord.disposal_date <= date_to)

    rows = q.order_by(DisposalRecord.disposal_date.desc(), DisposalRecord.created_at.desc()).all()
    if search:
        s = search.strip().lower()
        rows = [
            r
            for r in rows
            if (r.asset and (s in r.asset.asset_id.lower() or s in r.asset.name.lower()))
            or s in (r.disposal_method or "").lower()
            or s in (r.disposal_reason or "").lower()
        ]
    return [serialize_disposal(r) for r in rows]


@router.post("/", status_code=status.HTTP_201_CREATED)
def dispose_asset(
    payload: DisposalCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset.status == "Disposed":
        raise HTTPException(
            status_code=409, detail=f"Asset '{asset.asset_id}' is already disposed"
        )
    if (
        db.query(DisposalRecord)
        .filter(DisposalRecord.asset_id == asset.id)
        .first()
    ):
        raise HTTPException(
            status_code=409,
            detail=f"A disposal record already exists for asset '{asset.asset_id}'",
        )

    d_date = payload.disposal_date or date.today()
    rec = DisposalRecord(
        asset_id=asset.id,
        disposal_date=d_date,
        disposal_reason=payload.disposal_reason,
        disposal_method=payload.disposal_method,
        disposal_value=payload.disposal_value,
        approved_by_id=current_user.id,
        recorded_by_id=current_user.id,
        notes=payload.notes,
    )
    db.add(rec)

    # Release active allocation while preserving asset & history (never delete!)
    active_alloc = (
        db.query(AssetAllocation)
        .filter(
            AssetAllocation.asset_id == asset.id,
            AssetAllocation.is_active == True,  # noqa: E712
        )
        .first()
    )
    if active_alloc:
        active_alloc.is_active = False
        active_alloc.active_asset_id = None
        active_alloc.released_date = d_date

    asset.status = "Disposed"
    asset.current_department_id = None
    asset.is_archived = True

    db.flush()
    log_audit(
        db,
        action="ASSET_DISPOSED",
        entity_type="DisposalRecord",
        entity_id=asset.asset_id,
        details=f"Disposed asset '{asset.asset_id}' via {payload.disposal_method} (value={payload.disposal_value}); record preserved",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    rec = (
        db.query(DisposalRecord)
        .options(
            joinedload(DisposalRecord.asset).joinedload(Asset.category),
            joinedload(DisposalRecord.approved_by),
            joinedload(DisposalRecord.recorded_by),
        )
        .filter(DisposalRecord.id == rec.id)
        .first()
    )
    return serialize_disposal(rec)
