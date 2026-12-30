from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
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
from app.models.entities import Asset, AssetAllocation, Department, User
from app.schemas.schemas import AllocationCreate, MessageResponse
from app.services.audit_service import log_audit
from app.utils.formatters import serialize_allocation

router = APIRouter(prefix="/allocations", tags=["Asset Allocations"])


@router.get("/")
def list_allocations(
    active_only: bool = Query(default=False),
    department_id: Optional[int] = Query(default=None),
    asset_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AssetAllocation).options(
        joinedload(AssetAllocation.asset).joinedload(Asset.category),
        joinedload(AssetAllocation.department),
        joinedload(AssetAllocation.allocated_by),
    )
    if active_only:
        q = q.filter(AssetAllocation.is_active == True)  # noqa: E712
    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(AssetAllocation.department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(AssetAllocation.department_id == department_id)
    if asset_id is not None:
        q = q.filter(AssetAllocation.asset_id == asset_id)

    rows = q.order_by(AssetAllocation.is_active.desc(), AssetAllocation.created_at.desc()).all()
    if search:
        s = search.strip().lower()
        rows = [
            r
            for r in rows
            if (r.asset and (s in r.asset.asset_id.lower() or s in r.asset.name.lower()))
            or (r.department and s in r.department.name.lower())
        ]
    return [serialize_allocation(r) for r in rows]


@router.post("/", status_code=status.HTTP_201_CREATED)
def allocate_asset(
    payload: AllocationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    asset = db.query(Asset).filter(Asset.id == payload.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset.status in ("Disposed", "Retired") or asset.is_archived:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot allocate asset '{asset.asset_id}' because it is {asset.status}",
        )

    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    existing_active = (
        db.query(AssetAllocation)
        .filter(
            AssetAllocation.asset_id == asset.id,
            AssetAllocation.is_active == True,  # noqa: E712
        )
        .first()
    )
    if existing_active or asset.current_department_id is not None:
        current_dept_name = (
            existing_active.department.name
            if existing_active and existing_active.department
            else "another department"
        )
        raise HTTPException(
            status_code=409,
            detail=f"Asset '{asset.asset_id}' is already actively allocated to {current_dept_name}. Use Transfer instead.",
        )

    alloc = AssetAllocation(
        asset_id=asset.id,
        department_id=dept.id,
        allocated_by_id=current_user.id,
        allocation_date=payload.allocation_date or date.today(),
        is_active=True,
        active_asset_id=asset.id,
        notes=payload.notes,
    )
    asset.current_department_id = dept.id
    if asset.status == "Available":
        asset.status = "Allocated"

    db.add(alloc)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Asset '{asset.asset_id}' is already actively allocated.",
        )

    log_audit(
        db,
        action="ASSET_ALLOCATED",
        entity_type="AssetAllocation",
        entity_id=asset.asset_id,
        details=f"Allocated asset '{asset.asset_id}' to department '{dept.name}'",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    alloc = (
        db.query(AssetAllocation)
        .options(
            joinedload(AssetAllocation.asset).joinedload(Asset.category),
            joinedload(AssetAllocation.department),
            joinedload(AssetAllocation.allocated_by),
        )
        .filter(AssetAllocation.id == alloc.id)
        .first()
    )
    return serialize_allocation(alloc)


@router.post("/{allocation_id}/release", response_model=MessageResponse)
def release_allocation(
    allocation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    alloc = (
        db.query(AssetAllocation)
        .options(joinedload(AssetAllocation.asset), joinedload(AssetAllocation.department))
        .filter(AssetAllocation.id == allocation_id)
        .first()
    )
    if not alloc:
        raise HTTPException(status_code=404, detail="Allocation record not found")
    if not alloc.is_active:
        raise HTTPException(status_code=400, detail="Allocation is already released")

    alloc.is_active = False
    alloc.active_asset_id = None
    alloc.released_date = date.today()
    if alloc.asset:
        alloc.asset.current_department_id = None
        if alloc.asset.status == "Allocated":
            alloc.asset.status = "Available"

    log_audit(
        db,
        action="ALLOCATION_RELEASED",
        entity_type="AssetAllocation",
        entity_id=alloc.asset.asset_id if alloc.asset else allocation_id,
        details=f"Released allocation from department '{alloc.department.name if alloc.department else ''}'",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Asset allocation released successfully")
