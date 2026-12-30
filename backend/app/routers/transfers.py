from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import (
    ROLE_ASSET_MANAGER,
    ROLE_DEPT_MANAGER,
    ROLE_SUPER_ADMIN,
    get_client_ip,
    get_current_user,
    is_department_manager,
    require_roles,
)
from app.models.entities import Asset, AssetAllocation, AssetTransfer, Department, User
from app.schemas.schemas import TransferCreate, TransferStatusUpdate
from app.services.audit_service import log_audit
from app.utils.formatters import serialize_transfer

router = APIRouter(prefix="/transfers", tags=["Asset Transfers"])


def _execute_transfer(
    db: Session,
    asset: Asset,
    to_dept: Department,
    transfer_date: date,
    user: User,
    notes: Optional[str] = None,
) -> Optional[Department]:
    """Close existing active allocation and open a new one atomically."""
    prev_dept_id = asset.current_department_id
    prev_dept = (
        db.query(Department).filter(Department.id == prev_dept_id).first()
        if prev_dept_id
        else None
    )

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
        active_alloc.released_date = transfer_date
        db.flush()

    new_alloc = AssetAllocation(
        asset_id=asset.id,
        department_id=to_dept.id,
        allocated_by_id=user.id,
        allocation_date=transfer_date,
        is_active=True,
        active_asset_id=asset.id,
        notes=f"Transferred from {prev_dept.name if prev_dept else 'Unallocated'}. {notes or ''}".strip(),
    )
    db.add(new_alloc)
    asset.current_department_id = to_dept.id
    if asset.status == "Available":
        asset.status = "Allocated"
    return prev_dept


@router.get("/")
def list_transfers(
    asset_id: Optional[int] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AssetTransfer).options(
        joinedload(AssetTransfer.asset),
        joinedload(AssetTransfer.from_department),
        joinedload(AssetTransfer.to_department),
        joinedload(AssetTransfer.transferred_by),
    )
    if asset_id is not None:
        q = q.filter(AssetTransfer.asset_id == asset_id)
    if is_department_manager(current_user) and current_user.department_id:
        dept_id = current_user.department_id
        q = q.filter(
            (AssetTransfer.from_department_id == dept_id)
            | (AssetTransfer.to_department_id == dept_id)
        )
    elif department_id is not None:
        q = q.filter(
            (AssetTransfer.from_department_id == department_id)
            | (AssetTransfer.to_department_id == department_id)
        )
    if status_filter:
        q = q.filter(AssetTransfer.status == status_filter)

    rows = q.order_by(AssetTransfer.transfer_date.desc(), AssetTransfer.created_at.desc()).all()
    if search:
        s = search.strip().lower()
        rows = [
            r
            for r in rows
            if (r.asset and (s in r.asset.asset_id.lower() or s in r.asset.name.lower()))
            or (r.from_department and s in r.from_department.name.lower())
            or (r.to_department and s in r.to_department.name.lower())
        ]
    return [serialize_transfer(r) for r in rows]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_transfer(
    payload: TransferCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER, ROLE_DEPT_MANAGER])
    ),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset.status in ("Disposed", "Retired") or asset.is_archived:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transfer asset '{asset.asset_id}' because it is {asset.status}",
        )

    to_dept = db.query(Department).filter(Department.id == payload.to_department_id).first()
    if not to_dept:
        raise HTTPException(status_code=404, detail="Target department not found")

    if asset.current_department_id == to_dept.id:
        raise HTTPException(
            status_code=400,
            detail=f"Asset '{asset.asset_id}' is already allocated to {to_dept.name}",
        )

    t_date = payload.transfer_date or date.today()
    is_dept_mgr = is_department_manager(current_user)

    if is_dept_mgr:
        if (
            current_user.department_id
            and asset.current_department_id != current_user.department_id
        ):
            raise HTTPException(
                status_code=403,
                detail="Department managers can only request transfers for their own department's assets",
            )
        transfer = AssetTransfer(
            asset_id=asset.id,
            from_department_id=asset.current_department_id,
            to_department_id=to_dept.id,
            transferred_by_id=current_user.id,
            transfer_date=t_date,
            status="Requested",
            notes=payload.notes,
        )
        action_label = "TRANSFER_REQUESTED"
        detail_msg = f"Requested transfer of '{asset.asset_id}' to '{to_dept.name}'"
    else:
        prev_dept = _execute_transfer(
            db, asset, to_dept, t_date, current_user, payload.notes
        )
        transfer = AssetTransfer(
            asset_id=asset.id,
            from_department_id=prev_dept.id if prev_dept else None,
            to_department_id=to_dept.id,
            transferred_by_id=current_user.id,
            transfer_date=t_date,
            status="Completed",
            notes=payload.notes,
        )
        action_label = "ASSET_TRANSFERRED"
        detail_msg = f"Transferred '{asset.asset_id}' from '{prev_dept.name if prev_dept else 'Unallocated'}' to '{to_dept.name}'"

    db.add(transfer)
    db.flush()
    log_audit(
        db,
        action=action_label,
        entity_type="AssetTransfer",
        entity_id=asset.asset_id,
        details=detail_msg,
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    transfer = (
        db.query(AssetTransfer)
        .options(
            joinedload(AssetTransfer.asset),
            joinedload(AssetTransfer.from_department),
            joinedload(AssetTransfer.to_department),
            joinedload(AssetTransfer.transferred_by),
        )
        .filter(AssetTransfer.id == transfer.id)
        .first()
    )
    return serialize_transfer(transfer)


@router.patch("/{transfer_id}/status")
def update_transfer_status(
    transfer_id: int,
    payload: TransferStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    transfer = (
        db.query(AssetTransfer)
        .options(joinedload(AssetTransfer.asset), joinedload(AssetTransfer.to_department))
        .filter(AssetTransfer.id == transfer_id)
        .first()
    )
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer record not found")
    if transfer.status in ("Completed", "Rejected"):
        raise HTTPException(
            status_code=400, detail=f"Transfer is already {transfer.status}"
        )

    if payload.status in ("Approved", "Completed"):
        _execute_transfer(
            db,
            transfer.asset,
            transfer.to_department,
            transfer.transfer_date,
            current_user,
            payload.notes or transfer.notes,
        )
        transfer.status = "Completed"
    else:
        transfer.status = "Rejected"

    if payload.notes:
        transfer.notes = f"{transfer.notes or ''} | {payload.notes}".strip(" |")

    log_audit(
        db,
        action=f"TRANSFER_{transfer.status.upper()}",
        entity_type="AssetTransfer",
        entity_id=transfer.asset.asset_id if transfer.asset else transfer_id,
        details=f"Transfer #{transfer.id} marked {transfer.status}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    transfer = (
        db.query(AssetTransfer)
        .options(
            joinedload(AssetTransfer.asset),
            joinedload(AssetTransfer.from_department),
            joinedload(AssetTransfer.to_department),
            joinedload(AssetTransfer.transferred_by),
        )
        .filter(AssetTransfer.id == transfer.id)
        .first()
    )
    return serialize_transfer(transfer)
