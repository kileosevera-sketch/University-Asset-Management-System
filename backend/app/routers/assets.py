import math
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
from app.models.entities import (
    Asset,
    AssetAllocation,
    AssetCategory,
    AssetTransfer,
    Department,
    DisposalRecord,
    MaintenanceRecord,
    User,
)
from app.schemas.schemas import AssetCreate, AssetUpdate, MessageResponse
from app.services.audit_service import log_audit
from app.services.depreciation_service import (
    build_depreciation_schedule,
    calculate_asset_depreciation,
)
from app.utils.formatters import (
    serialize_allocation,
    serialize_asset,
    serialize_disposal,
    serialize_maintenance,
    serialize_transfer,
)

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("/")
def list_assets(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    condition: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    include_archived: bool = Query(default=False),
    unallocated_only: bool = Query(default=False),
    reporting_year: Optional[int] = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    q = db.query(Asset).options(
        joinedload(Asset.category),
        joinedload(Asset.current_department),
        joinedload(Asset.registered_by),
    )

    if not include_archived:
        q = q.filter(Asset.is_archived == False)  # noqa: E712

    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(Asset.current_department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(Asset.current_department_id == department_id)

    if unallocated_only:
        q = q.filter(Asset.current_department_id.is_(None))
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (Asset.asset_id.ilike(like))
            | (Asset.name.ilike(like))
            | (Asset.serial_number.ilike(like))
            | (Asset.manufacturer.ilike(like))
            | (Asset.model.ilike(like))
        )
    if category_id is not None:
        q = q.filter(Asset.category_id == category_id)
    if condition:
        q = q.filter(Asset.condition == condition)
    if status_filter:
        q = q.filter(Asset.status == status_filter)

    sort_map = {
        "asset_id": Asset.asset_id,
        "name": Asset.name,
        "purchase_value": Asset.purchase_value,
        "purchase_year": Asset.purchase_year,
        "purchase_date": Asset.purchase_date,
        "condition": Asset.condition,
        "status": Asset.status,
        "created_at": Asset.created_at,
    }
    col = sort_map.get(sort_by, Asset.created_at)
    q = q.order_by(col.asc() if sort_order.lower() == "asc" else col.desc())

    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    total_pages = max(1, math.ceil(total / page_size))

    return {
        "items": [serialize_asset(a, year) for a in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "reporting_year": year,
    }


@router.get("/{asset_db_id}")
def get_asset_detail(
    asset_db_id: int,
    reporting_year: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    asset = (
        db.query(Asset)
        .options(
            joinedload(Asset.category),
            joinedload(Asset.current_department),
            joinedload(Asset.registered_by),
        )
        .filter(Asset.id == asset_db_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    if (
        is_department_manager(current_user)
        and current_user.department_id
        and asset.current_department_id != current_user.department_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only view assets assigned to your department",
        )

    allocs = (
        db.query(AssetAllocation)
        .options(
            joinedload(AssetAllocation.asset).joinedload(Asset.category),
            joinedload(AssetAllocation.department),
            joinedload(AssetAllocation.allocated_by),
        )
        .filter(AssetAllocation.asset_id == asset.id)
        .order_by(AssetAllocation.created_at.desc())
        .all()
    )
    transfers = (
        db.query(AssetTransfer)
        .options(
            joinedload(AssetTransfer.asset),
            joinedload(AssetTransfer.from_department),
            joinedload(AssetTransfer.to_department),
            joinedload(AssetTransfer.transferred_by),
        )
        .filter(AssetTransfer.asset_id == asset.id)
        .order_by(AssetTransfer.created_at.desc())
        .all()
    )
    maintenance = (
        db.query(MaintenanceRecord)
        .options(
            joinedload(MaintenanceRecord.asset).joinedload(Asset.current_department),
            joinedload(MaintenanceRecord.recorded_by),
        )
        .filter(MaintenanceRecord.asset_id == asset.id)
        .order_by(MaintenanceRecord.maintenance_date.desc())
        .all()
    )
    disposal = (
        db.query(DisposalRecord)
        .options(
            joinedload(DisposalRecord.asset).joinedload(Asset.category),
            joinedload(DisposalRecord.approved_by),
            joinedload(DisposalRecord.recorded_by),
        )
        .filter(DisposalRecord.asset_id == asset.id)
        .first()
    )

    data = serialize_asset(asset, year)
    data["allocations"] = [serialize_allocation(a) for a in allocs]
    data["transfers"] = [serialize_transfer(t) for t in transfers]
    data["maintenance_records"] = [serialize_maintenance(m) for m in maintenance]
    data["disposal_record"] = serialize_disposal(disposal) if disposal else None
    data["depreciation_schedule"] = build_depreciation_schedule(asset)
    return data


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: AssetCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    if db.query(Asset).filter(Asset.asset_id == payload.asset_id).first():
        raise HTTPException(
            status_code=409,
            detail=f"An asset with ID '{payload.asset_id}' already exists",
        )

    cat = db.query(AssetCategory).filter(AssetCategory.id == payload.category_id).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Invalid asset category")

    dept = None
    if payload.department_id is not None:
        dept = db.query(Department).filter(Department.id == payload.department_id).first()
        if not dept:
            raise HTTPException(status_code=400, detail="Invalid department selected")

    purchase_year = payload.purchase_year or payload.purchase_date.year
    asset = Asset(
        asset_id=payload.asset_id,
        name=payload.name,
        category_id=payload.category_id,
        description=payload.description,
        purchase_value=payload.purchase_value,
        purchase_date=payload.purchase_date,
        purchase_year=purchase_year,
        condition=payload.condition,
        status="Allocated" if dept else "Available",
        current_department_id=dept.id if dept else None,
        serial_number=payload.serial_number,
        manufacturer=payload.manufacturer,
        model=payload.model,
        location=payload.location,
        registered_by_id=current_user.id,
        is_archived=False,
    )
    db.add(asset)
    db.flush()

    if dept:
        alloc = AssetAllocation(
            asset_id=asset.id,
            department_id=dept.id,
            allocated_by_id=current_user.id,
            allocation_date=payload.purchase_date,
            is_active=True,
            active_asset_id=asset.id,
            notes="Initial allocation upon asset registration",
        )
        db.add(alloc)

    log_audit(
        db,
        action="ASSET_REGISTERED",
        entity_type="Asset",
        entity_id=asset.asset_id,
        details=f"Registered '{asset.name}' ({asset.asset_id}) in category '{cat.name}' value={asset.purchase_value}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    asset = (
        db.query(Asset)
        .options(
            joinedload(Asset.category),
            joinedload(Asset.current_department),
            joinedload(Asset.registered_by),
        )
        .filter(Asset.id == asset.id)
        .first()
    )
    return serialize_asset(asset)


@router.put("/{asset_db_id}")
def update_asset(
    asset_db_id: int,
    payload: AssetUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    asset = db.query(Asset).filter(Asset.id == asset_db_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    if asset.status == "Disposed" and payload.status not in (None, "Disposed"):
        raise HTTPException(
            status_code=400,
            detail="Disposed assets cannot be reactivated; historical record must remain intact",
        )

    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data:
        if not db.query(AssetCategory).filter(AssetCategory.id == data["category_id"]).first():
            raise HTTPException(status_code=400, detail="Invalid asset category")
    if "purchase_date" in data and "purchase_year" not in data:
        data["purchase_year"] = data["purchase_date"].year

    changed_fields = []
    for k, v in data.items():
        if getattr(asset, k) != v:
            changed_fields.append(k)
            setattr(asset, k, v)

    log_audit(
        db,
        action="ASSET_UPDATED",
        entity_type="Asset",
        entity_id=asset.asset_id,
        details=f"Updated asset '{asset.asset_id}'; fields changed: {', '.join(changed_fields) or 'none'}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    asset = (
        db.query(Asset)
        .options(
            joinedload(Asset.category),
            joinedload(Asset.current_department),
            joinedload(Asset.registered_by),
        )
        .filter(Asset.id == asset.id)
        .first()
    )
    return serialize_asset(asset)


@router.patch("/{asset_db_id}/archive", response_model=MessageResponse)
def archive_asset(
    asset_db_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    asset = db.query(Asset).filter(Asset.id == asset_db_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    asset.is_archived = True
    if asset.status not in ("Disposed", "Retired"):
        asset.status = "Retired"

    # Release any active allocation while preserving history
    active_alloc = (
        db.query(AssetAllocation)
        .filter(AssetAllocation.asset_id == asset.id, AssetAllocation.is_active == True)  # noqa: E712
        .first()
    )
    if active_alloc:
        active_alloc.is_active = False
        active_alloc.active_asset_id = None
        active_alloc.released_date = date.today()
    asset.current_department_id = None

    log_audit(
        db,
        action="ASSET_ARCHIVED",
        entity_type="Asset",
        entity_id=asset.asset_id,
        details=f"Archived/retired asset '{asset.name}' ({asset.asset_id}) preserving history",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message=f"Asset '{asset.asset_id}' archived successfully")


@router.get("/{asset_db_id}/depreciation")
def get_asset_depreciation_info(
    asset_db_id: int,
    reporting_year: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    asset = (
        db.query(Asset)
        .options(joinedload(Asset.category))
        .filter(Asset.id == asset_db_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {
        "asset_id": asset.asset_id,
        "name": asset.name,
        "current": calculate_asset_depreciation(asset, reporting_year),
        "schedule": build_depreciation_schedule(asset),
    }
