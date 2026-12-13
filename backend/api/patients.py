"""Patient profile, affordable healthcare matching, and personal request summary endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.audit import record_audit_log
from backend.core.deps import get_client_ip, require_roles
from backend.database import get_db
from backend.models import PatientProfile, User, UserConsent
from backend.schemas.auth import PatientProfileUpdate
from backend.schemas.platform import AffordableMatchRequest
from backend.services.medigrid import match_affordable_hospitals

router = APIRouter(prefix="/api/patients", tags=["Patients"])


@router.get("/profile")
def get_my_patient_profile(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")
    consents = db.scalars(select(UserConsent).where(UserConsent.user_id == current_user.id)).all()
    return {
        "user": {
            "id": str(current_user.id),
            "full_name": current_user.full_name,
            "email": current_user.email,
            "mobile_number": current_user.mobile_number,
        },
        "profile": {
            "id": str(profile.id),
            "caremesh_id": profile.caremesh_id,
            "city_location": profile.city_location,
            "preferred_language": profile.preferred_language,
            "emergency_contact_name": profile.emergency_contact_name,
            "emergency_contact_phone": profile.emergency_contact_phone,
            "accessibility_notes": profile.accessibility_notes,
            "registration_mode": profile.registration_mode,
        },
        "consents": [
            {
                "consent_type": c.consent_type,
                "granted": c.granted,
                "consent_version": c.consent_version,
                "granted_at": c.granted_at.isoformat(),
            }
            for c in consents
        ],
    }


@router.patch("/profile")
def update_my_patient_profile(
    payload: PatientProfileUpdate,
    request: Request,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.mobile_number is not None:
        current_user.mobile_number = payload.mobile_number.strip()
    if payload.city_location is not None:
        profile.city_location = payload.city_location.strip()
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language.strip()
    if payload.emergency_contact_name is not None:
        profile.emergency_contact_name = payload.emergency_contact_name
    if payload.emergency_contact_phone is not None:
        profile.emergency_contact_phone = payload.emergency_contact_phone
    if payload.accessibility_notes is not None:
        profile.accessibility_notes = payload.accessibility_notes

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="PATIENT_PROFILE_UPDATED",
        resource_type="patient_profile",
        resource_id=profile.caremesh_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Patient profile updated.", "caremesh_id": profile.caremesh_id}


@router.post("/affordable-match")
def run_affordable_match(
    payload: AffordableMatchRequest,
    current_user: User = Depends(require_roles("patient", "hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    return match_affordable_hospitals(
        db,
        required_service=payload.required_service,
        budget_inr=payload.budget_inr,
        patient_lat=payload.latitude or 12.9716,
        patient_lng=payload.longitude or 77.5946,
        prefer_verified_only=payload.prefer_verified_only,
        require_emergency=payload.require_emergency,
    )
