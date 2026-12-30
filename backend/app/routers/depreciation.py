from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import (
    ROLE_ASSET_MANAGER,
    ROLE_SUPER_ADMIN,
    get_current_user,
    is_department_manager,
    require_roles,
)
from app.models.entities import Asset, User
from app.services.depreciation_service import (
    calculate_asset_depreciation,
    round_money,
    snapshot_depreciation_records,
)

router = APIRouter(prefix="/depreciation", tags=["Depreciation"])


@router.get("/report")
def get_depreciation_report(
    reporting_year: Optional[int] = Query(default=None, ge=1900, le=2100),
    department_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    include_disposed: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    q = db.query(Asset).options(
        joinedload(Asset.category), joinedload(Asset.current_department)
    )
    if not include_disposed:
        q = q.filter(Asset.status != "Disposed")

    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(Asset.current_department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(Asset.current_department_id == department_id)

    if category_id is not None:
        q = q.filter(Asset.category_id == category_id)

    assets = q.order_by(Asset.asset_id.asc()).all()

    rows = []
    total_pv = Decimal("0.00")
    total_annual = Decimal("0.00")
    total_accum = Decimal("0.00")
    total_book = Decimal("0.00")

    cat_map = {}
    dept_map = {}

    for a in assets:
        calc = calculate_asset_depreciation(a, year)
        pv = Decimal(str(a.purchase_value))
        cname = a.category.name if a.category else "Uncategorized"
        dname = a.current_department.name if a.current_department else "Unallocated"

        rows.append(
            {
                "asset_db_id": a.id,
                "asset_id": a.asset_id,
                "asset_name": a.name,
                "category_id": a.category_id,
                "category_name": cname,
                "department_id": a.current_department_id,
                "department_name": dname,
                "purchase_year": a.purchase_year,
                "purchase_value": round_money(pv),
                "reporting_year": year,
                "annual_rate": calc["annual_rate"],
                "annual_rate_percent": calc["annual_rate_percent"],
                "years_elapsed": calc["years_elapsed"],
                "annual_depreciation": calc["annual_depreciation"],
                "accumulated_depreciation": calc["accumulated_depreciation"],
                "book_value": calc["book_value"],
                "is_fully_depreciated": calc["is_fully_depreciated"],
                "status": a.status,
            }
        )

        total_pv += pv
        total_annual += calc["annual_depreciation"]
        total_accum += calc["accumulated_depreciation"]
        total_book += calc["book_value"]

        if cname not in cat_map:
            cat_map[cname] = {
                "category": cname,
                "rate_percent": calc["annual_rate_percent"],
                "count": 0,
                "purchase_value": 0.0,
                "annual_depreciation": 0.0,
                "accumulated_depreciation": 0.0,
                "book_value": 0.0,
            }
        cat_map[cname]["count"] += 1
        cat_map[cname]["purchase_value"] += float(pv)
        cat_map[cname]["annual_depreciation"] += float(calc["annual_depreciation"])
        cat_map[cname]["accumulated_depreciation"] += float(
            calc["accumulated_depreciation"]
        )
        cat_map[cname]["book_value"] += float(calc["book_value"])

        if dname not in dept_map:
            dept_map[dname] = {
                "department": dname,
                "count": 0,
                "purchase_value": 0.0,
                "annual_depreciation": 0.0,
                "accumulated_depreciation": 0.0,
                "book_value": 0.0,
            }
        dept_map[dname]["count"] += 1
        dept_map[dname]["purchase_value"] += float(pv)
        dept_map[dname]["annual_depreciation"] += float(calc["annual_depreciation"])
        dept_map[dname]["accumulated_depreciation"] += float(
            calc["accumulated_depreciation"]
        )
        dept_map[dname]["book_value"] += float(calc["book_value"])

    return {
        "reporting_year": year,
        "total_assets": len(rows),
        "total_purchase_value": round_money(total_pv),
        "total_annual_depreciation": round_money(total_annual),
        "total_accumulated_depreciation": round_money(total_accum),
        "total_book_value": round_money(total_book),
        "rows": rows,
        "by_category": list(cat_map.values()),
        "by_department": sorted(
            dept_map.values(), key=lambda x: x["purchase_value"], reverse=True
        ),
    }


@router.post("/snapshot")
def save_depreciation_snapshot(
    reporting_year: Optional[int] = Query(default=None, ge=1900, le=2100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_SUPER_ADMIN, ROLE_ASSET_MANAGER])),
):
    year = reporting_year or date.today().year
    assets = (
        db.query(Asset)
        .options(joinedload(Asset.category))
        .filter(Asset.status != "Disposed")
        .all()
    )
    count = snapshot_depreciation_records(db, assets, year)
    return {
        "message": f"Saved depreciation snapshot for {count} assets for year {year}",
        "reporting_year": year,
        "count": count,
    }
