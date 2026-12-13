"""Hospital management endpoints: bed capacity, departments & OPD, services, and facility settings."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import record_audit_log
from backend.core.deps import get_client_ip, require_roles
from backend.database import get_db
from backend.models import BedCapacity, Department, Facility, FacilityService, User
from backend.schemas.platform import (
    BedCapacityUpdate,
    DepartmentUpdate,
    FacilitySettingsUpdate,
    ServiceCreateOrUpdate,
)
from backend.services.compliance_service import mark_facility_verified_update

router = APIRouter(prefix="/api/hospitals", tags=["Hospitals"])


def _get_operator_hospital(db: Session, user: User) -> Facility:
    if not user.facility_id:
        raise HTTPException(status_code=403, detail="Operator is not linked to a hospital facility.")
    fac = db.scalar(
        select(Facility)
        .where(Facility.id == user.facility_id, Facility.facility_type == "hospital")
        .options(
            joinedload(Facility.bed_capacity),
            joinedload(Facility.departments),
            joinedload(Facility.services),
        )
    )
    if not fac:
        raise HTTPException(status_code=404, detail="Hospital facility not found.")
    return fac


@router.get("")
def list_hospitals(db: Session = Depends(get_db)):
    hospitals = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "hospital")
        .options(joinedload(Facility.bed_capacity))
        .order_by(Facility.name.asc())
    ).unique().all()
    return {
        "hospitals": [
            {
                "id": str(h.id),
                "code": h.code,
                "name": h.name,
                "city": h.city,
                "address": h.address,
                "phone": h.phone,
                "emergency_capable": h.emergency_capable,
                "verification_status": h.verification_status,
                "available_general_beds": h.bed_capacity.available_general_beds if h.bed_capacity else 0,
                "total_general_beds": h.bed_capacity.total_general_beds if h.bed_capacity else 0,
                "available_icu_beds": h.bed_capacity.available_icu_beds if h.bed_capacity else 0,
                "total_icu_beds": h.bed_capacity.total_icu_beds if h.bed_capacity else 0,
            }
            for h in hospitals
        ]
    }


@router.put("/my-facility/beds")
def update_bed_capacity(
    payload: BedCapacityUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    if payload.occupied_general_beds + payload.available_general_beds > payload.total_general_beds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Occupied + available general beds cannot exceed total general beds.",
        )
    if payload.occupied_icu_beds + payload.available_icu_beds > payload.total_icu_beds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Occupied + available ICU beds cannot exceed total ICU beds.",
        )
    if payload.ventilator_available > payload.ventilator_total:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Available ventilators cannot exceed total ventilators.",
        )

    fac = _get_operator_hospital(db, current_user)
    cap = fac.bed_capacity
    now = datetime.now(timezone.utc)
    if cap is None:
        cap = BedCapacity(facility_id=fac.id)
        db.add(cap)

    cap.total_general_beds = payload.total_general_beds
    cap.occupied_general_beds = payload.occupied_general_beds
    cap.available_general_beds = payload.available_general_beds
    cap.total_icu_beds = payload.total_icu_beds
    cap.occupied_icu_beds = payload.occupied_icu_beds
    cap.available_icu_beds = payload.available_icu_beds
    cap.ventilator_total = payload.ventilator_total
    cap.ventilator_available = payload.ventilator_available
    cap.verification_status = payload.verification_status
    cap.reported_by_user_id = current_user.id
    cap.last_updated_at = now
    fac.data_updated_at = now
    if payload.verification_status == "verified":
        mark_facility_verified_update(
            db,
            fac=fac,
            actor_user=current_user,
            verification_status="verified",
            ip_address=get_client_ip(request),
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="BED_CAPACITY_UPDATED",
        resource_type="bed_capacity",
        resource_id=str(fac.id),
        details={
            "available_general": payload.available_general_beds,
            "available_icu": payload.available_icu_beds,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {
        "message": "Bed capacity updated and timestamped.",
        "last_updated_at": now.isoformat(),
        "verification_status": cap.verification_status,
    }


@router.post("/my-facility/departments")
def create_or_update_department(
    payload: DepartmentUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    fac = _get_operator_hospital(db, current_user)
    now = datetime.now(timezone.utc)
    dept = db.scalar(
        select(Department).where(
            Department.facility_id == fac.id,
            Department.name == payload.name.strip(),
        )
    )
    if dept is None:
        dept = Department(facility_id=fac.id, name=payload.name.strip())
        db.add(dept)

    dept.head_name = payload.head_name
    dept.opd_schedule = payload.opd_schedule.strip()
    dept.is_available = payload.is_available
    dept.wait_time_minutes = payload.wait_time_minutes
    dept.data_updated_at = now
    fac.data_updated_at = now

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="DEPARTMENT_SAVED",
        resource_type="department",
        resource_id=payload.name,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Department '{dept.name}' saved.", "id": str(dept.id)}


@router.post("/my-facility/services")
def create_or_update_service(
    payload: ServiceCreateOrUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    fac = _get_operator_hospital(db, current_user)
    now = datetime.now(timezone.utc)
    svc = db.scalar(
        select(FacilityService).where(
            FacilityService.facility_id == fac.id,
            FacilityService.service_name == payload.service_name.strip(),
        )
    )
    if svc is None:
        svc = FacilityService(facility_id=fac.id, service_name=payload.service_name.strip())
        db.add(svc)

    svc.category = payload.category.strip()
    svc.indicative_cost_inr = payload.indicative_cost_inr
    svc.department_id = payload.department_id
    svc.cost_source = payload.cost_source
    svc.cost_updated_at = now
    svc.is_available = payload.is_available
    fac.data_updated_at = now

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="SERVICE_TARIFF_SAVED",
        resource_type="facility_service",
        resource_id=payload.service_name,
        details={"indicative_cost_inr": float(payload.indicative_cost_inr)},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": f"Service '{svc.service_name}' saved.", "id": str(svc.id)}


@router.patch("/my-facility/settings")
def update_hospital_settings(
    payload: FacilitySettingsUpdate,
    request: Request,
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="No linked facility.")
    fac = db.get(Facility, current_user.facility_id)
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found.")

    now = datetime.now(timezone.utc)
    if payload.phone is not None:
        fac.phone = payload.phone
    if payload.address is not None:
        fac.address = payload.address
    if payload.emergency_capable is not None:
        fac.emergency_capable = payload.emergency_capable
    if payload.verification_status is not None:
        fac.verification_status = payload.verification_status
        if payload.verification_status == "verified":
            fac.last_verified_at = now
    fac.data_updated_at = now

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="FACILITY_SETTINGS_UPDATED",
        resource_type="facility",
        resource_id=str(fac.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Facility settings updated.", "verification_status": fac.verification_status}
