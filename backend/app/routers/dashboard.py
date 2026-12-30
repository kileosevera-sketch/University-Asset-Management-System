from datetime import date
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user, is_department_manager
from app.models.entities import Asset, AuditLog, Department, MaintenanceRecord, User
from app.services.depreciation_service import calculate_asset_depreciation, round_money
from app.utils.formatters import serialize_asset

router = APIRouter(prefix="/dashboard", tags=["Dashboard Analytics"])


@router.get("/summary")
def get_dashboard_summary(
    reporting_year: Optional[int] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    q = db.query(Asset).options(
        joinedload(Asset.category),
        joinedload(Asset.current_department),
        joinedload(Asset.registered_by),
    )
    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(Asset.current_department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(Asset.current_department_id == department_id)

    all_assets = q.order_by(Asset.created_at.desc()).all()

    total_registered = len(all_assets)
    allocated_count = 0
    unallocated_count = 0
    maintenance_count = 0
    retired_disposed_count = 0

    total_purchase_value = Decimal("0.00")
    total_book_value = Decimal("0.00")
    total_accum_dep = Decimal("0.00")
    total_annual_dep = Decimal("0.00")

    by_category = {}
    by_department = {}
    by_condition = {}
    by_status = {}
    by_year = {}

    for a in all_assets:
        is_retired_or_disposed = a.status in ("Retired", "Disposed") or a.is_archived
        if is_retired_or_disposed:
            retired_disposed_count += 1
        elif a.status == "Under Maintenance":
            maintenance_count += 1

        if not is_retired_or_disposed:
            if a.current_department_id is not None:
                allocated_count += 1
            else:
                unallocated_count += 1

            pv = Decimal(str(a.purchase_value))
            dep = calculate_asset_depreciation(a, year)
            total_purchase_value += pv
            total_annual_dep += dep["annual_depreciation"]
            total_accum_dep += dep["accumulated_depreciation"]
            total_book_value += dep["book_value"]

            cname = a.category.name if a.category else "Uncategorized"
            if cname not in by_category:
                by_category[cname] = {
                    "name": cname,
                    "count": 0,
                    "purchase_value": 0.0,
                    "annual_depreciation": 0.0,
                    "accumulated_depreciation": 0.0,
                    "book_value": 0.0,
                    "rate_percent": dep["annual_rate_percent"],
                }
            by_category[cname]["count"] += 1
            by_category[cname]["purchase_value"] += float(pv)
            by_category[cname]["annual_depreciation"] += float(dep["annual_depreciation"])
            by_category[cname]["accumulated_depreciation"] += float(
                dep["accumulated_depreciation"]
            )
            by_category[cname]["book_value"] += float(dep["book_value"])

            dname = a.current_department.name if a.current_department else "Unallocated"
            if dname not in by_department:
                by_department[dname] = {
                    "name": dname,
                    "count": 0,
                    "purchase_value": 0.0,
                    "book_value": 0.0,
                }
            by_department[dname]["count"] += 1
            by_department[dname]["purchase_value"] += float(pv)
            by_department[dname]["book_value"] += float(dep["book_value"])

            by_condition[a.condition] = by_condition.get(a.condition, 0) + 1

            yr_key = str(a.purchase_year)
            if yr_key not in by_year:
                by_year[yr_key] = {"year": yr_key, "count": 0, "purchase_value": 0.0}
            by_year[yr_key]["count"] += 1
            by_year[yr_key]["purchase_value"] += float(pv)

        by_status[a.status] = by_status.get(a.status, 0) + 1

    allocation_status = [
        {"name": "Allocated", "value": allocated_count},
        {"name": "Unallocated", "value": unallocated_count},
        {"name": "Under Maintenance", "value": maintenance_count},
        {"name": "Retired / Disposed", "value": retired_disposed_count},
    ]

    recent_assets = [serialize_asset(a, year) for a in all_assets[:6]]

    recent_activities = (
        db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(8).all()
    )

    dept_count = db.query(Department).count()
    pending_maintenance = (
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.status.in_(["Pending", "In Progress"]))
        .count()
    )

    return {
        "reporting_year": year,
        "kpis": {
            "total_registered_assets": total_registered,
            "total_purchase_value": float(round_money(total_purchase_value)),
            "total_current_book_value": float(round_money(total_book_value)),
            "total_accumulated_depreciation": float(round_money(total_accum_dep)),
            "total_annual_depreciation": float(round_money(total_annual_dep)),
            "allocated_assets": allocated_count,
            "unallocated_assets": unallocated_count,
            "assets_under_maintenance": maintenance_count,
            "retired_or_disposed_assets": retired_disposed_count,
            "total_departments": dept_count,
            "open_maintenance_records": pending_maintenance,
        },
        "charts": {
            "assets_by_category": list(by_category.values()),
            "assets_by_department": sorted(
                by_department.values(), key=lambda x: x["count"], reverse=True
            ),
            "condition_distribution": [
                {"name": k, "value": v} for k, v in by_condition.items()
            ],
            "allocation_status": allocation_status,
            "status_distribution": [
                {"name": k, "value": v} for k, v in by_status.items()
            ],
            "purchase_trends": sorted(by_year.values(), key=lambda x: x["year"]),
            "depreciation_by_category": list(by_category.values()),
            "department_asset_values": sorted(
                by_department.values(), key=lambda x: x["purchase_value"], reverse=True
            ),
        },
        "recent_assets": recent_assets,
        "recent_activities": [
            {
                "id": log.id,
                "username": log.username or "system",
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "details": log.details,
                "created_at": log.created_at,
            }
            for log in recent_activities
        ],
    }
