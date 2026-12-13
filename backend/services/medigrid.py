"""MediGrid Intelligence — Central Explainable Healthcare Coordination Engine.

Implements six backend intelligence capabilities using Pandas, NumPy, and scikit-learn:
1. Capacity Gap Intelligence
2. Supply Gap Intelligence (strictly excluding expired inventory)
3. Accessibility Gap Intelligence & Affordable Hospital Matching
4. Demand-Supply Prediction (moving averages & linear statistical baseline)
5. Emergency Coordination Intelligence (non-diagnostic facility matching)
6. Feedback Intelligence (theme clustering & sentiment/concern aggregation)

Prototype Safeguards:
- Every output carries what_detected, records_analysed, why_generated, data_freshness,
  confidence_or_uncertainty, and suggested_human_action.
- Never diagnoses, prescribes, dispatches real ambulances, or executes automatic transfers.
"""

from __future__ import annotations

import math
import uuid
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.models import (
    BedCapacity,
    BedRequest,
    DemandHistory,
    Department,
    EmergencyRequest,
    Facility,
    FacilityService,
    Feedback,
    InventoryItem,
    SupplyRequest,
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def format_freshness(dt: Optional[datetime]) -> tuple[str, float]:
    """Return human-readable freshness label and freshness score (0..1)."""
    if dt is None:
        return "Timestamp unavailable", 0.25
    now = datetime.now(timezone.utc)
    ts = dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    hours = max(0.0, (now - ts).total_seconds() / 3600.0)
    if hours < 1:
        return f"{int(max(1, hours * 60))} mins ago", 1.0
    if hours < 6:
        return f"{round(hours, 1)} hours ago", 0.9
    if hours < 24:
        return f"{round(hours, 1)} hours ago", 0.72
    days = round(hours / 24.0, 1)
    return f"{days} days ago (verify directly)", 0.45


def classify_feedback_themes(text: str, category: str = "") -> list[str]:
    """Explainable keyword + category theme tagger for feedback analysis."""
    lower = text.lower()
    themes: list[str] = []
    rules = {
        "Long Waiting Times": ["wait", "delay", "queue", "slow", "hours", "rush"],
        "Medicine Availability": ["medicine", "stock", "out of stock", "pharmacy", "drug", "ors", "antibiotic", "insulin"],
        "Missing Services": ["missing", "no ", "unavailable", "oncology", "trauma", "specialist", "department"],
        "Access Difficulties": ["distance", "far", "transport", "night", "access", "travel", "outer"],
        "Affordability": ["budget", "cost", "affordable", "price", "subsidized", "expensive", "tariff"],
        "Capacity Pressure": ["occupancy", "crowded", "full", "bed", "shortage"],
        "Positive Care Experience": ["supportive", "helpful", "clean", "clear", "good", "fast", "kind"],
    }
    for label, keywords in rules.items():
        if any(kw in lower for kw in keywords):
            themes.append(label)

    cat_map = {
        "wait_time": "Long Waiting Times",
        "medicine_availability": "Medicine Availability",
        "missing_service": "Missing Services",
        "access_difficulty": "Access Difficulties",
        "affordability": "Affordability",
    }
    if category in cat_map and cat_map[category] not in themes:
        themes.append(cat_map[category])
    return themes or ["General Patient Experience"]


# ---------------------------------------------------------------------------
# 1. Capacity Gap Intelligence
# ---------------------------------------------------------------------------
def analyze_capacity_gaps(db: Session) -> dict[str, Any]:
    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(joinedload(Facility.bed_capacity))
    ).unique().all()

    pending_beds = db.scalars(
        select(BedRequest).where(BedRequest.status.in_(["submitted", "under_review"]))
    ).all()
    active_sos = db.scalars(
        select(EmergencyRequest).where(EmergencyRequest.status != "closed")
    ).all()

    pending_by_fac: Counter[uuid.UUID] = Counter(r.facility_id for r in pending_beds)
    sos_by_fac: Counter[uuid.UUID] = Counter(r.assigned_facility_id for r in active_sos if r.assigned_facility_id)

    insights: list[dict[str, Any]] = []
    hospital_metrics: list[dict[str, Any]] = []

    for h in hospitals:
        cap = h.bed_capacity
        if not cap:
            continue
        gen_pct = round((cap.occupied_general_beds / max(1, cap.total_general_beds)) * 100, 1)
        icu_pct = round((cap.occupied_icu_beds / max(1, cap.total_icu_beds)) * 100, 1)
        pending_cnt = pending_by_fac.get(h.id, 0)
        sos_cnt = sos_by_fac.get(h.id, 0)
        pressure_index = round(0.55 * gen_pct + 0.35 * icu_pct + min(10.0, (pending_cnt + sos_cnt) * 3.5), 1)
        freshness_lbl, _ = format_freshness(cap.last_updated_at)

        hospital_metrics.append({
            "facility_id": str(h.id),
            "facility_name": h.name,
            "facility_code": h.code,
            "general_occupancy_pct": gen_pct,
            "icu_occupancy_pct": icu_pct,
            "available_general_beds": cap.available_general_beds,
            "available_icu_beds": cap.available_icu_beds,
            "pending_bed_requests": pending_cnt,
            "active_sos_requests": sos_cnt,
            "pressure_index": pressure_index,
            "verification_status": cap.verification_status,
            "freshness": freshness_lbl,
        })

        if gen_pct >= 80 or icu_pct >= 80 or (pending_cnt + sos_cnt) >= 3:
            severity = "high" if (gen_pct >= 90 or icu_pct >= 90) else "warning"
            insights.append({
                "capability": "Capacity Gap Intelligence",
                "facility_id": str(h.id),
                "facility_name": h.name,
                "severity": severity,
                "what_detected": (
                    f"{h.name} is at {gen_pct}% general bed occupancy "
                    f"({cap.available_general_beds} open) and {icu_pct}% ICU occupancy "
                    f"({cap.available_icu_beds} open) with {pending_cnt} pending bed request(s) "
                    f"and {sos_cnt} active SOS coordination request(s)."
                ),
                "records_analysed": {
                    "total_general_beds": cap.total_general_beds,
                    "occupied_general_beds": cap.occupied_general_beds,
                    "total_icu_beds": cap.total_icu_beds,
                    "occupied_icu_beds": cap.occupied_icu_beds,
                    "pending_bed_requests": pending_cnt,
                    "active_sos_requests": sos_cnt,
                },
                "why_generated": (
                    "Pressure threshold (>=80% ward or ICU occupancy, or >=3 concurrent active requests) exceeded."
                ),
                "data_freshness": f"{freshness_lbl} ({cap.verification_status})",
                "confidence_or_uncertainty": "Deterministic arithmetic from reported census; actual bed turnaround depends on hospital discharge confirmation.",
                "suggested_human_action": (
                    "Hospital capacity coordinator should validate discharge queue and consider routing non-critical incoming referrals to lower-occupancy facilities."
                ),
            })

    return {
        "capability": "Capacity Gap Intelligence",
        "analysed_hospitals_count": len(hospital_metrics),
        "alerts": insights,
        "facility_metrics": sorted(hospital_metrics, key=lambda x: x["pressure_index"], reverse=True),
    }


