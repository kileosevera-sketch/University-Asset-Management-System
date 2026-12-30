from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies.auth import get_current_user, is_department_manager
from app.models.entities import Asset, AssetAllocation, AssetTransfer, AuditLog, DisposalRecord, MaintenanceRecord, User
from app.services.export_service import generate_csv_bytes, generate_excel_bytes, generate_pdf_bytes

router = APIRouter(prefix="/reports", tags=["Reports"])


def _response(content: bytes, media_type: str, filename: str) -> Response:
    return Response(content=content, media_type=media_type, headers={"Content-Disposition": f"attachment; filename={filename}"})


@router.get("/inventory/{format}")
def inventory_report(
    format: str,
    reporting_year: Optional[int] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    year = reporting_year or date.today().year
    q = db.query(Asset).options(joinedload(Asset.category), joinedload(Asset.current_department))
    if is_department_manager(current_user) and current_user.department_id:
        q = q.filter(Asset.current_department_id == current_user.department_id)
    elif department_id is not None:
        q = q.filter(Asset.current_department_id == department_id)
    if category_id is not None:
        q = q.filter(Asset.category_id == category_id)
    assets = q.order_by(Asset.asset_id.asc()).all()
    headers = ["Asset ID", "Name", "Category", "Department", "Purchase Value", "Condition", "Status", "Book Value"]
    rows = []
    for asset in assets:
        rate = asset.category.annual_depreciation_rate if asset.category else Decimal("0")
        elapsed = max(0, year - asset.purchase_year)
        accum = min(asset.purchase_value, asset.purchase_value * rate * elapsed)
        book = asset.purchase_value - accum
        rows.append([asset.asset_id, asset.name, asset.category.name if asset.category else "", asset.current_department.name if asset.current_department else "Unallocated", str(asset.purchase_value), asset.condition, asset.status, str(book)])
    total_purchase = sum((a.purchase_value for a in assets), Decimal("0"))
    totals = ["", "", "", "TOTAL", str(total_purchase), "", "", ""]
    title = "Complete Asset Inventory Report"
    if format == "csv":
        return _response(generate_csv_bytes(title, headers, rows, f"Total purchase value: {total_purchase}"), "text/csv", "asset_inventory.csv")
    if format == "xlsx":
        return _response(generate_excel_bytes(title, headers, rows, totals), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "asset_inventory.xlsx")
    if format == "pdf":
        return _response(generate_pdf_bytes(title, headers, rows, f"Reporting year: {year}", totals), "application/pdf", "asset_inventory.pdf")
    from fastapi import HTTPException
    raise HTTPException(status_code=400, detail="Format must be csv, xlsx or pdf")
