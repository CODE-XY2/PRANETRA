"""Patient feedback submission and facility feedback retrieval (/api/feedback)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import record_audit_log
from backend.core.deps import get_client_ip, get_current_user, require_roles
from backend.database import get_db
from backend.models import Facility, Feedback, PatientProfile, User
from backend.schemas.platform import FeedbackCreate
from backend.services.medigrid import classify_feedback_themes

router = APIRouter(prefix="/api/feedback", tags=["Feedback"])


@router.get("")
def list_feedback(
    facility_id: Optional[uuid.UUID] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Feedback).options(joinedload(Feedback.facility))
    if facility_id:
        stmt = stmt.where(Feedback.facility_id == facility_id)
    elif current_user.role == "hospital" and current_user.facility_id:
        stmt = stmt.where(Feedback.facility_id == current_user.facility_id)

    rows = db.scalars(stmt.order_by(Feedback.created_at.desc()).limit(50)).all()
    return {
        "feedback": [
            {
                "id": str(r.id),
                "facility_id": str(r.facility_id),
                "facility_name": r.facility.name if r.facility else "Facility",
                "rating": r.rating,
                "category": r.category,
                "comment": r.comment,
                "detected_themes": r.detected_themes_json,
                "is_synthetic": r.is_synthetic,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    request: Request,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    fac = db.get(Facility, payload.facility_id)
    if not fac:
        raise HTTPException(status_code=404, detail="Selected facility not found.")

    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    themes = classify_feedback_themes(payload.comment, payload.category)

    fb = Feedback(
        patient_id=profile.id if profile else None,
        facility_id=fac.id,
        rating=payload.rating,
        category=payload.category,
        comment=payload.comment.strip(),
        detected_themes_json=themes,
        is_synthetic=False,
    )
    db.add(fb)
    db.flush()

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="FEEDBACK_SUBMITTED",
        resource_type="feedback",
        resource_id=str(fb.id),
        details={"facility_id": str(fac.id), "rating": payload.rating, "themes": themes},
        ip_address=get_client_ip(request),
    )
    db.commit()

    return {
        "message": "Feedback recorded in PostgreSQL and queued for MediGrid insights.",
        "feedback": {
            "id": str(fb.id),
            "facility_name": fac.name,
            "rating": fb.rating,
            "category": fb.category,
            "detected_themes": themes,
            "created_at": fb.created_at.isoformat(),
        },
    }
