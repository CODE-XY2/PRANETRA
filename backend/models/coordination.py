"""Patient-Hospital & Inter-Hospital coordination ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

BED_REQUEST_TYPES = ("general", "icu")
BED_REQUEST_STATUSES = ("submitted", "under_review", "confirmed", "rejected", "cancelled")
EMERGENCY_STATUSES = (
    "submitted",
    "coordination_initiated",
    "facility_reviewing",
    "acknowledged",
    "closed",
)
REFERRAL_URGENCY = ("routine", "priority", "urgent_coordination")
REFERRAL_STATUSES = ("initiated", "acknowledged", "accepted", "declined", "completed")


class BedRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bed_requests"
    __table_args__ = (
        Index("ix_bed_requests_facility_status", "facility_id", "status"),
        Index("ix_bed_requests_patient_status", "patient_id", "status"),
    )

    request_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_bed_type: Mapped[str] = mapped_column(
        Enum(*BED_REQUEST_TYPES, name="bed_request_type_enum", native_enum=False, create_constraint=True),
        default="general",
        nullable=False,
    )
    required_service: Mapped[str] = mapped_column(String(180), nullable=False)
    budget_inr: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    patient_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum(*BED_REQUEST_STATUSES, name="bed_request_status_enum", native_enum=False, create_constraint=True),
        default="submitted",
        nullable=False,
    )
    is_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hospital_response_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    patient = relationship("PatientProfile")
    facility = relationship("Facility")


class EmergencyRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "emergency_requests"
    __table_args__ = (
        Index("ix_emergency_requests_status", "status"),
        Index("ix_emergency_requests_facility", "assigned_facility_id", "status"),
    )

    sos_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    patient_location_text: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    emergency_summary: Mapped[str] = mapped_column(Text, nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    assigned_facility_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    recommended_facilities_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(*EMERGENCY_STATUSES, name="emergency_status_enum", native_enum=False, create_constraint=True),
        default="coordination_initiated",
        nullable=False,
    )
    acknowledged_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    operator_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    patient = relationship("PatientProfile")
    assigned_facility = relationship("Facility")


class Referral(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "referrals"
    __table_args__ = (
        Index("ix_referrals_from_to_status", "from_facility_id", "to_facility_id", "status"),
    )

    referral_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    from_facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    to_facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    patient_reference_label: Mapped[str] = mapped_column(String(120), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    department_needed: Mapped[str] = mapped_column(String(150), nullable=False)
    urgency_label: Mapped[str] = mapped_column(
        Enum(*REFERRAL_URGENCY, name="referral_urgency_enum", native_enum=False, create_constraint=True),
        default="priority",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        Enum(*REFERRAL_STATUSES, name="referral_status_enum", native_enum=False, create_constraint=True),
        default="initiated",
        nullable=False,
    )
    receiving_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    acknowledged_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    from_facility = relationship("Facility", foreign_keys=[from_facility_id])
    to_facility = relationship("Facility", foreign_keys=[to_facility_id])
    patient = relationship("PatientProfile")
