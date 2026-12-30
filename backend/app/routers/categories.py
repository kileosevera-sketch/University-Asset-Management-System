from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import (
    ROLE_SUPER_ADMIN,
    get_client_ip,
    get_current_user,
    require_roles,
)
from app.models.entities import AssetCategory, User
from app.schemas.schemas import CategoryCreate, CategoryOut
from app.services.audit_service import log_audit

router = APIRouter(prefix="/categories", tags=["Asset Categories"])


@router.get("/", response_model=List[CategoryOut])
def list_categories(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(AssetCategory).order_by(AssetCategory.name.asc()).all()


@router.post("/", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    code = payload.code.strip().upper()
    if (
        db.query(AssetCategory)
        .filter((AssetCategory.code == code) | (AssetCategory.name == payload.name))
        .first()
    ):
        raise HTTPException(
            status_code=409, detail="Category code or name already exists"
        )
    cat = AssetCategory(
        code=code,
        name=payload.name,
        description=payload.description,
        annual_depreciation_rate=payload.annual_depreciation_rate,
        useful_life_years=payload.useful_life_years,
    )
    db.add(cat)
    db.flush()
    log_audit(
        db,
        action="CATEGORY_CREATED",
        entity_type="AssetCategory",
        entity_id=cat.id,
        details=f"Created category '{cat.name}' ({cat.code}) rate={cat.annual_depreciation_rate}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(cat)
    return cat
