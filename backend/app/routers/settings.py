from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import ROLE_SUPER_ADMIN, get_current_user, require_roles
from app.models.entities import SystemSetting, User

router = APIRouter(prefix="/settings", tags=["System Settings"])


class SettingUpdate(BaseModel):
    setting_value: str = Field(..., max_length=10000)


@router.get("/")
def list_settings(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.setting_key.asc()).all()
    return [
        {
            "id": row.id,
            "setting_key": row.setting_key,
            "setting_value": row.setting_value,
            "description": row.description,
            "updated_at": row.updated_at,
        }
        for row in rows
    ]


@router.put("/{setting_key}")
def update_setting(
    setting_key: str,
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    row = db.query(SystemSetting).filter(SystemSetting.setting_key == setting_key).first()
    if not row:
        raise HTTPException(status_code=404, detail="Setting not found")
    row.setting_value = payload.setting_value
    row.updated_by_id = current_user.id
    db.commit()
    db.refresh(row)
    return {
        "setting_key": row.setting_key,
        "setting_value": row.setting_value,
        "description": row.description,
        "updated_at": row.updated_at,
    }
