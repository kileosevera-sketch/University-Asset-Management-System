from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import ROLE_SUPER_ADMIN, get_current_user, require_roles
from app.models.entities import AuditLog, User

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("/")
def list_audit_logs(
    action: Optional[str] = Query(default=None),
    entity_type: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_SUPER_ADMIN])),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    if entity_type:
        q = q.filter(AuditLog.entity_type == entity_type)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (AuditLog.username.ilike(term))
            | (AuditLog.action.ilike(term))
            | (AuditLog.details.ilike(term))
        )
    total = q.count()
    rows = (
        q.order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": row.id,
                "user_id": row.user_id,
                "username": row.username,
                "action": row.action,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "details": row.details,
                "ip_address": row.ip_address,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }
