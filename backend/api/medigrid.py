"""MediGrid Intelligence API endpoints (/api/medigrid)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.deps import get_current_user
from backend.database import get_db
from backend.models import ComplianceCase, Facility, MediGridAlert, User
from backend.services.compliance_service import compute_facility_freshness, ensure_default_policies
from backend.services.medigrid import (
    analyze_accessibility_gaps,
    analyze_capacity_gaps,
    analyze_feedback_intelligence,
    analyze_supply_gaps,
    predict_demand_supply,
    predict_medicine_shortages,
    recommend_emergency_facilities,
)

router = APIRouter(prefix="/api/medigrid", tags=["MediGrid Intelligence"])


@router.get("/overview")
def get_medigrid_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Combined explainable briefing across all six MediGrid capabilities."""
    fac_id = current_user.facility_id if current_user.role in ("hospital", "dispensary") else None
    stored_alerts = db.scalars(
        select(MediGridAlert).order_by(MediGridAlert.created_at.desc()).limit(10)
    ).all()
    policies = ensure_default_policies(db)
    facilities = db.scalars(select(Facility)).all()
    compliance_rows = [
        {
            "facility_name": f.name,
            "facility_type": f.facility_type,
            "freshness": compute_facility_freshness(f, policies.get(f.facility_type)),
        }
        for f in facilities
    ]

    return {
        "engine": "MediGrid Intelligence",
        "capacity_gaps": analyze_capacity_gaps(db),
        "supply_gaps": analyze_supply_gaps(db, hospital_id=fac_id if current_user.role == "hospital" else None),
        "accessibility_gaps": analyze_accessibility_gaps(db),
        "demand_forecast": predict_demand_supply(
            db,
            facility_id=fac_id,
            metric_type="medicine_demand" if current_user.role == "dispensary" else "bed_occupancy",
        ),
        "medicine_shortage_predictions": predict_medicine_shortages(db),
        "emergency_recommendations": recommend_emergency_facilities(
            db,
            patient_lat=12.9716,
            patient_lng=77.5946,
            emergency_summary="Network emergency readiness overview",
        ),
        "feedback_insights": analyze_feedback_intelligence(
            db,
            facility_id=fac_id if current_user.role == "hospital" else None,
        ),
        "compliance_status": {
            "total_facilities": len(compliance_rows),
            "overdue_count": sum(1 for r in compliance_rows if r["freshness"]["is_overdue"]),
            "facilities": compliance_rows,
        },
        "stored_alerts": [
            {
                "id": str(a.id),
                "alert_type": a.alert_type,
                "severity": a.severity,
                "title": a.title,
                "what_detected": a.what_detected,
                "why_generated": a.why_generated,
                "data_freshness": a.data_freshness,
                "confidence_note": a.confidence_note,
                "suggested_human_action": a.suggested_human_action,
            }
            for a in stored_alerts
        ],
    }


@router.get("/capacity-gaps")
def get_capacity_gaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analyze_capacity_gaps(db)


@router.get("/supply-gaps")
def get_supply_gaps(
    medicine: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hosp_id = current_user.facility_id if current_user.role == "hospital" else None
    return analyze_supply_gaps(db, medicine_query=medicine, hospital_id=hosp_id)


@router.get("/accessibility-gaps")
def get_accessibility_gaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analyze_accessibility_gaps(db)


@router.get("/demand-forecast")
def get_demand_forecast(
    metric_type: str = Query(default="bed_occupancy", pattern="^(bed_occupancy|opd_visits|medicine_demand)$"),
    facility_id: Optional[uuid.UUID] = Query(default=None),
    item_name: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_fac = facility_id or (current_user.facility_id if current_user.role in ("hospital", "dispensary") else None)
    return predict_demand_supply(db, facility_id=target_fac, metric_type=metric_type, item_name=item_name)


@router.get("/emergency-suggestions")
def get_emergency_suggestions(
    lat: float = Query(default=12.9716),
    lng: float = Query(default=77.5946),
    summary: str = Query(default="Emergency coordination check"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return recommend_emergency_facilities(db, patient_lat=lat, patient_lng=lng, emergency_summary=summary)


@router.get("/feedback-insights")
def get_feedback_insights(
    facility_id: Optional[uuid.UUID] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_fac = facility_id or (current_user.facility_id if current_user.role == "hospital" else None)
    return analyze_feedback_intelligence(db, facility_id=target_fac)