# ---------------------------------------------------------------------------
# 2. Supply Gap Intelligence (Never includes expired stock!)
# ---------------------------------------------------------------------------
def analyze_supply_gaps(
    db: Session,
    medicine_query: Optional[str] = None,
    hospital_id: Optional[uuid.UUID] = None,
) -> dict[str, Any]:
    today = date.today()
    dispensaries = {
        f.id: f
        for f in db.scalars(select(Facility).where(Facility.facility_type == "dispensary")).all()
    }
    hospitals = {
        f.id: f
        for f in db.scalars(select(Facility).where(Facility.facility_type == "hospital")).all()
    }

    all_inventory = db.scalars(select(InventoryItem)).all()
    open_shortages = db.scalars(
        select(SupplyRequest).where(
            SupplyRequest.status.in_(["shortage_reported", "requested", "under_review"])
        )
    ).all()

    if hospital_id:
        open_shortages = [s for s in open_shortages if s.requesting_hospital_id == hospital_id]

    target_queries: list[dict[str, Any]] = []
    if medicine_query:
        ref_hosp = hospitals.get(hospital_id) if hospital_id else next(iter(hospitals.values()), None)
        target_queries.append({
            "request_id": None,
            "request_code": "AD-HOC-QUERY",
            "hospital_id": str(ref_hosp.id) if ref_hosp else None,
            "hospital_name": ref_hosp.name if ref_hosp else "Network Query",
            "hospital_lat": ref_hosp.latitude if ref_hosp else 12.9716,
            "hospital_lng": ref_hosp.longitude if ref_hosp else 77.5946,
            "medicine_name": medicine_query,
            "requested_quantity": 50,
            "shortage_severity": "moderate",
        })
    else:
        for req in open_shortages:
            hosp = hospitals.get(req.requesting_hospital_id)
            if not hosp:
                continue
            target_queries.append({
                "request_id": str(req.id),
                "request_code": req.request_code,
                "hospital_id": str(hosp.id),
                "hospital_name": hosp.name,
                "hospital_lat": hosp.latitude,
                "hospital_lng": hosp.longitude,
                "medicine_name": req.medicine_name,
                "requested_quantity": req.requested_quantity,
                "shortage_severity": req.shortage_severity,
            })

    recommendations: list[dict[str, Any]] = []
    total_expired_excluded = 0

    for target in target_queries:
        med_lower = target["medicine_name"].strip().lower()
        matches = []
        excluded_expired = 0

        for item in all_inventory:
            if item.facility_id not in dispensaries:
                continue
            if med_lower not in item.medicine_name.lower() and med_lower not in item.generic_name.lower():
                continue

            # CRITICAL SAFETY RULE: Never include expired stock in transfer recommendations
            is_expired = item.expiry_date < today or item.expiry_status == "expired"
            if is_expired:
                excluded_expired += 1
                total_expired_excluded += 1
                continue
            if item.quantity <= 0 or item.stock_status == "out_of_stock":
                continue

            disp = dispensaries[item.facility_id]
            dist_km = haversine_km(
                target["hospital_lat"],
                target["hospital_lng"],
                disp.latitude,
                disp.longitude,
            )
            freshness_lbl, freshness_score = format_freshness(item.last_updated_at)
            days_to_expiry = (item.expiry_date - today).days
            coverage_ratio = min(1.0, item.quantity / max(1, target["requested_quantity"]))
            score = round(
                (coverage_ratio * 55)
                + (max(0.0, 1.0 - dist_km / 25.0) * 30)
                + (freshness_score * 15)
                - (8 if item.expiry_status == "expiring_soon" else 0),
                1,
            )
            matches.append({
                "dispensary_id": str(disp.id),
                "dispensary_name": disp.name,
                "dispensary_code": disp.code,
                "inventory_item_id": str(item.id),
                "medicine_name": item.medicine_name,
                "batch_lot_number": item.batch_lot_number,
                "available_quantity": item.quantity,
                "unit": item.unit,
                "expiry_date": item.expiry_date.isoformat(),
                "days_to_expiry": days_to_expiry,
                "expiry_status": item.expiry_status,
                "distance_km": dist_km,
                "freshness": freshness_lbl,
                "verification_status": item.verification_status,
                "match_score": score,
            })

        matches.sort(key=lambda m: m["match_score"], reverse=True)
        recommendations.append({
            "capability": "Supply Gap Intelligence",
            "request_code": target["request_code"],
            "hospital_name": target["hospital_name"],
            "medicine_name": target["medicine_name"],
            "requested_quantity": target["requested_quantity"],
            "severity": target["shortage_severity"],
            "what_detected": (
                f"{target['hospital_name']} needs {target['requested_quantity']} units of "
                f"{target['medicine_name']}. Found {len(matches)} valid non-expired dispensary batch match(es); "
                f"excluded {excluded_expired} expired batch(es)."
            ),
            "records_analysed": {
                "dispensaries_scanned": len(dispensaries),
                "valid_matches_found": len(matches),
                "expired_batches_excluded": excluded_expired,
            },
            "why_generated": (
                "Ranked valid non-expired batches by requested quantity coverage, proximity (km), "
                "stock update freshness, and remaining shelf life."
            ),
            "data_freshness": matches[0]["freshness"] if matches else "No valid active batch found",
            "confidence_or_uncertainty": (
                "Batch suitability, cold-chain storage, and physical lot count must be verified by licensed pharmacy staff before transfer."
            ),
            "suggested_human_action": (
                "Dispensary pharmacist must inspect batch expiry/lot and explicitly approve transfer; MediGrid never executes automatic stock movement."
            ),
            "candidate_matches": matches[:5],
        })

    return {
        "capability": "Supply Gap Intelligence",
        "open_shortages_analysed": len(target_queries),
        "expired_batches_strictly_excluded": total_expired_excluded,
        "recommendations": recommendations,
    }


