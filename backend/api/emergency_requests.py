"""Emergency SOS Coordination Workflow (/api/emergency-requests)."""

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
from backend.models import EmergencyRequest, Facility, PatientProfile, User
from backend.schemas.platform import EmergencySOSCreate, EmergencyStatusUpdate
from backend.services.medigrid import recommend_emergency_facilities

router = APIRouter(prefix="/api/emergency-requests", tags=["Emergency Coordination"])


def _serialize_emergency(req: EmergencyRequest) -> dict:
    p_user = req.patient.user if req.patient and req.patient.user else None
    return {
        "id": str(req.id),
        "sos_code": req.sos_code,
        "patient_id": str(req.patient_id),
        "patient_caremesh_id": req.patient.caremesh_id if req.patient else None,
        "patient_name": p_user.full_name if p_user else "Patient",
        "patient_location_text": req.patient_location_text,
        "latitude": req.latitude,
        "longitude": req.longitude,
        "emergency_summary": req.emergency_summary,
        "contact_phone": req.contact_phone,
        "assigned_facility_id": str(req.assigned_facility_id) if req.assigned_facility_id else None,
        "assigned_facility_name": req.assigned_facility.name if req.assigned_facility else None,
        "recommended_facilities": req.recommended_facilities_json,
        "status": req.status,
        "operator_notes": req.operator_notes,
        "acknowledged_at": req.acknowledged_at.isoformat() if req.acknowledged_at else None,
        "closed_at": req.closed_at.isoformat() if req.closed_at else None,
        "created_at": req.created_at.isoformat(),
        "simulation_notice": (
            "Simulated Hackathon Coordination Only — Real ambulance dispatch is not integrated; call 108/112 in real emergencies."
        ),
    }


@router.get("")
def list_emergency_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(EmergencyRequest).options(
        joinedload(EmergencyRequest.patient).joinedload(PatientProfile.user),
        joinedload(EmergencyRequest.assigned_facility),
    )
    if current_user.role == "patient":
        profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
        if not profile:
            return {"emergency_requests": []}
        stmt = stmt.where(EmergencyRequest.patient_id == profile.id)
    elif current_user.role == "hospital":
        # Hospital operators see requests assigned to their hospital OR unassigned/multi-facility SOS requests
        if current_user.facility_id:
            stmt = stmt.where(
                (EmergencyRequest.assigned_facility_id == current_user.facility_id)
                | (EmergencyRequest.assigned_facility_id.is_(None))
            )
    else:
        raise HTTPException(status_code=403, detail="Dispensary accounts do not manage SOS emergency requests.")

    rows = db.scalars(stmt.order_by(EmergencyRequest.created_at.desc())).all()
    return {"emergency_requests": [_serialize_emergency(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_emergency_sos(
    payload: EmergencySOSCreate,
    request: Request,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found.")

    lat = payload.latitude if payload.latitude is not None else 12.9716
    lng = payload.longitude if payload.longitude is not None else 77.5946
    medigrid_result = recommend_emergency_facilities(
        db,
        patient_lat=lat,
        patient_lng=lng,
        emergency_summary=payload.emergency_summary,
    )
    recommendations = medigrid_result["recommendations"]
    top_facility_id = uuid.UUID(recommendations[0]["facility_id"]) if recommendations else None

    code = generate_code("SOS", 5)
    while db.scalar(select(EmergencyRequest).where(EmergencyRequest.sos_code == code)):
        code = generate_code("SOS", 5)

    sos = EmergencyRequest(
        sos_code=code,
        patient_id=profile.id,
        patient_location_text=payload.patient_location_text.strip(),
        latitude=lat,
        longitude=lng,
        emergency_summary=payload.emergency_summary.strip(),
        contact_phone=payload.contact_phone or current_user.mobile_number,
        assigned_facility_id=top_facility_id,
        recommended_facilities_json=recommendations[:3],
        status="coordination_initiated" if top_facility_id else "submitted",
    )
    db.add(sos)
    db.flush()

    if top_facility_id:
        create_notification(
            db,
            facility_id=top_facility_id,
            target_role="hospital",
            title=f"SOS Coordination Request {code}",
            message=f"Patient {profile.caremesh_id} near {payload.patient_location_text} requires operator review.",
            category="emergency",
            related_entity_type="emergency_request",
            related_entity_id=sos.id,
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="SOS_REQUEST_CREATED",
        resource_type="emergency_request",
        resource_id=code,
        details={"assigned_facility_id": str(top_facility_id) if top_facility_id else None},
        ip_address=get_client_ip(request),
    )
    db.commit()

    hydrated = db.scalar(
        select(EmergencyRequest)
        .where(EmergencyRequest.id == sos.id)
        .options(
            joinedload(EmergencyRequest.patient).joinedload(PatientProfile.user),
            joinedload(EmergencyRequest.assigned_facility),
        )
    )
    return {
        "message": f"SOS coordination {code} initiated and routed to participating hospital operators.",
        "emergency_request": _serialize_emergency(hydrated),
        "medigrid_disclaimer": medigrid_result["disclaimer"],
    }


@router.patch("/{sos_id}/status")
def update_emergency_status(
    sos_id: uuid.UUID,
    payload: EmergencyStatusUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    sos = db.scalar(
        select(EmergencyRequest)
        .where(EmergencyRequest.id == sos_id)
        .options(
            joinedload(EmergencyRequest.patient).joinedload(PatientProfile.user),
            joinedload(EmergencyRequest.assigned_facility),
        )
    )
    if not sos:
        raise HTTPException(status_code=404, detail="Emergency coordination request not found.")

    now = datetime.now(timezone.utc)
    if payload.assigned_facility_id:
        target_fac = db.get(Facility, payload.assigned_facility_id)
        if not target_fac or target_fac.facility_type != "hospital":
            raise HTTPException(status_code=404, detail="Assigned hospital not found.")
        sos.assigned_facility_id = target_fac.id
    elif sos.assigned_facility_id is None and current_user.facility_id:
        sos.assigned_facility_id = current_user.facility_id

    sos.status = payload.status
    if payload.operator_notes is not None:
        sos.operator_notes = payload.operator_notes
    if payload.status == "acknowledged" and sos.acknowledged_at is None:
        sos.acknowledged_at = now
        sos.acknowledged_by_user_id = current_user.id
    if payload.status == "closed":
        sos.closed_at = now

    if sos.patient:
        create_notification(
            db,
            user_id=sos.patient.user_id,
            target_role="patient",
            title=f"SOS {sos.sos_code} Update: {payload.status.replace('_', ' ').title()}",
            message=f"Participating hospital updated coordination status to {payload.status.replace('_', ' ')}.",
            category="emergency",
            related_entity_type="emergency_request",
            related_entity_id=sos.id,
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="SOS_STATUS_UPDATED",
        resource_type="emergency_request",
        resource_id=sos.sos_code,
        details={"new_status": payload.status},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(sos)
    hydrated = db.scalar(
        select(EmergencyRequest)
        .where(EmergencyRequest.id == sos.id)
        .options(
            joinedload(EmergencyRequest.patient).joinedload(PatientProfile.user),
            joinedload(EmergencyRequest.assigned_facility),
        )
    )
    return {"message": f"SOS {sos.sos_code} updated to {payload.status}.", "emergency_request": _serialize_emergency(hydrated)}
