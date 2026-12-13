"""Facility accountability, data freshness classification, warning escalation, and simulated penalties."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import create_notification, record_audit_log
from backend.core.security import generate_code
from backend.models import (
    ComplianceCase,
    CompliancePenalty,
    CompliancePolicy,
    Facility,
    User,
)

STAGE_ORDER = {
    "compliant": 0,
    "first_reminder": 1,
    "second_warning": 2,
    "final_warning": 3,
    "penalty_proposed": 4,
    "resolved": 5,
}

DEFAULT_POLICIES = {
    "hospital": {
        "verification_threshold_hours": 48,
        "second_warning_grace_hours": 24,
        "final_warning_grace_hours": 24,
        "proposed_penalty_amount_inr": Decimal("5000.00"),
    },
    "dispensary": {
        "verification_threshold_hours": 720,  # 30 days
        "second_warning_grace_hours": 168,  # 7 days
        "final_warning_grace_hours": 168,   # 7 days
        "proposed_penalty_amount_inr": Decimal("2500.00"),
    },
}


def ensure_default_policies(db: Session) -> dict[str, CompliancePolicy]:
    policies: dict[str, CompliancePolicy] = {}
    for f_type, cfg in DEFAULT_POLICIES.items():
        pol = db.scalar(select(CompliancePolicy).where(CompliancePolicy.facility_type == f_type))
        if pol is None:
            pol = CompliancePolicy(
                facility_type=f_type,
                verification_threshold_hours=cfg["verification_threshold_hours"],
                second_warning_grace_hours=cfg["second_warning_grace_hours"],
                final_warning_grace_hours=cfg["final_warning_grace_hours"],
                proposed_penalty_amount_inr=cfg["proposed_penalty_amount_inr"],
                auto_notifications_enabled=True,
            )
            db.add(pol)
            db.flush()
        policies[f_type] = pol
    return policies


def get_reference_verified_at(fac: Facility) -> Optional[datetime]:
    if fac.facility_type == "hospital":
        ts = fac.bed_verified_at or (fac.bed_capacity.last_updated_at if fac.bed_capacity else None) or fac.last_verified_at or fac.data_updated_at
    else:
        ts = fac.inventory_verified_at or fac.last_verified_at or fac.data_updated_at
    if ts is None:
        return None
    return ts if ts.tzinfo is not None else ts.replace(timezone.utc)


def compute_facility_freshness(
    fac: Facility,
    policy: Optional[CompliancePolicy] = None,
    as_of: Optional[datetime] = None,
) -> dict[str, Any]:
    """Compute patient-facing 3-tier Green/Amber/Red freshness indicator without mutating verified timestamps."""
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(timezone.utc)

    threshold_h = policy.verification_threshold_hours if policy else (48 if fac.facility_type == "hospital" else 720)
    second_grace = policy.second_warning_grace_hours if policy else (24 if fac.facility_type == "hospital" else 168)
    final_grace = policy.final_warning_grace_hours if policy else (24 if fac.facility_type == "hospital" else 168)

    ref_ts = get_reference_verified_at(fac)
    if ref_ts is None:
        return {
            "color": "red",
            "status_key": "outdated_or_unverified",
            "label": "Unverified / Outdated",
            "label_hi": "असत्यापित / पुराना डेटा",
            "elapsed_hours": None,
            "threshold_hours": threshold_h,
            "is_overdue": True,
            "is_stock_confirmed_available": False,
            "last_verified_at": None,
        }

    elapsed_h = round(max(0.0, (now - ref_ts).total_seconds() / 3600.0), 2)
    severe_cutoff = threshold_h + second_grace + final_grace

    if fac.verification_status in ("stale", "pending_review") and elapsed_h >= threshold_h:
        color = "red"
        status_key = "outdated_or_unverified"
        label = "Unverified / Significantly Outdated"
        label_hi = "असत्यापित / पुराना डेटा"
    elif fac.verification_status in ("stale", "pending_review") or elapsed_h >= severe_cutoff:
        color = "red"
        status_key = "outdated_or_unverified"
        label = "Unverified / Significantly Outdated"
        label_hi = "असत्यापित / पुराना डेटा"
    elif elapsed_h >= threshold_h:
        color = "amber"
        status_key = "verification_overdue"
        label = "Verification Overdue"
        label_hi = "सत्यापन लंबित"
    else:
        color = "green"
        status_key = "recently_verified"
        label = "Recently Verified"
        label_hi = "हाल ही में सत्यापित"

    is_overdue = elapsed_h >= threshold_h
    is_stock_confirmed = (
        not is_overdue
        and fac.verification_status == "verified"
    ) if fac.facility_type == "dispensary" else (not is_overdue)

    return {
        "color": color,
        "status_key": status_key,
        "label": label,
        "label_hi": label_hi,
        "elapsed_hours": elapsed_h,
        "threshold_hours": threshold_h,
        "is_overdue": is_overdue,
        "is_stock_confirmed_available": is_stock_confirmed,
        "last_verified_at": ref_ts.isoformat(),
    }


def determine_escalation_stage(elapsed_hours: float, policy: CompliancePolicy) -> str:
    t1 = float(policy.verification_threshold_hours)
    t2 = t1 + float(policy.second_warning_grace_hours)
    t3 = t2 + float(policy.final_warning_grace_hours)
    t4 = t3 + float(policy.final_warning_grace_hours)

    if elapsed_hours < t1:
        return "compliant"
    if elapsed_hours < t2:
        return "first_reminder"
    if elapsed_hours < t3:
        return "second_warning"
    if elapsed_hours < t4:
        return "final_warning"
    return "penalty_proposed"


def mark_facility_verified_update(
    db: Session,
    *,
    fac: Facility,
    actor_user: User,
    verification_status: str = "verified",
    ip_address: Optional[str] = None,
) -> datetime:
    """Explicit verified update resets freshness timer and resolves open overdue compliance cases."""
    now = datetime.now(timezone.utc)
    if fac.facility_type == "hospital":
        fac.bed_verified_at = now
    else:
        fac.inventory_verified_at = now

    fac.data_updated_at = now
    if verification_status == "verified":
        fac.last_verified_at = now
    fac.verification_status = verification_status

    open_cases = db.scalars(
        select(ComplianceCase).where(
            ComplianceCase.facility_id == fac.id,
            ComplianceCase.escalation_stage != "resolved",
        )
    ).all()
    for case in open_cases:
        case.escalation_stage = "resolved"
        case.resolved_at = now

    record_audit_log(
        db,
        actor_user_id=actor_user.id,
        actor_role=actor_user.role,
        action="FACILITY_FRESHNESS_VERIFIED",
        resource_type="facility",
        resource_id=fac.code,
        details={"facility_type": fac.facility_type, "resolved_cases": len(open_cases), "verified_at": now.isoformat()},
        ip_address=ip_address,
    )
    return now


def evaluate_all_facilities_compliance(
    db: Session,
    *,
    as_of: Optional[datetime] = None,
    actor_user_id: Optional[uuid.UUID] = None,
) -> dict[str, Any]:
    """Scheduled/idempotent compliance monitor. Evaluates 48h hospital & 30d dispensary rules without duplicate alerts."""
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(timezone.utc)

    policies = ensure_default_policies(db)
    facilities = db.scalars(
        select(Facility).options(joinedload(Facility.bed_capacity))
    ).unique().all()

    admin_users = db.scalars(select(User).where(User.role == "admin", User.is_active.is_(True))).all()

    summary = {
        "evaluated_at": now.isoformat(),
        "facilities_checked": len(facilities),
        "overdue_hospitals": 0,
        "overdue_dispensaries": 0,
        "notifications_sent": 0,
        "penalties_proposed": 0,
    }

    for fac in facilities:
        pol = policies.get(fac.facility_type)
        if not pol:
            continue

        ref_ts = get_reference_verified_at(fac) or fac.created_at
        if ref_ts.tzinfo is None:
            ref_ts = ref_ts.replace(timezone.utc)

        elapsed_h = round(max(0.0, (now - ref_ts).total_seconds() / 3600.0), 2)
        target_stage = determine_escalation_stage(elapsed_h, pol)

        if target_stage == "compliant":
            continue

        if fac.facility_type == "hospital":
            summary["overdue_hospitals"] += 1
        else:
            summary["overdue_dispensaries"] += 1

        # Deduplicated per (facility_id, cycle_started_from_verified_at)
        case = db.scalar(
            select(ComplianceCase).where(
                ComplianceCase.facility_id == fac.id,
                ComplianceCase.cycle_started_from_verified_at == ref_ts,
            )
        )
        if case is None:
            code = generate_code("CMP", 5)
            while db.scalar(select(ComplianceCase).where(ComplianceCase.case_code == code)):
                code = generate_code("CMP", 5)
            case = ComplianceCase(
                case_code=code,
                facility_id=fac.id,
                facility_type=fac.facility_type,
                cycle_started_from_verified_at=ref_ts,
                escalation_stage=target_stage,
                overdue_hours=elapsed_h,
            )
            db.add(case)
            db.flush()
        elif case.escalation_stage != "resolved":
            case.overdue_hours = elapsed_h
            if STAGE_ORDER.get(target_stage, 0) > STAGE_ORDER.get(case.escalation_stage, 0):
                case.escalation_stage = target_stage

        if case.escalation_stage == "resolved":
            continue

        # Emit notification ONLY if this stage hasn't been notified in this overdue cycle yet
        prev_order = STAGE_ORDER.get(case.last_notified_stage or "compliant", 0)
        curr_order = STAGE_ORDER.get(target_stage, 0)
        if curr_order > prev_order and pol.auto_notifications_enabled:
            target_role = fac.facility_type
            metric_label = "bed availability census" if fac.facility_type == "hospital" else "medicine inventory verification"
            threshold_desc = f"{pol.verification_threshold_hours}h" if fac.facility_type == "hospital" else f"{pol.verification_threshold_hours // 24} days"

            stage_titles = {
                "first_reminder": f"Compliance Reminder: Verify {metric_label}",
                "second_warning": f"Second Warning: {fac.name} verification overdue",
                "final_warning": f"Final Warning (Escalated to Admin): {fac.name} overdue",
                "penalty_proposed": f"Proposed Administrative Penalty Pending Review: {fac.name}",
            }
            msg = (
                f"{fac.name} has not recorded a verified {metric_label} within the required {threshold_desc} threshold "
                f"(elapsed: {elapsed_h}h). Patient-facing availability is marked overdue until updated."
            )
            create_notification(
                db,
                facility_id=fac.id,
                target_role=target_role,
                title=stage_titles.get(target_stage, "Compliance Update Required"),
                message=msg,
                category="compliance",
                related_entity_type="compliance_case",
                related_entity_id=case.id,
            )
            summary["notifications_sent"] += 1

            # Escalate to platform administrators on final_warning or penalty_proposed
            if target_stage in ("final_warning", "penalty_proposed"):
                for adm in admin_users:
                    create_notification(
                        db,
                        user_id=adm.id,
                        target_role="admin",
                        title=f"Admin Escalation ({target_stage.replace('_', ' ').title()}): {fac.name}",
                        message=msg,
                        category="compliance_escalation",
                        related_entity_type="compliance_case",
                        related_entity_id=case.id,
                    )
                    summary["notifications_sent"] += 1

            case.last_notified_stage = target_stage
            case.last_notified_at = now
            record_audit_log(
                db,
                actor_user_id=actor_user_id,
                actor_role="system" if actor_user_id is None else "admin",
                action=f"COMPLIANCE_{target_stage.upper()}",
                resource_type="compliance_case",
                resource_id=case.case_code,
                details={"facility_code": fac.code, "elapsed_hours": elapsed_h},
            )

        # Create simulated administrative penalty proposal if stage == penalty_proposed and none created for this case
        if target_stage == "penalty_proposed":
            existing_pen = db.scalar(select(CompliancePenalty).where(CompliancePenalty.case_id == case.id))
            if existing_pen is None:
                p_code = generate_code("PEN", 5)
                while db.scalar(select(CompliancePenalty).where(CompliancePenalty.penalty_code == p_code)):
                    p_code = generate_code("PEN", 5)
                pen = CompliancePenalty(
                    penalty_code=p_code,
                    case_id=case.id,
                    facility_id=fac.id,
                    proposed_amount_inr=pol.proposed_penalty_amount_inr,
                    status="pending_approval",
                    reason=(
                        f"Continued non-verification ({elapsed_h}h elapsed vs {pol.verification_threshold_hours}h limit) "
                        f"for {fac.facility_type} data freshness. Requires administrator review; never auto-charged."
                    ),
                    is_simulated_record=True,
                )
                db.add(pen)
                summary["penalties_proposed"] += 1
                record_audit_log(
                    db,
                    actor_user_id=actor_user_id,
                    actor_role="system" if actor_user_id is None else "admin",
                    action="SIMULATED_PENALTY_PROPOSED",
                    resource_type="compliance_penalty",
                    resource_id=p_code,
                    details={"facility_code": fac.code, "amount_inr": float(pol.proposed_penalty_amount_inr)},
                )

    db.commit()
    return summary