# ---------------------------------------------------------------------------
# 3. Accessibility Gap Intelligence & Affordable Hospital Matching
# ---------------------------------------------------------------------------
def analyze_accessibility_gaps(db: Session) -> dict[str, Any]:
    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(
            joinedload(Facility.bed_capacity),
            joinedload(Facility.departments),
            joinedload(Facility.services),
        )
    ).unique().all()

    rows = []
    alerts = []
    for h in hospitals:
        cap = h.bed_capacity
        avg_cost = float(np.mean([float(s.indicative_cost_inr) for s in h.services])) if h.services else 0.0
        min_cost = float(min(float(s.indicative_cost_inr) for s in h.services)) if h.services else 0.0
        dept_count = len([d for d in h.departments if d.is_available])
        freshness_lbl, _ = format_freshness(h.data_updated_at)

        rows.append({
            "facility_id": str(h.id),
            "facility_name": h.name,
            "city": h.city,
            "emergency_capable": h.emergency_capable,
            "active_departments": dept_count,
            "avg_indicative_cost_inr": round(avg_cost, 2),
            "min_indicative_cost_inr": round(min_cost, 2),
            "available_general_beds": cap.available_general_beds if cap else 0,
            "verification_status": h.verification_status,
            "freshness": freshness_lbl,
        })

        missing_critical = []
        dept_names = {d.name.lower() for d in h.departments}
        if not h.emergency_capable:
            missing_critical.append("24x7 Emergency Unit")
        if not any("cardio" in d or "trauma" in d for d in dept_names):
            missing_critical.append("Specialist Trauma/Cardiology")
        if cap and cap.available_icu_beds <= 1:
            missing_critical.append("Low ICU Buffer (<=1 bed)")

        if missing_critical or h.verification_status == "pending_review":
            alerts.append({
                "capability": "Accessibility Gap Intelligence",
                "facility_id": str(h.id),
                "facility_name": h.name,
                "severity": "warning" if len(missing_critical) >= 2 else "info",
                "what_detected": (
                    f"{h.name} ({h.city}) exhibits access/service coverage gaps: "
                    f"{', '.join(missing_critical) if missing_critical else 'Pending verification review'}."
                ),
                "records_analysed": {
                    "city": h.city,
                    "active_departments": dept_count,
                    "emergency_capable": h.emergency_capable,
                    "avg_indicative_cost_inr": round(avg_cost, 2),
                },
                "why_generated": (
                    "Facility lacks 24x7 emergency capability, specialist trauma/cardiology, or has <=1 available ICU bed."
                ),
                "data_freshness": f"{freshness_lbl} ({h.verification_status})",
                "confidence_or_uncertainty": "Geographic and tariff comparison uses reported prototype schedules and straight-line distance.",
                "suggested_human_action": (
                    "Coordinate inter-facility referral pathways for residents in this corridor and confirm updated service schedules."
                ),
            })

    df = pd.DataFrame(rows) if rows else pd.DataFrame()
    city_summary = []
    if not df.empty:
        grouped = df.groupby("city", as_index=False).agg(
            hospitals_count=("facility_id", "count"),
            emergency_hospitals=("emergency_capable", "sum"),
            avg_cost_inr=("avg_indicative_cost_inr", "mean"),
            open_general_beds=("available_general_beds", "sum"),
        )
        city_summary = grouped.round(2).to_dict(orient="records")

    return {
        "capability": "Accessibility Gap Intelligence",
        "city_coverage_summary": city_summary,
        "facility_access_profiles": rows,
        "alerts": alerts,
    }


