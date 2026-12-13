"""Facility discovery, filtering by location/department/service, freshness indicators, and detail view."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import Facility, InventoryItem
from backend.services.compliance_service import compute_facility_freshness, ensure_default_policies
from backend.services.medigrid import format_freshness
from backend.services.seed_service import classify_expiry, classify_stock

router = APIRouter(prefix="/api/facilities", tags=["Facilities"])


def _serialize_facility(
    f: Facility,
    policy=None,
    dispensary_items: Optional[list[InventoryItem]] = None,
) -> dict:
    cap = f.bed_capacity
    freshness = compute_facility_freshness(f, policy=policy)
    fresh_lbl, _ = format_freshness(cap.last_updated_at if cap else f.data_updated_at)

    medicine_summary: list[dict] = []
    stock_notice: Optional[str] = None
    if f.facility_type == "dispensary":
        if not freshness["is_stock_confirmed_available"]:
            # Prompt 8B/8E: Never display outdated stock as confirmed available when overdue (>30d)
            stock_notice = (
                "Inventory verification is overdue or unverified — stock quantities are NOT shown as confirmed available."
            )
        else:
            today = date.today()
            for item in dispensary_items or []:
                exp = classify_expiry(item.expiry_date, today)
                stk = classify_stock(item.quantity, item.reorder_threshold)
                if exp == "expired" or item.quantity <= 0:
                    continue
                medicine_summary.append({
                    "id": str(item.id),
                    "medicine_name": item.medicine_name,
                    "generic_name": item.generic_name,
                    "category": item.category,
                    "stock_status": stk,
                    "expiry_status": exp,
                    "available_units": item.quantity,
                    "unit": item.unit,
                    "last_updated_at": item.last_updated_at.isoformat(),
                })

    return {
        "id": str(f.id),
        "code": f.code,
        "name": f.name,
        "facility_type": f.facility_type,
        "city": f.city,
        "address": f.address,
        "latitude": f.latitude,
        "longitude": f.longitude,
        "phone": f.phone,
        "email": f.email,
        "emergency_capable": f.emergency_capable,
        "verification_status": f.verification_status,
        "last_verified_at": f.last_verified_at.isoformat() if f.last_verified_at else None,
        "bed_verified_at": f.bed_verified_at.isoformat() if f.bed_verified_at else None,
        "inventory_verified_at": f.inventory_verified_at.isoformat() if f.inventory_verified_at else None,
        "data_updated_at": f.data_updated_at.isoformat(),
        "data_freshness": fresh_lbl,
        "freshness_indicator": freshness,
        "is_synthetic": f.is_synthetic,
        "bed_capacity": (
            {
                "total_general_beds": cap.total_general_beds,
                "occupied_general_beds": cap.occupied_general_beds,
                "available_general_beds": cap.available_general_beds,
                "total_icu_beds": cap.total_icu_beds,
                "occupied_icu_beds": cap.occupied_icu_beds,
                "available_icu_beds": cap.available_icu_beds,
                "ventilator_total": cap.ventilator_total,
                "ventilator_available": cap.ventilator_available,
                "verification_status": cap.verification_status,
                "last_updated_at": cap.last_updated_at.isoformat(),
            }
            if cap
            else None
        ),
        "departments": [
            {
                "id": str(d.id),
                "name": d.name,
                "head_name": d.head_name,
                "opd_schedule": d.opd_schedule,
                "is_available": d.is_available,
                "wait_time_minutes": d.wait_time_minutes,
                "data_updated_at": d.data_updated_at.isoformat(),
            }
            for d in f.departments
        ],
        "services": [
            {
                "id": str(s.id),
                "service_name": s.service_name,
                "category": s.category,
                "indicative_cost_inr": float(s.indicative_cost_inr),
                "cost_source": s.cost_source,
                "cost_updated_at": s.cost_updated_at.isoformat(),
                "is_available": s.is_available,
                "department_id": str(s.department_id) if s.department_id else None,
            }
            for s in f.services
        ],
        "medicine_summary": medicine_summary,
        "stock_notice": stock_notice,
    }


@router.get("")
def list_facilities(
    facility_type: Optional[str] = Query(default=None, pattern="^(hospital|dispensary)$"),
    city: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    service: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    emergency_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    policies = ensure_default_policies(db)
    stmt = select(Facility).options(
        joinedload(Facility.bed_capacity),
        joinedload(Facility.departments),
        joinedload(Facility.services),
    )
    if facility_type:
        stmt = stmt.where(Facility.facility_type == facility_type)
    if emergency_only:
        stmt = stmt.where(Facility.emergency_capable.is_(True))

    facilities = db.scalars(stmt.order_by(Facility.name.asc())).unique().all()
    all_inv = db.scalars(select(InventoryItem)).all()
    inv_by_fac: dict[uuid.UUID, list[InventoryItem]] = {}
    for item in all_inv:
        inv_by_fac.setdefault(item.facility_id, []).append(item)

    results = []
    for f in facilities:
        if city and city.lower() not in f.city.lower() and city.lower() not in f.address.lower():
            continue
        if search:
            q = search.lower()
            med_match = any(
                q in i.medicine_name.lower() or q in i.generic_name.lower()
                for i in inv_by_fac.get(f.id, [])
                if i.expiry_status != "expired"
            )
            svc_match = any(q in s.service_name.lower() for s in f.services)
            if (
                q not in f.name.lower()
                and q not in f.city.lower()
                and q not in f.address.lower()
                and not med_match
                and not svc_match
            ):
                continue
        if department:
            if not any(department.lower() in d.name.lower() for d in f.departments):
                continue
        if service:
            sq = service.lower()
            has_svc = any(sq in s.service_name.lower() or sq in s.category.lower() for s in f.services)
            has_med = any(
                (sq in i.medicine_name.lower() or sq in i.category.lower()) and i.expiry_status != "expired"
                for i in inv_by_fac.get(f.id, [])
            )
            if not has_svc and not has_med:
                continue
        results.append(
            _serialize_facility(
                f,
                policy=policies.get(f.facility_type),
                dispensary_items=inv_by_fac.get(f.id, []),
            )
        )

    return {"count": len(results), "facilities": results}


@router.get("/{facility_id}")
def get_facility_detail(facility_id: uuid.UUID, db: Session = Depends(get_db)):
    policies = ensure_default_policies(db)
    fac = db.scalar(
        select(Facility)
        .where(Facility.id == facility_id)
        .options(
            joinedload(Facility.bed_capacity),
            joinedload(Facility.departments),
            joinedload(Facility.services),
        )
    )
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found.")
    inv_items = (
        db.scalars(select(InventoryItem).where(InventoryItem.facility_id == fac.id)).all()
        if fac.facility_type == "dispensary"
        else []
    )
    return _serialize_facility(fac, policy=policies.get(fac.facility_type), dispensary_items=inv_items)
