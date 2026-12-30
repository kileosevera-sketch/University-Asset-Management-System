from datetime import date
from decimal import Decimal
from typing import Optional

from app.models.entities import (
    Asset,
    AssetAllocation,
    AssetTransfer,
    DisposalRecord,
    MaintenanceRecord,
)
from app.services.depreciation_service import calculate_asset_depreciation


def serialize_asset(asset: Asset, reporting_year: Optional[int] = None) -> dict:
    yr = reporting_year or date.today().year
    dep = calculate_asset_depreciation(asset, yr)
    return {
        "id": asset.id,
        "asset_id": asset.asset_id,
        "name": asset.name,
        "category_id": asset.category_id,
        "category": asset.category,
        "description": asset.description,
        "purchase_value": asset.purchase_value,
        "purchase_date": asset.purchase_date,
        "purchase_year": asset.purchase_year,
        "condition": asset.condition,
        "status": asset.status,
        "current_department_id": asset.current_department_id,
        "current_department": asset.current_department,
        "serial_number": asset.serial_number,
        "manufacturer": asset.manufacturer,
        "model": asset.model,
        "location": asset.location,
        "registered_by_id": asset.registered_by_id,
        "registered_by": asset.registered_by,
        "is_archived": asset.is_archived,
        "depreciation": dep,
        "created_at": asset.created_at,
        "updated_at": asset.updated_at,
    }


def serialize_allocation(alloc: AssetAllocation) -> dict:
    return {
        "id": alloc.id,
        "asset_id": alloc.asset_id,
        "asset_code": alloc.asset.asset_id if alloc.asset else None,
        "asset_name": alloc.asset.name if alloc.asset else None,
        "category_name": (
            alloc.asset.category.name
            if alloc.asset and alloc.asset.category
            else None
        ),
        "department_id": alloc.department_id,
        "department": alloc.department,
        "allocated_by": alloc.allocated_by,
        "allocation_date": alloc.allocation_date,
        "released_date": alloc.released_date,
        "is_active": alloc.is_active,
        "notes": alloc.notes,
        "created_at": alloc.created_at,
    }


def serialize_transfer(tr: AssetTransfer) -> dict:
    return {
        "id": tr.id,
        "asset_id": tr.asset_id,
        "asset_code": tr.asset.asset_id if tr.asset else None,
        "asset_name": tr.asset.name if tr.asset else None,
        "from_department_id": tr.from_department_id,
        "from_department": tr.from_department,
        "to_department_id": tr.to_department_id,
        "to_department": tr.to_department,
        "transferred_by": tr.transferred_by,
        "transfer_date": tr.transfer_date,
        "status": tr.status,
        "notes": tr.notes,
        "created_at": tr.created_at,
    }


def serialize_maintenance(rec: MaintenanceRecord) -> dict:
    dept_name = (
        rec.asset.current_department.name
        if rec.asset and rec.asset.current_department
        else "Unallocated"
    )
    return {
        "id": rec.id,
        "asset_id": rec.asset_id,
        "asset_code": rec.asset.asset_id if rec.asset else None,
        "asset_name": rec.asset.name if rec.asset else None,
        "department_name": dept_name,
        "maintenance_type": rec.maintenance_type,
        "description": rec.description,
        "maintenance_date": rec.maintenance_date,
        "completion_date": rec.completion_date,
        "cost": rec.cost,
        "performed_by": rec.performed_by,
        "status": rec.status,
        "recorded_by": rec.recorded_by,
        "notes": rec.notes,
        "created_at": rec.created_at,
        "updated_at": rec.updated_at,
    }


def serialize_disposal(rec: DisposalRecord) -> dict:
    return {
        "id": rec.id,
        "asset_id": rec.asset_id,
        "asset_code": rec.asset.asset_id if rec.asset else None,
        "asset_name": rec.asset.name if rec.asset else None,
        "category_name": (
            rec.asset.category.name if rec.asset and rec.asset.category else None
        ),
        "purchase_value": (
            rec.asset.purchase_value if rec.asset else Decimal("0.00")
        ),
        "disposal_date": rec.disposal_date,
        "disposal_reason": rec.disposal_reason,
        "disposal_method": rec.disposal_method,
        "disposal_value": rec.disposal_value,
        "approved_by": rec.approved_by,
        "recorded_by": rec.recorded_by,
        "notes": rec.notes,
        "created_at": rec.created_at,
    }