def match_affordable_hospitals(
    db: Session,
    *,
    required_service: str,
    budget_inr: float,
    patient_lat: float = 12.9716,
    patient_lng: float = 77.5946,
    prefer_verified_only: bool = False,
    require_emergency: bool = False,
) -> dict[str, Any]:
    """Workflow B core engine: rank hospitals by service match, distance, affordability, availability, freshness."""
    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(
            joinedload(Facility.bed_capacity),
            joinedload(Facility.departments),
            joinedload(Facility.services),
        )
    ).unique().all()

    query_tokens = [tok for tok in required_service.lower().split() if len(tok) > 2]
    ranked: list[dict[str, Any]] = []

    for h in hospitals:
        if prefer_verified_only and h.verification_status != "verified":
            continue
        if require_emergency and not h.emergency_capable:
            continue

        cap = h.bed_capacity
        avail_beds = cap.available_general_beds if cap else 0
        avail_icu = cap.available_icu_beds if cap else 0

        # Service & department match
        matched_services = []
        for s in h.services:
            haystack = f"{s.service_name} {s.category}".lower()
            if required_service.lower() in haystack or any(t in haystack for t in query_tokens):
                matched_services.append(s)
        if not matched_services and h.services:
            matched_services = sorted(h.services, key=lambda x: float(x.indicative_cost_inr))[:1]
            exact_service_match = False
        else:
            exact_service_match = len(matched_services) > 0

        best_svc = min(matched_services, key=lambda x: float(x.indicative_cost_inr)) if matched_services else None
        indicative_cost = float(best_svc.indicative_cost_inr) if best_svc else 99999.0

        dist_km = haversine_km(patient_lat, patient_lng, h.latitude, h.longitude)
        freshness_lbl, freshness_score = format_freshness(cap.last_updated_at if cap else h.data_updated_at)

        # Transparent 100-point weighted score
        service_score = 35.0 if exact_service_match else 14.0
        if indicative_cost <= budget_inr:
            affordability_score = 25.0
            budget_status = "Within Budget"
        elif indicative_cost <= budget_inr * 1.25:
            affordability_score = 14.0
            budget_status = "Slightly Above Budget"
        else:
            affordability_score = 4.0
            budget_status = "Exceeds Budget"

        distance_score = round(max(0.0, 20.0 - dist_km * 1.1), 1)
        availability_score = round(min(12.0, (avail_beds / 4.0) + (avail_icu * 0.5)), 1)
        freshness_pts = round(freshness_score * 8.0, 1)
        total_score = round(service_score + affordability_score + distance_score + availability_score + freshness_pts, 1)

        explanation = (
            f"Service match: {'Direct match for ' + best_svc.service_name if best_svc and exact_service_match else 'Closest general capability'}. "
            f"Indicative cost INR {int(indicative_cost)} ({budget_status} vs INR {int(budget_inr)}). "
            f"Distance {dist_km} km; {avail_beds} general / {avail_icu} ICU beds reported open ({freshness_lbl})."
        )

        ranked.append({
            "facility_id": str(h.id),
            "facility_code": h.code,
            "facility_name": h.name,
            "city": h.city,
            "address": h.address,
            "phone": h.phone,
            "latitude": h.latitude,
            "longitude": h.longitude,
            "emergency_capable": h.emergency_capable,
            "verification_status": h.verification_status,
            "matched_service": best_svc.service_name if best_svc else "General Consultation",
            "indicative_cost_inr": indicative_cost,
            "cost_source": best_svc.cost_source if best_svc else "Not listed",
            "cost_updated_at": best_svc.cost_updated_at.isoformat() if best_svc else None,
            "budget_status": budget_status,
            "distance_km": dist_km,
            "available_general_beds": avail_beds,
            "available_icu_beds": avail_icu,
            "data_freshness": freshness_lbl,
            "match_score": total_score,
            "score_breakdown": {
                "service_match": service_score,
                "affordability": affordability_score,
                "proximity": distance_score,
                "availability": availability_score,
                "freshness": freshness_pts,
            },
            "explanation": explanation,
            "suggested_human_action": "Review indicative tariff details and submit a Bed Request; admission requires hospital operator confirmation.",
        })

    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    return {
        "capability": "Affordable Healthcare Matching",
        "query": {
            "required_service": required_service,
            "budget_inr": budget_inr,
            "records_evaluated": len(ranked),
        },
        "disclaimer": "Indicative costs are prototype schedule estimates; confirm final charges and bed allocation with the hospital.",
        "recommendations": ranked,
    }


