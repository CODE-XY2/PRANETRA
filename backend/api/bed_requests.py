"""Bed Request workflow (/api/bed-requests): Patient submission & Hospital confirmation."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import create_notification, record_audit_log
from backend.core.deps import get_client_ip, get_current_user, require_roles
from backend.core.security import generate_code
from backend.database import get_db
from backend.models import BedCapacity, BedRequest, Facility, PatientProfile, User
from backend.schemas.platform import BedRequestCreate, BedRequestReview

router = APIRouter(prefix="/api/bed-requests", tags=["Bed Requests"])


def _serialize_bed_request(req: BedRequest) -> dict:
    p_user = req.patient.user if req.patient and req.patient.user else None
    return {
        "id": str(req.id),
        "request_code": req.request_code,
        "patient_id": str(req.patient_id),
        "patient_caremesh_id": req.patient.caremesh_id if req.patient else None,
        "patient_name": p_user.full_name if p_user else "Patient",
        "patient_phone": p_user.mobile_number if p_user else None,
        "facility_id": str(req.facility_id),
        "facility_name": req.facility.name if req.facility else "Facility",
        "requested_bed_type": req.requested_bed_type,
        "required_service": req.required_service,
        "budget_inr": float(req.budget_inr) if req.budget_inr is not None else None,
        "patient_notes": req.patient_notes,
        "status": req.status,
        "is_confirmed": req.is_confirmed,
        "confirmation_label": (
            "Confirmed by Hospital"
            if req.is_confirmed and req.status == "confirmed"
            else "Submitted — Pending Hospital Confirmation"
            if req.status in ("submitted", "under_review")
            else req.status.replace("_", " ").title()
        ),
        "hospital_response_notes": req.hospital_response_notes,
        "reviewed_at": req.reviewed_at.isoformat() if req.reviewed_at else None,
        "created_at": req.created_at.isoformat(),
    }


@router.get("")
def list_bed_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(BedRequest).options(
        joinedload(BedRequest.patient).joinedload(PatientProfile.user),
        joinedload(BedRequest.facility),
    )
    if current_user.role == "patient":
        profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
        if not profile:
            return {"bed_requests": []}
        stmt = stmt.where(BedRequest.patient_id == profile.id)
    elif current_user.role == "hospital":
        if not current_user.facility_id:
            return {"bed_requests": []}
        stmt = stmt.where(BedRequest.facility_id == current_user.facility_id)
    else:
        raise HTTPException(status_code=403, detail="Dispensary role cannot view patient bed requests.")

    rows = db.scalars(stmt.order_by(BedRequest.created_at.desc())).all()
    return {"bed_requests": [_serialize_bed_request(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_bed_request(
    payload: BedRequestCreate,
    request: Request,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    fac = db.get(Facility, payload.facility_id)
    if not fac or fac.facility_type != "hospital":
        raise HTTPException(status_code=404, detail="Target hospital not found.")

    code = generate_code("BR", 5)
    while db.scalar(select(BedRequest).where(BedRequest.request_code == code)):
        code = generate_code("BR", 5)

    bed_req = BedRequest(
        request_code=code,
        patient_id=profile.id,
        facility_id=fac.id,
        requested_bed_type=payload.requested_bed_type,
        required_service=payload.required_service.strip(),
        budget_inr=payload.budget_inr,
        patient_notes=payload.patient_notes,
        status="submitted",
        is_confirmed=False,
    )
    db.add(bed_req)
    db.flush()

    create_notification(
        db,
        facility_id=fac.id,
        target_role="hospital",
        title=f"New Bed Request {code}",
        message=(
            f"Patient {profile.caremesh_id} requested a {payload.requested_bed_type.upper()} bed "
            f"for {payload.required_service}."
        ),
        category="bed_request",
        related_entity_type="bed_request",
        related_entity_id=bed_req.id,
    )
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="BED_REQUEST_SUBMITTED",
        resource_type="bed_request",
        resource_id=code,
        details={"facility_id": str(fac.id), "bed_type": payload.requested_bed_type},
        ip_address=get_client_ip(request),
    )
    db.commit()

    hydrated = db.scalar(
        select(BedRequest)
        .where(BedRequest.id == bed_req.id)
        .options(joinedload(BedRequest.patient).joinedload(PatientProfile.user), joinedload(BedRequest.facility))
    )
    return {
        "message": "Bed request submitted. Pending hospital approval before confirmation.",
        "bed_request": _serialize_bed_request(hydrated),
    }


@router.patch("/{request_id}/review")
def review_bed_request(
    request_id: uuid.UUID,
    payload: BedRequestReview,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    bed_req = db.scalar(
        select(BedRequest)
        .where(BedRequest.id == request_id)
        .options(joinedload(BedRequest.patient).joinedload(PatientProfile.user), joinedload(BedRequest.facility))
    )
    if not bed_req:
        raise HTTPException(status_code=404, detail="Bed request not found.")
    if bed_req.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="You can only review bed requests for your own hospital.")

    was_confirmed = bed_req.is_confirmed
    now = datetime.now(timezone.utc)
    bed_req.status = payload.status
    bed_req.hospital_response_notes = payload.hospital_response_notes
    bed_req.reviewed_by_user_id = current_user.id
    bed_req.reviewed_at = now
    bed_req.is_confirmed = payload.status == "confirmed"

    # Atomically adjust reported bed count if newly confirmed
    if payload.status == "confirmed" and not was_confirmed:
        cap = db.scalar(select(BedCapacity).where(BedCapacity.facility_id == bed_req.facility_id))
        if cap:
            if bed_req.requested_bed_type == "icu":
                if cap.available_icu_beds <= 0:
                    raise HTTPException(status_code=400, detail="No available ICU beds remaining to confirm this request.")
                cap.available_icu_beds -= 1
                cap.occupied_icu_beds += 1
            else:
                if cap.available_general_beds <= 0:
                    raise HTTPException(status_code=400, detail="No available general beds remaining to confirm this request.")
                cap.available_general_beds -= 1
                cap.occupied_general_beds += 1
            cap.last_updated_at = now

    if bed_req.patient:
        create_notification(
            db,
            user_id=bed_req.patient.user_id,
            target_role="patient",
            title=f"Bed Request {bed_req.request_code}: {payload.status.replace('_', ' ').title()}",
            message=f"{bed_req.facility.name} updated your bed request to {payload.status}.",
            category="bed_request",
            related_entity_type="bed_request",
            related_entity_id=bed_req.id,
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="BED_REQUEST_REVIEWED",
        resource_type="bed_request",
        resource_id=bed_req.request_code,
        details={"new_status": payload.status, "is_confirmed": bed_req.is_confirmed},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Bed request {bed_req.request_code} updated to {payload.status}.", "bed_request": _serialize_bed_request(bed_req)}
