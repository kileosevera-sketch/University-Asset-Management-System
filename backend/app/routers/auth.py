from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.dependencies.auth import get_client_ip, get_current_user
from app.models.entities import User
from app.schemas.schemas import (
    LoginRequest,
    MessageResponse,
    PasswordChangeRequest,
    ProfileUpdate,
    TokenResponse,
    UserOut,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    username = payload.username.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter((User.username == username) | (User.email == username))
        .first()
    )

    if not user or not verify_password(payload.password, user.password_hash):
        log_audit(
            db,
            action="LOGIN_FAILED",
            entity_type="User",
            entity_id=username,
            details=f"Failed login attempt for identifier '{username}'",
            username=username,
            ip_address=get_client_ip(request),
            commit=True,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact the administrator.",
        )

    user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
    log_audit(
        db,
        action="LOGIN_SUCCESS",
        entity_type="User",
        entity_id=user.id,
        details=f"User '{user.username}' logged in successfully",
        user=user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.id,
        extra_claims={
            "username": user.username,
            "role": user.role.name if user.role else None,
        },
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user,
    )


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.email and payload.email != current_user.email:
        exists = (
            db.query(User)
            .filter(User.email == payload.email, User.id != current_user.id)
            .first()
        )
        if exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address is already in use",
            )
        current_user.email = payload.email

    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.phone is not None:
        current_user.phone = payload.phone

    log_audit(
        db,
        action="PROFILE_UPDATED",
        entity_type="User",
        entity_id=current_user.id,
        details=f"User '{current_user.username}' updated profile information",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    current_user.password_hash = hash_password(payload.new_password)
    current_user.must_change_password = False
    log_audit(
        db,
        action="PASSWORD_CHANGED",
        entity_type="User",
        entity_id=current_user.id,
        details=f"User '{current_user.username}' changed their password",
        user=current_user,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Password updated successfully")


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    log_audit(
        db,
        action="LOGOUT",
        entity_type="User",
        entity_id=current_user.id,
        details=f"User '{current_user.username}' logged out",
        user=current_user,
        ip_address=get_client_ip(request),
        commit=True,
    )
    return MessageResponse(message="Logged out successfully")
