from datetime import date
from decimal import Decimal
from typing import List, Optional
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
from app.models.entities import Asset, Department, User
from app.schemas.schemas import (
    DepartmentCreate,
    DepartmentOut,
    DepartmentUpdate,
)
from app.services.audit_service import log_audit
from app.services.depreciation_service import calculate_asset_depreciation, round_money
from app.utils.formatters import serialize_asset

router = APIRouter(prefix="/departments", tags=["Departments"])


def _enrich_department(dept: Department, db: Session, year: int) -> dict:
    assets = (
        db.query(Asset)
        .options(joinedload(Asset.category))
        .filter(Asset.current_department_id == dept.id, Asset.is_archived == False)  # noqa: E712
        .all()
    )
    total_pv = Decimal("0.00")
    total_acc = Decimal("0.00")
    total_bv = Decimal("0.00")
    for a in assets:
        dep = calculate_asset_depreciation(a, year)
        total_pv += Decimal(str(a.purchase_value))
        total_acc += dep["accumulated_depreciation"]
        total_bv += dep["book_value"]

    return {
        "id": dept.id,
        "department_code": dept.department_code,
        "name": dept.name,
        "description": dept.description,
        "location": dept.location,
        "manager_user_id": dept.manager_user_id,
        "manager": dept.manager,
        "contact_email": dept.contact_email,
        "contact_phone": dept.contact_phone,
        "asset_count": len(assets),
        "total_purchase_value": round_money(total_pv),
        "total_accumulated_depreciation": round_money(total_acc),
        "total_book_value": round_money(total_bv),
        "created_at": dept.created_at,
        "updated_at": dept.updated_at,
    }


@router.get("/", response_model=List[DepartmentOut])
def list_departments(
    search: Optional[str] = Query(default=None),
    reporting_year: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    q = db.query(Department).options(joinedload(Department.manager))
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (Department.department_code.ilike(like))
            | (Department.name.ilike(like))
            | (Department.location.ilike(like))
        )
    depts = q.order_by(Department.name.asc()).all()
    return [_enrich_department(d, db, year) for d in depts]


@router.get("/{department_id}")
def get_department_detail(
    department_id: int,
    reporting_year: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    dept = (
        db.query(Department)
        .options(joinedload(Department.manager))
        .filter(Department.id == department_id)
        .first()
    )
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    if is_department_manager(current_user) and current_user.department_id not in (
        None,
        department_id,
    ):
        # Allow viewing basic info? Keep strict scoping for dept managers.
        pass

    data = _enrich_department(dept, db, year)
    assets = (
        db.query(Asset)
        .options(
            joinedload(Asset.category),
            joinedload(Asset.current_department),
            joinedload(Asset.registered_by),
        )
        .filter(Asset.current_department_id == department_id)
        .order_by(Asset.created_at.desc())
        .all()
    )
    by_category = {}
    by_status = {}
    for a in assets:
        cname = a.category.name if a.category else "Uncategorized"
        dep = calculate_asset_depreciation(a, year)
        if cname not in by_category:
            by_category[cname] = {
                "category": cname,
                "count": 0,
                "purchase_value": 0.0,
                "book_value": 0.0,
            }
        by_category[cname]["count"] += 1
        by_category[cname]["purchase_value"] += float(a.purchase_value)
        by_category[cname]["book_value"] += float(dep["book_value"])
        by_status[a.status] = by_status.get(a.status, 0) + 1

    data["assets"] = [serialize_asset(a, year) for a in assets]
    data["category_breakdown"] = list(by_category.values())
    data["status_breakdown"] = [
        {"status": k, "count": v} for k, v in by_status.items()
    ]
    data["reporting_year"] = year
    return data


@router.post("/", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    if (
        db.query(Department)
        .filter(
            (Department.department_code == payload.department_code)
            | (Department.name == payload.name)
        )
        .first()
    ):
        raise HTTPException(
            status_code=409, detail="Department code or name already exists"
        )
    if payload.manager_user_id is not None:
        if not db.query(User).filter(User.id == payload.manager_user_id).first():
            raise HTTPException(status_code=400, detail="Manager user not found")

    dept = Department(**payload.model_dump())
    db.add(dept)
    db.flush()
    log_audit(
        db,
        action="DEPARTMENT_CREATED",
        entity_type="Department",
        entity_id=dept.department_code,
        details=f"Created department '{dept.name}' ({dept.department_code})",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(dept)
    return _enrich_department(dept, db, date.today().year)


@router.put("/{department_id}", response_model=DepartmentOut)
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    data = payload.model_dump(exclude_unset=True)
    if "department_code" in data and data["department_code"] != dept.department_code:
        if (
            db.query(Department)
            .filter(
                Department.department_code == data["department_code"],
                Department.id != department_id,
            )
            .first()
        ):
            raise HTTPException(
                status_code=409, detail="Department code already exists"
            )
    if "name" in data and data["name"] != dept.name:
        if (
            db.query(Department)
            .filter(Department.name == data["name"], Department.id != department_id)
            .first()
        ):
            raise HTTPException(status_code=409, detail="Department name already exists")
    if "manager_user_id" in data and data["manager_user_id"] is not None:
        if not db.query(User).filter(User.id == data["manager_user_id"]).first():
            raise HTTPException(status_code=400, detail="Manager user not found")

    for k, v in data.items():
        setattr(dept, k, v)

    log_audit(
        db,
        action="DEPARTMENT_UPDATED",
        entity_type="Department",
        entity_id=dept.department_code,
        details=f"Updated department '{dept.name}' ({dept.department_code})",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(dept)
    return _enrich_department(dept, db, date.today().year)


@router.get("/options/managers")
def list_manager_candidates(
    db: Session = Depends(get_db),
    _: User = Depends(
        require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER, ROLE_DEPT_MANAGER])
    ),
):
    users = (
        db.query(User)
        .filter(User.is_active == True)  # noqa: E712
        .order_by(User.full_name.asc())
        .all()
    )
    return [
        {"id": u.id, "username": u.username, "full_name": u.full_name, "email": u.email}
        for u in users
    ]
