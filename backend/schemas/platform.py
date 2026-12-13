"""Pydantic v2 schemas for facilities, requests, inventory, MediGrid, and feedback."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, Field


class DepartmentUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    head_name: Optional[str] = Field(default=None, max_length=150)
    opd_schedule: str = Field(..., min_length=3, max_length=180)
    is_available: bool = True
    wait_time_minutes: int = Field(default=20, ge=0, le=360)


class ServiceCreateOrUpdate(BaseModel):
    service_name: str = Field(..., min_length=2, max_length=180)
    category: str = Field(..., min_length=2, max_length=100)
    indicative_cost_inr: Decimal = Field(..., ge=0)
    department_id: Optional[uuid.UUID] = None
    cost_source: str = Field(
        default="Facility-Reported Schedule (Synthetic Prototype)",
        max_length=150,
    )
    is_available: bool = True


class BedCapacityUpdate(BaseModel):
    total_general_beds: int = Field(..., ge=0)
    occupied_general_beds: int = Field(..., ge=0)
    available_general_beds: int = Field(..., ge=0)
    total_icu_beds: int = Field(..., ge=0)
    occupied_icu_beds: int = Field(..., ge=0)
    available_icu_beds: int = Field(..., ge=0)
    ventilator_total: int = Field(default=0, ge=0)
    ventilator_available: int = Field(default=0, ge=0)
    verification_status: str = Field(default="verified", pattern="^(verified|self_reported|pending_review)$")


class AffordableMatchRequest(BaseModel):
    required_service: str = Field(..., min_length=2, max_length=180)
    patient_location: str = Field(default="Bengaluru", max_length=150)
    budget_inr: float = Field(..., gt=0)
    latitude: Optional[float] = Field(default=12.9716, ge=-90, le=90)
    longitude: Optional[float] = Field(default=77.5946, ge=-180, le=180)
    prefer_verified_only: bool = False
    require_emergency: bool = False


class BedRequestCreate(BaseModel):
    facility_id: uuid.UUID
    requested_bed_type: str = Field(default="general", pattern="^(general|icu)$")
    required_service: str = Field(..., min_length=2, max_length=180)
    budget_inr: Optional[Decimal] = Field(default=None, ge=0)
    patient_notes: Optional[str] = Field(default=None, max_length=1000)


class BedRequestReview(BaseModel):
    status: str = Field(..., pattern="^(under_review|confirmed|rejected)$")
    hospital_response_notes: Optional[str] = Field(default=None, max_length=1000)


class EmergencySOSCreate(BaseModel):
    patient_location_text: str = Field(..., min_length=3, max_length=255)
    latitude: Optional[float] = Field(default=12.9716, ge=-90, le=90)
    longitude: Optional[float] = Field(default=77.5946, ge=-180, le=180)
    emergency_summary: str = Field(..., min_length=5, max_length=1200)
    contact_phone: Optional[str] = Field(default=None, max_length=32)


class EmergencyStatusUpdate(BaseModel):
    status: str = Field(
        ...,
        pattern="^(submitted|coordination_initiated|facility_reviewing|acknowledged|closed)$",
    )
    assigned_facility_id: Optional[uuid.UUID] = None
    operator_notes: Optional[str] = Field(default=None, max_length=1000)


class ReferralCreate(BaseModel):
    to_facility_id: uuid.UUID
    patient_id: Optional[uuid.UUID] = None
    patient_reference_label: str = Field(..., min_length=2, max_length=120)
    reason: str = Field(..., min_length=5, max_length=1200)
    department_needed: str = Field(..., min_length=2, max_length=150)
    urgency_label: str = Field(default="priority", pattern="^(routine|priority|urgent_coordination)$")


class ReferralStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(acknowledged|accepted|declined|completed)$")
    receiving_notes: Optional[str] = Field(default=None, max_length=1000)


class InventoryItemCreate(BaseModel):
    medicine_name: str = Field(..., min_length=2, max_length=180)
    generic_name: str = Field(..., min_length=2, max_length=180)
    category: str = Field(..., min_length=2, max_length=100)
    batch_lot_number: str = Field(..., min_length=2, max_length=64)
    quantity: int = Field(..., ge=0)
    unit: str = Field(default="units", min_length=1, max_length=40)
    reorder_threshold: int = Field(default=25, ge=0)
    expiry_date: date
    verification_status: str = Field(default="verified", pattern="^(verified|self_reported)$")


class InventoryItemUpdate(BaseModel):
    medicine_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    generic_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    quantity: Optional[int] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=40)
    reorder_threshold: Optional[int] = Field(default=None, ge=0)
    expiry_date: Optional[date] = None
    verification_status: Optional[str] = Field(default=None, pattern="^(verified|self_reported)$")
    adjustment_reason: Optional[str] = Field(default=None, max_length=300)


class SupplyRequestCreate(BaseModel):
    dispensary_id: Optional[uuid.UUID] = None
    medicine_name: str = Field(..., min_length=2, max_length=180)
    category: str = Field(default="Essential Medicines", max_length=100)
    requested_quantity: int = Field(..., gt=0, le=100000)
    shortage_severity: str = Field(default="high", pattern="^(moderate|high|critical)$")
    hospital_notes: Optional[str] = Field(default=None, max_length=1000)


class SupplyRequestReview(BaseModel):
    status: str = Field(..., pattern="^(under_review|approved|rejected|fulfilled)$")
    approved_quantity: Optional[int] = Field(default=None, ge=0)
    dispensary_notes: Optional[str] = Field(default=None, max_length=1000)
    human_verification_checked: bool = Field(default=False)
    verified_batch_lot: Optional[str] = Field(default=None, max_length=64)


class FeedbackCreate(BaseModel):
    facility_id: uuid.UUID
    rating: int = Field(..., ge=1, le=5)
    category: str = Field(
        default="general_experience",
        pattern="^(wait_time|medicine_availability|missing_service|access_difficulty|affordability|general_experience)$",
    )
    comment: str = Field(..., min_length=5, max_length=1500)


class FacilitySettingsUpdate(BaseModel):
    phone: Optional[str] = Field(default=None, max_length=32)
    address: Optional[str] = Field(default=None, max_length=300)
    emergency_capable: Optional[bool] = None
    verification_status: Optional[str] = Field(default=None, pattern="^(verified|self_reported|pending_review)$")
