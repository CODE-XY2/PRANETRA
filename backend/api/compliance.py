"""Facility Compliance, Verification Reminders, Dispute Explanations, and Admin Penalty Review (/api/compliance)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import create_notification, record_audit_log
from backend.core.deps import get_client_ip, get_current_user, require_roles
from backend.database import get_db
from backend.models import ComplianceCase, CompliancePenalty, CompliancePolicy, Facility, User
from backend.services.compliance_service import (
    compute_facility_freshness,
    ensure_default_policies,
    evaluate_all_facilities_compliance,
    mark_facility_verified_update,
)

router = APIRouter(prefix="/api/compliance", tags=["Compliance & Accountability"])


class ComplianceRunRequest(BaseModel):
    as_of: Optional[datetime] = None


class PolicyUpdateRequest(BaseModel):
    verification_threshold_hours: int = Field(..., gt=0, le=8760)
    second_warning_grace_hours: int = Field(..., ge=0, le=8760)
    final_warning_grace_hours: int = Field(..., ge=0, le=8760)
    proposed_penalty_amount_inr: Decimal = Field(..., ge=0)
    auto_notifications_enabled: bool = True


class CaseExplanationRequest(BaseModel):
    explanation: str = Field(..., min_length=5, max_length=1500)


class PenaltyDisputeRequest(BaseModel):
    dispute_note: str = Field(..., min_length=5, max_length=1500)


class PenaltyDecisionRequest(BaseModel):
    status: str = Field(..., pattern="^(approved|waived|dismissed)$")
    admin_decision_note: str = Field(..., min_length=3, max_length=1200)


@router.get("/my-facility")
def get_my_facility_compliance(
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    """View compliance freshness, active warnings, and penalties without resetting verification timers."""
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Operator has no linked facility.")

    policies = ensure_default_policies(db)
    fac = db.scalar(
        select(Facility).where(Facility.id == current_user.facility_id).options(joinedload(Facility.bed_capacity))
    )
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found.")

    pol = policies.get(fac.facility_type)
    freshness = compute_facility_freshness(fac, pol)
    cases = db.scalars(
        select(ComplianceCase)
        .where(ComplianceCase.facility_id == fac.id)
        .order_by(ComplianceCase.created_at.desc())
    ).all()
    penalties = db.scalars(
        select(CompliancePenalty)
        .where(CompliancePenalty.facility_id == fac.id)
        .order_by(CompliancePenalty.created_at.desc())
    ).all()

    return {
        "facility": {"id": str(fac.id), "code": fac.code, "name": fac.name, "facility_type": fac.facility_type},
        "freshness": freshness,
        "policy": {
            "verification_threshold_hours": pol.verification_threshold_hours if pol else 48,
            "second_warning_grace_hours": pol.second_warning_grace_hours if pol else 24,
            "final_warning_grace_hours": pol.final_warning_grace_hours if pol else 24,
            "proposed_penalty_amount_inr": float(pol.proposed_penalty_amount_inr) if pol else 0.0,
        },
        "cases": [
            {
                "id": str(c.id),
                "case_code": c.case_code,
                "escalation_stage": c.escalation_stage,
                "overdue_hours": c.overdue_hours,
                "facility_explanation": c.facility_explanation,
                "last_notified_at": c.last_notified_at.isoformat() if c.last_notified_at else None,
                "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
                "created_at": c.created_at.isoformat(),
            }
            for c in cases
        ],
        "penalties": [
            {
                "id": str(p.id),
                "penalty_code": p.penalty_code,
                "proposed_amount_inr": float(p.proposed_amount_inr),
                "status": p.status,
                "reason": p.reason,
                "facility_dispute_note": p.facility_dispute_note,
                "admin_decision_note": p.admin_decision_note,
                "is_simulated_record": p.is_simulated_record,
                "created_at": p.created_at.isoformat(),
            }
            for p in penalties
        ],
    }


@router.post("/verify-my-facility")
def confirm_facility_verification(
    request: Request,
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    """Explicit verification confirmation (after reviewing beds or inventory) resets freshness timer."""
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Operator has no linked facility.")
    fac = db.scalar(
        select(Facility).where(Facility.id == current_user.facility_id).options(joinedload(Facility.bed_capacity))
    )
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found.")

    verified_at = mark_facility_verified_update(
        db,
        fac=fac,
        actor_user=current_user,
        verification_status="verified",
        ip_address=get_client_ip(request),
    )
    if fac.bed_capacity:
        fac.bed_capacity.verification_status = "verified"
        fac.bed_capacity.last_updated_at = verified_at
    db.commit()

    return {
        "message": f"{fac.name} marked verified and freshness timer reset.",
        "verified_at": verified_at.isoformat(),
    }


@router.post("/cases/{case_id}/explain")
def submit_case_explanation(
    case_id: uuid.UUID,
    payload: CaseExplanationRequest,
    request: Request,
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    case = db.get(ComplianceCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Compliance case not found.")
    if case.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="You can only respond to your own facility's compliance cases.")

    case.facility_explanation = payload.explanation.strip()
    case.explanation_submitted_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="COMPLIANCE_EXPLANATION_SUBMITTED",
        resource_type="compliance_case",
        resource_id=case.case_code,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Explanation recorded for {case.case_code}."}


@router.post("/penalties/{penalty_id}/dispute")
def submit_penalty_dispute(
    penalty_id: uuid.UUID,
    payload: PenaltyDisputeRequest,
    request: Request,
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    pen = db.get(CompliancePenalty, penalty_id)
    if not pen:
        raise HTTPException(status_code=404, detail="Penalty record not found.")
    if pen.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="You can only dispute your own facility's penalties.")
    if pen.status in ("approved", "waived", "dismissed"):
        raise HTTPException(status_code=400, detail=f"Penalty {pen.penalty_code} is already {pen.status}.")

    pen.facility_dispute_note = payload.dispute_note.strip()
    pen.status = "disputed"
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="PENALTY_DISPUTED",
        resource_type="compliance_penalty",
        resource_id=pen.penalty_code,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Dispute submitted for administrative review ({pen.penalty_code})."}


@router.get("/admin-overview")
def get_admin_compliance_overview(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    policies = ensure_default_policies(db)
    db.commit()

    facilities = db.scalars(
        select(Facility).options(joinedload(Facility.bed_capacity)).order_by(Facility.name.asc())
    ).unique().all()
    cases = db.scalars(
        select(ComplianceCase).options(joinedload(ComplianceCase.facility)).order_by(ComplianceCase.created_at.desc())
    ).all()
    penalties = db.scalars(
        select(CompliancePenalty).options(joinedload(CompliancePenalty.facility)).order_by(CompliancePenalty.created_at.desc())
    ).all()

    facility_statuses = []
    overdue_hospitals = []
    overdue_dispensaries = []
    for fac in facilities:
        pol = policies.get(fac.facility_type)
        fr = compute_facility_freshness(fac, pol)
        row = {
            "facility_id": str(fac.id),
            "code": fac.code,
            "name": fac.name,
            "facility_type": fac.facility_type,
            "city": fac.city,
            "verification_status": fac.verification_status,
            "freshness": fr,
        }
        facility_statuses.append(row)
        if fr["is_overdue"]:
            if fac.facility_type == "hospital":
                overdue_hospitals.append(row)
            else:
                overdue_dispensaries.append(row)

    return {
        "policies": [
            {
                "facility_type": p.facility_type,
                "verification_threshold_hours": p.verification_threshold_hours,
                "second_warning_grace_hours": p.second_warning_grace_hours,
                "final_warning_grace_hours": p.final_warning_grace_hours,
                "proposed_penalty_amount_inr": float(p.proposed_penalty_amount_inr),
                "auto_notifications_enabled": p.auto_notifications_enabled,
            }
            for p in policies.values()
        ],
        "overdue_hospitals": overdue_hospitals,
        "overdue_dispensaries": overdue_dispensaries,
        "facility_statuses": facility_statuses,
        "cases": [
            {
                "id": str(c.id),
                "case_code": c.case_code,
                "facility_id": str(c.facility_id),
                "facility_name": c.facility.name if c.facility else "Facility",
                "facility_type": c.facility_type,
                "escalation_stage": c.escalation_stage,
                "overdue_hours": c.overdue_hours,
                "last_notified_stage": c.last_notified_stage,
                "last_notified_at": c.last_notified_at.isoformat() if c.last_notified_at else None,
                "facility_explanation": c.facility_explanation,
                "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
                "created_at": c.created_at.isoformat(),
            }
            for c in cases
        ],
        "penalties": [
            {
                "id": str(p.id),
                "penalty_code": p.penalty_code,
                "facility_id": str(p.facility_id),
                "facility_name": p.facility.name if p.facility else "Facility",
                "proposed_amount_inr": float(p.proposed_amount_inr),
                "status": p.status,
                "reason": p.reason,
                "facility_dispute_note": p.facility_dispute_note,
                "admin_decision_note": p.admin_decision_note,
                "decided_at": p.decided_at.isoformat() if p.decided_at else None,
                "is_simulated_record": p.is_simulated_record,
                "created_at": p.created_at.isoformat(),
            }
            for p in penalties
        ],
    }


@router.post("/run-check")
def trigger_compliance_check(
    payload: Optional[ComplianceRunRequest] = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    as_of = payload.as_of if payload else None
    return evaluate_all_facilities_compliance(db, as_of=as_of, actor_user_id=current_user.id)


@router.put("/policies/{facility_type}")
def update_compliance_policy(
    facility_type: str,
    payload: PolicyUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if facility_type not in ("hospital", "dispensary"):
        raise HTTPException(status_code=400, detail="facility_type must be 'hospital' or 'dispensary'.")
    policies = ensure_default_policies(db)
    pol = policies[facility_type]
    pol.verification_threshold_hours = payload.verification_threshold_hours
    pol.second_warning_grace_hours = payload.second_warning_grace_hours
    pol.final_warning_grace_hours = payload.final_warning_grace_hours
    pol.proposed_penalty_amount_inr = payload.proposed_penalty_amount_inr
    pol.auto_notifications_enabled = payload.auto_notifications_enabled
    pol.updated_by_user_id = current_user.id

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role="admin",
        action="COMPLIANCE_POLICY_UPDATED",
        resource_type="compliance_policy",
        resource_id=facility_type,
        details={"threshold_hours": payload.verification_threshold_hours, "penalty_inr": float(payload.proposed_penalty_amount_inr)},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Updated {facility_type} compliance policy."}


@router.patch("/penalties/{penalty_id}/decide")
def decide_penalty(
    penalty_id: uuid.UUID,
    payload: PenaltyDecisionRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Authorized administrator approval/waiver/dismissal for simulated penalty records (never auto-charged)."""
    pen = db.scalar(
        select(CompliancePenalty).where(CompliancePenalty.id == penalty_id).options(joinedload(CompliancePenalty.facility))
    )
    if not pen:
        raise HTTPException(status_code=404, detail="Penalty record not found.")

    now = datetime.now(timezone.utc)
    pen.status = payload.status
    pen.admin_decision_note = payload.admin_decision_note.strip()
    pen.decided_by_user_id = current_user.id
    pen.decided_at = now

    if pen.facility:
        create_notification(
            db,
            facility_id=pen.facility_id,
            target_role=pen.facility.facility_type,
            title=f"Penalty Review Decision ({pen.penalty_code}): {payload.status.upper()}",
            message=f"Administrator recorded decision '{payload.status}' (simulated record): {pen.admin_decision_note}",
            category="compliance_decision",
            related_entity_type="compliance_penalty",
            related_entity_id=pen.id,
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role="admin",
        action=f"SIMULATED_PENALTY_{payload.status.upper()}",
        resource_type="compliance_penalty",
        resource_id=pen.penalty_code,
        details={"facility_id": str(pen.facility_id), "note": pen.admin_decision_note},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Simulated penalty {pen.penalty_code} marked {payload.status}."}