# ---------------------------------------------------------------------------
# 4. Demand-Supply Prediction (Statistical Moving Average & Linear Baseline)
# ---------------------------------------------------------------------------
def predict_demand_supply(
    db: Session,
    *,
    facility_id: Optional[uuid.UUID] = None,
    metric_type: str = "bed_occupancy",
    item_name: Optional[str] = None,
) -> dict[str, Any]:
    stmt = select(DemandHistory).where(DemandHistory.metric_type == metric_type)
    if facility_id:
        stmt = stmt.where(DemandHistory.facility_id == facility_id)
    if item_name:
        stmt = stmt.where(DemandHistory.item_name == item_name)
    records = db.scalars(stmt.order_by(DemandHistory.metric_date.asc())).all()

    if not records:
        return {
            "capability": "Demand-Supply Prediction",
            "metric_type": metric_type,
            "has_sufficient_data": False,
            "historical": [],
            "forecast": [],
            "explanation": {
                "what_detected": "Insufficient historical records for baseline forecasting.",
                "records_analysed": {"points": 0},
                "why_generated": "Statistical moving averages require historical time-series observations.",
                "data_freshness": "No records found",
                "confidence_or_uncertainty": "Forecast withheld until data exists.",
                "suggested_human_action": "Ensure facility census or stock demand tracking logs are populated.",
            },
        }

    df = pd.DataFrame([
        {
            "metric_date": r.metric_date,
            "observed_value": float(r.observed_value),
            "capacity_reference": float(r.capacity_reference) if r.capacity_reference else None,
        }
        for r in records
    ])
    daily = df.groupby("metric_date", as_index=False)["observed_value"].mean().sort_values("metric_date")
    daily["ma_7d"] = daily["observed_value"].rolling(window=min(7, len(daily)), min_periods=1).mean().round(2)

    values = daily["observed_value"].to_numpy(dtype=float)
    x_idx = np.arange(len(values)).reshape(-1, 1)
    model = LinearRegression()
    model.fit(x_idx, values)
    slope = float(model.coef_[0])

    last_date = daily["metric_date"].iloc[-1]
    ma7_latest = float(daily["ma_7d"].iloc[-1])
    std_dev = float(np.std(values)) if len(values) > 1 else 0.0

    forecast_points = []
    for step in range(1, 8):
        next_day = last_date + timedelta(days=step)
        lin_pred = float(model.predict(np.array([[len(values) - 1 + step]]))[0])
        blended = round(max(0.0, 0.5 * ma7_latest + 0.5 * lin_pred), 2)
        forecast_points.append({
            "date": next_day.isoformat(),
            "forecast_value": blended,
            "lower_band": round(max(0.0, blended - std_dev), 2),
            "upper_band": round(blended + std_dev, 2),
        })

    historical_points = [
        {
            "date": row["metric_date"].isoformat(),
            "observed_value": round(float(row["observed_value"]), 2),
            "moving_avg_7d": round(float(row["ma_7d"]), 2),
        }
        for _, row in daily.iterrows()
    ]

    direction = "upward" if slope > 0.15 else ("downward" if slope < -0.15 else "stable")
    return {
        "capability": "Demand-Supply Prediction",
        "metric_type": metric_type,
        "item_name": item_name or records[0].item_name,
        "has_sufficient_data": True,
        "historical": historical_points[-21:],
        "forecast": forecast_points,
        "summary_stats": {
            "sample_days": int(len(daily)),
            "latest_observed": round(float(values[-1]), 2),
            "moving_avg_7d": round(ma7_latest, 2),
            "daily_slope": round(slope, 3),
            "trend_direction": direction,
        },
        "explanation": {
            "what_detected": (
                f"{metric_type.replace('_', ' ').title()} shows a {direction} synthetic trajectory "
                f"(7-day moving average: {round(ma7_latest, 1)}, projected 7-day average: {round(float(np.mean([p['forecast_value'] for p in forecast_points])), 1)})."
            ),
            "records_analysed": {
                "total_observations": len(records),
                "distinct_days": int(len(daily)),
                "synthetic_dataset": True,
            },
            "why_generated": "Blended 7-day moving average and ordinary least-squares linear trend baseline.",
            "data_freshness": f"Latest historical point: {last_date.isoformat()}",
            "confidence_or_uncertainty": (
                f"Prototype statistical baseline only (+-{round(std_dev, 1)} empirical spread on synthetic data). "
                "No clinical or production accuracy claim is made."
            ),
            "suggested_human_action": "Use projected demand direction alongside live ward/dispensary counts when planning staffing or buffer orders.",
        },
    }


