from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password
from app.database import get_db
from app.dependencies.auth import (
    ROLE_SUPER_ADMIN,
    get_client_ip,
    require_roles,
)
from app.models.entities import Department, Role, User
from app.schemas.schemas import (
    AdminResetPasswordRequest,
    MessageResponse,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=List[UserOut])
def list_users(
    search: Optional[str] = Query(default=None),
    role_id: Optional[int] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    q = db.query(User).options(joinedload(User.role), joinedload(User.department))
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (User.username.ilike(like))
            | (User.full_name.ilike(like))
            | (User.email.ilike(like))
        )
    if role_id is not None:
        q = q.filter(User.role_id == role_id)
    if is_active is not None:
        q = q.filter(User.is_active == is_active)
    return q.order_by(User.created_at.desc()).all()


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email address already exists")

    role = db.query(Role).filter(Role.id == payload.role_id).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role selected")

    if payload.department_id is not None:
        dept = db.query(Department).filter(Department.id == payload.department_id).first()
        if not dept:
            raise HTTPException(status_code=400, detail="Invalid department selected")

    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role_id=payload.role_id,
        department_id=payload.department_id,
        phone=payload.phone,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()
    log_audit(
        db,
        action="USER_CREATED",
        entity_type="User",
        entity_id=user.id,
        details=f"Created user '{user.username}' with role '{role.name}'",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.id == user.id)
        .first()
    )


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.email and payload.email != user.email:
        if (
            db.query(User)
            .filter(User.email == payload.email, User.id != user_id)
            .first()
        ):
            raise HTTPException(status_code=409, detail="Email address already exists")
        user.email = payload.email

    if payload.role_id is not None:
        if not db.query(Role).filter(Role.id == payload.role_id).first():
            raise HTTPException(status_code=400, detail="Invalid role selected")
        user.role_id = payload.role_id

    if "department_id" in payload.model_fields_set:
        if payload.department_id is not None and not (
            db.query(Department).filter(Department.id == payload.department_id).first()
        ):
            raise HTTPException(status_code=400, detail="Invalid department selected")
        user.department_id = payload.department_id

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(
                status_code=400, detail="You cannot deactivate your own account"
            )
        user.is_active = payload.is_active

    log_audit(
        db,
        action="USER_UPDATED",
        entity_type="User",
        entity_id=user.id,
        details=f"Updated user '{user.username}' (active={user.is_active})",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.id == user.id)
        .first()
    )


@router.post("/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: int,
    payload: AdminResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = True
    log_audit(
        db,
        action="USER_PASSWORD_RESET",
        entity_type="User",
        entity_id=user.id,
        details=f"Administrator reset password for user '{user.username}'",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Password reset successfully")


@router.patch("/{user_id}/toggle-active", response_model=UserOut)
def toggle_user_active(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(
            status_code=400, detail="You cannot deactivate your own account"
        )
    user.is_active = not user.is_active
    status_label = "activated" if user.is_active else "deactivated"
    log_audit(
        db,
        action="USER_STATUS_CHANGED",
        entity_type="User",
        entity_id=user.id,
        details=f"User '{user.username}' {status_label}",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.id == user.id)
        .first()
    )
