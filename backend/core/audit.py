"""Audit logging and notification helpers."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy.orm import Session

from backend.models.intelligence import AuditLog, Notification


def record_audit_log(
    db: Session,
    *,
    actor_user_id: Optional[uuid.UUID],
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


def create_notification(
    db: Session,
    *,
    target_role: str,
    title: str,
    message: str,
    category: str = "coordination",
    user_id: Optional[uuid.UUID] = None,
    facility_id: Optional[uuid.UUID] = None,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[uuid.UUID] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        facility_id=facility_id,
        target_role=target_role,
        title=title,
        message=message,
        category=category,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
    )
    db.add(notif)
    return notif