# ---------------------------------------------------------------------------
# 5. Emergency Coordination Intelligence (Non-Diagnostic Facility Matching)
# ---------------------------------------------------------------------------
def recommend_emergency_facilities(
    db: Session,
    *,
    patient_lat: float,
    patient_lng: float,
    emergency_summary: str,
) -> dict[str, Any]:
    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(joinedload(Facility.bed_capacity), joinedload(Facility.departments))
    ).unique().all()

    summary_lower = emergency_summary.lower()
    needs_cardiac = any(w in summary_lower for w in ["chest", "cardiac", "heart", "breath"])
    needs_maternal = any(w in summary_lower for w in ["pregnan", "labor", "matern", "child", "pediatric"])
    needs_trauma = any(w in summary_lower for w in ["accident", "fracture", "bleed", "trauma", "head", "injury"])

    suggestions = []
    for h in hospitals:
        if not h.emergency_capable:
            continue
        cap = h.bed_capacity
        avail_icu = cap.available_icu_beds if cap else 0
        avail_gen = cap.available_general_beds if cap else 0
        dist_km = haversine_km(patient_lat, patient_lng, h.latitude, h.longitude)
        freshness_lbl, freshness_score = format_freshness(cap.last_updated_at if cap else h.data_updated_at)

        dept_names = " ".join(d.name.lower() for d in h.departments if d.is_available)
        spec_bonus = 0.0
        matched_dept_note = "Active 24x7 emergency coordination unit"
        if needs_cardiac and "cardio" in dept_names:
            spec_bonus = 12.0
            matched_dept_note = "Cardiology + emergency unit available"
        elif needs_maternal and ("matern" in dept_names or "pediatric" in dept_names):
            spec_bonus = 12.0
            matched_dept_note = "Maternity/Pediatric unit available"
        elif needs_trauma and ("trauma" in dept_names or "ortho" in dept_names or "neuro" in dept_names):
            spec_bonus = 12.0
            matched_dept_note = "Trauma/Orthopedic unit available"

        prox_score = max(0.0, 48.0 - dist_km * 3.0)
        cap_score = min(28.0, avail_icu * 3.0 + avail_gen * 0.35)
        ver_bonus = 10.0 if h.verification_status == "verified" else 4.0
        score = round(prox_score + cap_score + ver_bonus + (freshness_score * 10.0) + spec_bonus, 1)

        suggestions.append({
            "facility_id": str(h.id),
            "facility_code": h.code,
            "facility_name": h.name,
            "phone": h.phone,
            "address": h.address,
            "distance_km": dist_km,
            "available_icu_beds": avail_icu,
            "available_general_beds": avail_gen,
            "verification_status": h.verification_status,
            "data_freshness": freshness_lbl,
            "score": score,
            "reason": (
                f"{dist_km} km away • {avail_icu} ICU & {avail_gen} general beds reported open ({freshness_lbl}) • {matched_dept_note}."
            ),
        })

    suggestions.sort(key=lambda s: s["score"], reverse=True)
    return {
        "capability": "Emergency Coordination Intelligence",
        "disclaimer": (
            "Simulated Hackathon Coordination Tool: Identifies participating hospitals by proximity and reported capacity only. "
            "Does NOT diagnose, triage clinical severity, or dispatch real ambulances. In a real emergency call 108/112."
        ),
        "recommendations": suggestions,
    }


