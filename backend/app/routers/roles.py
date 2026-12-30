from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.entities import Role, User
from app.schemas.schemas import RoleOut

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("/", response_model=List[RoleOut])
def list_roles(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(Role).order_by(Role.id.asc()).all()
