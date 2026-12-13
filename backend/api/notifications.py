"""Role- and facility-scoped notifications (/api/notifications)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.database import get_db
from backend.models import Notification, User

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Notification).where(Notification.target_role == current_user.role)
    if current_user.role in ("patient", "admin"):
        stmt = stmt.where(Notification.user_id == current_user.id)
    elif current_user.facility_id:
        stmt = stmt.where(Notification.facility_id == current_user.facility_id)

    rows = db.scalars(stmt.order_by(Notification.created_at.desc()).limit(30)).all()
    return {
        "unread_count": sum(1 for r in rows if not r.is_read),
        "notifications": [
            {
                "id": str(n.id),
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ],
    }


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.get(Notification, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if notif.user_id and notif.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    if notif.facility_id and notif.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    notif.is_read = True
    db.commit()
    return {"message": "Notification marked read."}
