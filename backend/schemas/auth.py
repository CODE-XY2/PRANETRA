"""Pydantic v2 schemas for authentication, registration, consents, and user context."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class PatientRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    mobile_number: str = Field(..., min_length=8, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    city_location: str = Field(..., min_length=2, max_length=150)
    preferred_language: str = Field(default="English", max_length=50)
    emergency_contact_name: Optional[str] = Field(default=None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(default=None, max_length=32)
    registration_mode: str = Field(default="digital", pattern="^(digital|assisted)$")
    consent_platform_terms: bool = Field(default=True)
    consent_coordination_sharing: bool = Field(default=True)
    consent_emergency_location: bool = Field(default=True)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=4, max_length=128)


class DemoLoginRequest(BaseModel):
    role: str = Field(..., pattern="^(patient|hospital|dispensary|admin)$")


class PatientProfileOut(BaseModel):
    id: uuid.UUID
    caremesh_id: str
    city_location: str
    preferred_language: str
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    accessibility_notes: Optional[str] = None
    registration_mode: str

    model_config = {"from_attributes": True}


class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    mobile_number: Optional[str] = Field(default=None, min_length=8, max_length=32)
    city_location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[str] = Field(default=None, max_length=50)
    emergency_contact_name: Optional[str] = Field(default=None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(default=None, max_length=32)
    accessibility_notes: Optional[str] = Field(default=None, max_length=500)


class FacilityBriefOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    facility_type: str
    city: str
    verification_status: str

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    mobile_number: str
    role: str
    facility_id: Optional[uuid.UUID] = None
    is_demo: bool
    last_login_at: Optional[datetime] = None
    patient_profile: Optional[PatientProfileOut] = None
    facility: Optional[FacilityBriefOut] = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    message: str
    user: UserOut
