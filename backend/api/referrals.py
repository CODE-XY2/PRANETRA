"""Inter-hospital referral coordination (/api/referrals)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import create_notification, record_audit_log
from backend.core.deps import get_client_ip, get_current_user, require_roles
from backend.core.security import generate_code
from backend.database import get_db
from backend.models import Facility, PatientProfile, Referral, User
from backend.schemas.platform import ReferralCreate, ReferralStatusUpdate

router = APIRouter(prefix="/api/referrals", tags=["Referrals"])


def _serialize_referral(ref: Referral) -> dict:
    return {
        "id": str(ref.id),
        "referral_code": ref.referral_code,
        "from_facility_id": str(ref.from_facility_id),
        "from_facility_name": ref.from_facility.name if ref.from_facility else "Origin Hospital",
        "to_facility_id": str(ref.to_facility_id),
        "to_facility_name": ref.to_facility.name if ref.to_facility else "Receiving Hospital",
        "patient_id": str(ref.patient_id) if ref.patient_id else None,
        "patient_reference_label": ref.patient_reference_label,
        "reason": ref.reason,
        "department_needed": ref.department_needed,
        "urgency_label": ref.urgency_label,
        "status": ref.status,
        "receiving_notes": ref.receiving_notes,
        "created_at": ref.created_at.isoformat(),
        "updated_at": ref.updated_at.isoformat(),
    }


@router.get("")
def list_referrals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Referral).options(joinedload(Referral.from_facility), joinedload(Referral.to_facility))
    if current_user.role == "patient":
        profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
        if not profile:
            return {"referrals": []}
        stmt = stmt.where(Referral.patient_id == profile.id)
    elif current_user.role == "hospital":
        if not current_user.facility_id:
            return {"referrals": []}
        stmt = stmt.where(
            (Referral.from_facility_id == current_user.facility_id)
            | (Referral.to_facility_id == current_user.facility_id)
        )
    else:
        raise HTTPException(status_code=403, detail="Dispensary role cannot view patient referrals.")

    rows = db.scalars(stmt.order_by(Referral.created_at.desc())).all()
    return {"referrals": [_serialize_referral(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_referral(
    payload: ReferralCreate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Hospital operator has no facility.")
    if payload.to_facility_id == current_user.facility_id:
        raise HTTPException(status_code=400, detail="Receiving hospital must differ from originating hospital.")

    target = db.get(Facility, payload.to_facility_id)
    if not target or target.facility_type != "hospital":
        raise HTTPException(status_code=404, detail="Receiving hospital not found.")

    code = generate_code("REF", 5)
    while db.scalar(select(Referral).where(Referral.referral_code == code)):
        code = generate_code("REF", 5)

    ref = Referral(
        referral_code=code,
        from_facility_id=current_user.facility_id,
        to_facility_id=target.id,
        patient_id=payload.patient_id,
        patient_reference_label=payload.patient_reference_label.strip(),
        reason=payload.reason.strip(),
        department_needed=payload.department_needed.strip(),
        urgency_label=payload.urgency_label,
        status="initiated",
        created_by_user_id=current_user.id,
    )
    db.add(ref)
    db.flush()

    create_notification(
        db,
        facility_id=target.id,
        target_role="hospital",
        title=f"Incoming Referral {code}",
        message=f"Referral for {payload.department_needed} ({payload.urgency_label}).",
        category="referral",
        related_entity_type="referral",
        related_entity_id=ref.id,
    )
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="REFERRAL_CREATED",
        resource_type="referral",
        resource_id=code,
        ip_address=get_client_ip(request),
    )
    db.commit()

    hydrated = db.scalar(
        select(Referral)
        .where(Referral.id == ref.id)
        .options(joinedload(Referral.from_facility), joinedload(Referral.to_facility))
    )
    return {"message": f"Referral {code} created.", "referral": _serialize_referral(hydrated)}


@router.patch("/{referral_id}/status")
def update_referral_status(
    referral_id: uuid.UUID,
    payload: ReferralStatusUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    ref = db.scalar(
        select(Referral)
        .where(Referral.id == referral_id)
        .options(joinedload(Referral.from_facility), joinedload(Referral.to_facility))
    )
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found.")
    if current_user.facility_id not in (ref.to_facility_id, ref.from_facility_id):
        raise HTTPException(status_code=403, detail="Unauthorized for this referral.")

    ref.status = payload.status
    ref.receiving_notes = payload.receiving_notes
    ref.acknowledged_by_user_id = current_user.id

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="REFERRAL_STATUS_UPDATED",
        resource_type="referral",
        resource_id=ref.referral_code,
        details={"status": payload.status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Referral {ref.referral_code} updated to {payload.status}.", "referral": _serialize_referral(ref)}