# ---------------------------------------------------------------------------
# 6. Feedback Intelligence (Keyword Clustering & Aggregated Insights)
# ---------------------------------------------------------------------------
def analyze_feedback_intelligence(
    db: Session,
    *,
    facility_id: Optional[uuid.UUID] = None,
) -> dict[str, Any]:
    stmt = select(Feedback).options(joinedload(Feedback.facility))
    if facility_id:
        stmt = stmt.where(Feedback.facility_id == facility_id)
    rows = db.scalars(stmt.order_by(Feedback.created_at.desc())).all()

    if not rows:
        return {
            "capability": "Feedback Intelligence",
            "total_feedback": 0,
            "average_rating": 0.0,
            "themes": [],
            "explanation": {
                "what_detected": "No patient feedback records available for analysis.",
                "records_analysed": {"feedback_count": 0},
                "why_generated": "Theme clustering requires submitted patient feedback.",
                "data_freshness": "N/A",
                "confidence_or_uncertainty": "No feedback data.",
                "suggested_human_action": "Invite patients to submit feedback after coordination workflows.",
            },
        }

    theme_counter: Counter[str] = Counter()
    theme_examples: dict[str, list[str]] = {}
    ratings = [r.rating for r in rows]

    for row in rows:
        themes = row.detected_themes_json or classify_feedback_themes(row.comment, row.category)
        for theme in themes:
            theme_counter[theme] += 1
            theme_examples.setdefault(theme, [])
            if len(theme_examples[theme]) < 2:
                fac_name = row.facility.name if row.facility else "Facility"
                theme_examples[theme].append(f"{fac_name}: \"{row.comment}\"")

    theme_summary = [
        {
            "theme": theme,
            "count": count,
            "share_pct": round((count / len(rows)) * 100, 1),
            "sample_quotes": theme_examples.get(theme, []),
        }
        for theme, count in theme_counter.most_common()
    ]

    top_concern = next(
        (t for t in theme_summary if t["theme"] != "Positive Care Experience"),
        theme_summary[0],
    )
    avg_rating = round(float(np.mean(ratings)), 2)

    return {
        "capability": "Feedback Intelligence",
        "total_feedback": len(rows),
        "average_rating": avg_rating,
        "themes": theme_summary,
        "recent_entries": [
            {
                "id": str(r.id),
                "facility_id": str(r.facility_id),
                "facility_name": r.facility.name if r.facility else "Facility",
                "rating": r.rating,
                "category": r.category,
                "comment": r.comment,
                "themes": r.detected_themes_json,
                "is_synthetic": r.is_synthetic,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows[:15]
        ],
        "explanation": {
            "what_detected": (
                f"Analysed {len(rows)} feedback entries (avg rating {avg_rating}/5). "
                f"Top operational signal: '{top_concern['theme']}' ({top_concern['count']} mentions, {top_concern['share_pct']}%)."
            ),
            "records_analysed": {
                "feedback_count": len(rows),
                "synthetic_included": any(r.is_synthetic for r in rows),
            },
            "why_generated": "Deterministic keyword-bucket theme extraction across wait time, medicine stock, missing services, access, and affordability.",
            "data_freshness": f"Latest feedback: {rows[0].created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            "confidence_or_uncertainty": "Prototype rule-based theme grouping on small sample size; manual review of comments is recommended before policy changes.",
            "suggested_human_action": f"Prioritize operational review for '{top_concern['theme']}' across flagged facilities.",
        },
    }


def predict_medicine_shortages(db: Session) -> dict[str, Any]:
    """Compare 7-day baseline medicine demand against current non-expired dispensary stock & expiry."""
    today = date.today()
    items = db.scalars(select(InventoryItem).options(joinedload(InventoryItem.facility))).all()
    history_rows = db.scalars(
        select(DemandHistory)
        .where(DemandHistory.metric_type == "medicine_demand")
        .order_by(DemandHistory.metric_date.asc())
    ).all()

    avg_daily_demand: dict[str, float] = {}
    if history_rows:
        df = pd.DataFrame([
            {"item_name": r.item_name, "val": float(r.observed_value)}
            for r in history_rows
        ])
        for name, grp in df.groupby("item_name"):
            avg_daily_demand[str(name).lower()] = round(float(grp.tail(7)["val"].mean()), 1)

    alerts = []
    for item in items:
        is_expired = item.expiry_date < today or item.expiry_status == "expired"
        is_expiring = not is_expired and item.expiry_date <= today + timedelta(days=30)
        est_daily = avg_daily_demand.get(item.medicine_name.lower(), max(4.0, item.reorder_threshold * 0.25))
        projected_7d_need = round(est_daily * 7.0, 1)

        if is_expired or item.quantity == 0 or item.quantity <= item.reorder_threshold or item.quantity < projected_7d_need or is_expiring:
            risk = "high" if (is_expired or item.quantity == 0) else "warning"
            alerts.append({
                "inventory_item_id": str(item.id),
                "facility_name": item.facility.name if item.facility else "Dispensary",
                "medicine_name": item.medicine_name,
                "batch_lot_number": item.batch_lot_number,
                "current_quantity": item.quantity,
                "projected_7d_demand": projected_7d_need,
                "expiry_date": item.expiry_date.isoformat(),
                "expiry_status": "expired" if is_expired else ("expiring_soon" if is_expiring else "normal"),
                "severity": risk,
                "basis": (
                    f"Stock {item.quantity} {item.unit} vs 7-day baseline need ~{projected_7d_need} {item.unit} "
                    f"(threshold {item.reorder_threshold}); expiry {item.expiry_date.isoformat()}."
                ),
            })

    return {
        "capability": "Medicine Shortage & Expiry Risk Prediction",
        "alerts_count": len(alerts),
        "alerts": alerts,
        "limitations": (
            "Prototype estimate using synthetic 7-day moving demand averages and static batch counts. "
            "Human pharmacist verification is required before procurement or transfer."
        ),
    }
