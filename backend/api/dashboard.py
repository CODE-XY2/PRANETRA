"""Dynamic database-backed dashboard KPIs & charts (/api/dashboard)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.deps import get_current_user
from backend.database import get_db
from backend.models import (
    BedRequest,
    ComplianceCase,
    CompliancePenalty,
    EmergencyRequest,
    Facility,
    InventoryItem,
    PatientProfile,
    Referral,
    SupplyRequest,
    User,
)
from backend.services.compliance_service import compute_facility_freshness, ensure_default_policies
from backend.services.medigrid import (
    analyze_capacity_gaps,
    analyze_feedback_intelligence,
    format_freshness,
    predict_demand_supply,
)
from backend.services.seed_service import classify_expiry, classify_stock

router = APIRouter(prefix="/api/dashboard", tags=["Dashboards"])


@router.get("/patient")
def get_patient_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Patient dashboard is restricted to patient accounts.")
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == current_user.id))
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found.")

    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(joinedload(Facility.bed_capacity), joinedload(Facility.services))
        .order_by(Facility.name.asc())
    ).unique().all()

    bed_reqs = db.scalars(
        select(BedRequest).where(BedRequest.patient_id == profile.id).order_by(BedRequest.created_at.desc())
    ).all()
    sos_reqs = db.scalars(
        select(EmergencyRequest).where(EmergencyRequest.patient_id == profile.id).order_by(EmergencyRequest.created_at.desc())
    ).all()
    referrals = db.scalars(
        select(Referral).where(Referral.patient_id == profile.id).order_by(Referral.created_at.desc())
    ).all()

    return {
        "caremesh_id": profile.caremesh_id,
        "city_location": profile.city_location,
        "stats": {
            "participating_hospitals": len(hospitals),
            "bed_requests_total": len(bed_reqs),
            "confirmed_beds": sum(1 for r in bed_reqs if r.is_confirmed),
            "active_sos": sum(1 for s in sos_reqs if s.status != "closed"),
            "referrals_total": len(referrals),
        },
        "nearby_highlights": [
            {
                "id": str(h.id),
                "name": h.name,
                "city": h.city,
                "available_general_beds": h.bed_capacity.available_general_beds if h.bed_capacity else 0,
                "available_icu_beds": h.bed_capacity.available_icu_beds if h.bed_capacity else 0,
                "min_cost_inr": min((float(s.indicative_cost_inr) for s in h.services), default=0.0),
                "verification_status": h.verification_status,
                "freshness": format_freshness(h.bed_capacity.last_updated_at if h.bed_capacity else h.data_updated_at)[0],
            }
            for h in hospitals[:4]
        ],
    }


@router.get("/hospital")
def get_hospital_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "hospital" or not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Hospital dashboard requires an authorized hospital operator.")

    fac = db.scalar(
        select(Facility)
        .where(Facility.id == current_user.facility_id)
        .options(
            joinedload(Facility.bed_capacity),
            joinedload(Facility.departments),
            joinedload(Facility.services),
        )
    )
    if not fac:
        raise HTTPException(status_code=404, detail="Hospital facility not found.")

    cap = fac.bed_capacity
    bed_reqs = db.scalars(
        select(BedRequest).where(BedRequest.facility_id == fac.id).order_by(BedRequest.created_at.desc())
    ).all()
    sos_reqs = db.scalars(
        select(EmergencyRequest).where(
            (EmergencyRequest.assigned_facility_id == fac.id) | (EmergencyRequest.assigned_facility_id.is_(None))
        )
    ).all()
    supply_reqs = db.scalars(
        select(SupplyRequest).where(SupplyRequest.requesting_hospital_id == fac.id)
    ).all()

    forecast = predict_demand_supply(db, facility_id=fac.id, metric_type="bed_occupancy")
    cap_gaps = analyze_capacity_gaps(db)
    fb_insights = analyze_feedback_intelligence(db, facility_id=fac.id)
    policies = ensure_default_policies(db)
    freshness = compute_facility_freshness(fac, policies.get("hospital"))
    open_cases = db.scalars(
        select(ComplianceCase).where(ComplianceCase.facility_id == fac.id, ComplianceCase.escalation_stage != "resolved")
    ).all()
    open_penalties = db.scalars(
        select(CompliancePenalty).where(
            CompliancePenalty.facility_id == fac.id,
            CompliancePenalty.status.in_(["pending_approval", "disputed"]),
        )
    ).all()

    dept_utilization = [
        {
            "department": d.name,
            "wait_time_minutes": d.wait_time_minutes,
            "status_score": 85 if d.is_available else 20,
            "is_available": d.is_available,
        }
        for d in fac.departments
    ]

    return {
        "facility": {
            "id": str(fac.id),
            "code": fac.code,
            "name": fac.name,
            "city": fac.city,
            "address": fac.address,
            "phone": fac.phone,
            "emergency_capable": fac.emergency_capable,
            "verification_status": fac.verification_status,
            "data_freshness": format_freshness(cap.last_updated_at if cap else fac.data_updated_at)[0],
        },
        "kpis": {
            "total_beds": (cap.total_general_beds + cap.total_icu_beds) if cap else 0,
            "occupied_beds": (cap.occupied_general_beds + cap.occupied_icu_beds) if cap else 0,
            "available_beds": (cap.available_general_beds + cap.available_icu_beds) if cap else 0,
            "icu_available": cap.available_icu_beds if cap else 0,
            "icu_total": cap.total_icu_beds if cap else 0,
            "pending_bed_requests": sum(1 for b in bed_reqs if b.status in ("submitted", "under_review")),
            "emergency_requests_active": sum(1 for e in sos_reqs if e.status != "closed"),
            "open_supply_requests": sum(1 for s in supply_reqs if s.status not in ("fulfilled", "rejected")),
        },
        "bed_breakdown": [
            {
                "category": "General Beds",
                "occupied": cap.occupied_general_beds if cap else 0,
                "available": cap.available_general_beds if cap else 0,
            },
            {
                "category": "ICU Beds",
                "occupied": cap.occupied_icu_beds if cap else 0,
                "available": cap.available_icu_beds if cap else 0,
            },
            {
                "category": "Ventilators",
                "occupied": (cap.ventilator_total - cap.ventilator_available) if cap else 0,
                "available": cap.ventilator_available if cap else 0,
            },
        ],
        "department_utilization": dept_utilization,
        "demand_trend": forecast.get("historical", []) + [
            {"date": f["date"], "observed_value": None, "moving_avg_7d": None, "forecast_value": f["forecast_value"]}
            for f in forecast.get("forecast", [])
        ],
        "network_capacity_metrics": cap_gaps.get("facility_metrics", []),
        "feedback_summary": fb_insights,
        "compliance": {
            "freshness": freshness,
            "active_warnings_count": len(open_cases),
            "pending_penalties_count": len(open_penalties),
        },
    }


@router.get("/dispensary")
def get_dispensary_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "dispensary" or not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Dispensary dashboard requires an authorized dispensary operator.")

    fac = db.get(Facility, current_user.facility_id)
    if not fac:
        raise HTTPException(status_code=404, detail="Dispensary facility not found.")

    items = db.scalars(select(InventoryItem).where(InventoryItem.facility_id == fac.id)).all()
    for item in items:
        item.expiry_status = classify_expiry(item.expiry_date)
        item.stock_status = classify_stock(item.quantity, item.reorder_threshold)

    supply_reqs = db.scalars(
        select(SupplyRequest).where(
            (SupplyRequest.dispensary_id == fac.id) | (SupplyRequest.dispensary_id.is_(None))
        )
    ).all()
    demand = predict_demand_supply(db, facility_id=fac.id, metric_type="medicine_demand")
    policies = ensure_default_policies(db)
    disp_freshness = compute_facility_freshness(fac, policies.get("dispensary"))
    disp_cases = db.scalars(
        select(ComplianceCase).where(ComplianceCase.facility_id == fac.id, ComplianceCase.escalation_stage != "resolved")
    ).all()
    disp_penalties = db.scalars(
        select(CompliancePenalty).where(
            CompliancePenalty.facility_id == fac.id,
            CompliancePenalty.status.in_(["pending_approval", "disputed"]),
        )
    ).all()

    category_breakdown = {}
    for item in items:
        category_breakdown[item.category] = category_breakdown.get(item.category, 0) + item.quantity

    return {
        "facility": {
            "id": str(fac.id),
            "code": fac.code,
            "name": fac.name,
            "city": fac.city,
            "address": fac.address,
            "phone": fac.phone,
            "verification_status": fac.verification_status,
            "data_freshness": format_freshness(fac.data_updated_at)[0],
        },
        "kpis": {
            "total_batches": len(items),
            "total_units": sum(i.quantity for i in items),
            "available_batches": sum(1 for i in items if i.stock_status == "available" and i.expiry_status != "expired"),
            "low_stock_items": sum(1 for i in items if i.stock_status == "low_stock"),
            "out_of_stock_items": sum(1 for i in items if i.stock_status == "out_of_stock"),
            "expiring_soon_items": sum(1 for i in items if i.expiry_status == "expiring_soon"),
            "expired_quarantined_items": sum(1 for i in items if i.expiry_status == "expired"),
            "pending_hospital_requests": sum(1 for s in supply_reqs if s.status in ("shortage_reported", "requested", "under_review")),
        },
        "category_distribution": [
            {"category": k, "units": v} for k, v in sorted(category_breakdown.items())
        ],
        "medicine_demand_forecast": demand,
        "compliance": {
            "freshness": disp_freshness,
            "active_warnings_count": len(disp_cases),
            "pending_penalties_count": len(disp_penalties),
        },
    }
