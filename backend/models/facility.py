"""Facility, department, service catalog, and bed capacity ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, utc_now

FACILITY_TYPES = ("hospital", "dispensary")
VERIFICATION_STATUSES = ("verified", "self_reported", "pending_review", "stale")


class Facility(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "facilities"
    __table_args__ = (
        Index("ix_facilities_type_city", "facility_type", "city"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    facility_type: Mapped[str] = mapped_column(
        Enum(*FACILITY_TYPES, name="facility_type_enum", native_enum=False, create_constraint=True),
        nullable=False,
        index=True,
    )
    city: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    emergency_capable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        Enum(*VERIFICATION_STATUSES, name="verification_status_enum", native_enum=False, create_constraint=True),
        default="verified",
        nullable=False,
    )
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    bed_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    inventory_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    data_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    staff_users = relationship("User", back_populates="facility", foreign_keys="User.facility_id")
    departments: Mapped[list["Department"]] = relationship(
        back_populates="facility",
        cascade="all, delete-orphan",
    )
    services: Mapped[list["FacilityService"]] = relationship(
        back_populates="facility",
        cascade="all, delete-orphan",
    )
    bed_capacity: Mapped[Optional["BedCapacity"]] = relationship(
        back_populates="facility",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Department(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("facility_id", "name", name="uq_facility_department_name"),
    )

    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    head_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    opd_schedule: Mapped[str] = mapped_column(String(180), default="Mon-Sat 09:00-17:00", nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    wait_time_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    data_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    facility: Mapped["Facility"] = relationship(back_populates="departments")
    services: Mapped[list["FacilityService"]] = relationship(back_populates="department")


class FacilityService(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "facility_services"
    __table_args__ = (
        Index("ix_facility_services_lookup", "facility_id", "category", "service_name"),
        CheckConstraint("indicative_cost_inr >= 0", name="ck_service_cost_non_negative"),
    )

    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    service_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    indicative_cost_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    cost_source: Mapped[str] = mapped_column(
        String(150),
        default="Synthetic Facility Tariff Schedule (Prototype)",
        nullable=False,
    )
    cost_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    facility: Mapped["Facility"] = relationship(back_populates="services")
    department: Mapped[Optional["Department"]] = relationship(back_populates="services")


class BedCapacity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bed_capacity"
    __table_args__ = (
        CheckConstraint("total_general_beds >= 0", name="ck_bed_total_general_non_neg"),
        CheckConstraint("occupied_general_beds >= 0", name="ck_bed_occupied_general_non_neg"),
        CheckConstraint("available_general_beds >= 0", name="ck_bed_available_general_non_neg"),
        CheckConstraint("occupied_general_beds + available_general_beds <= total_general_beds", name="ck_bed_general_sum"),
        CheckConstraint("total_icu_beds >= 0", name="ck_bed_total_icu_non_neg"),
        CheckConstraint("occupied_icu_beds >= 0", name="ck_bed_occupied_icu_non_neg"),
        CheckConstraint("available_icu_beds >= 0", name="ck_bed_available_icu_non_neg"),
        CheckConstraint("occupied_icu_beds + available_icu_beds <= total_icu_beds", name="ck_bed_icu_sum"),
        CheckConstraint("ventilator_total >= 0 AND ventilator_available >= 0 AND ventilator_available <= ventilator_total", name="ck_ventilator_bounds"),
    )

    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    total_general_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    occupied_general_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_general_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_icu_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    occupied_icu_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_icu_beds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ventilator_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ventilator_available: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        Enum(*VERIFICATION_STATUSES, name="bed_verification_status_enum", native_enum=False, create_constraint=True),
        default="verified",
        nullable=False,
    )
    reported_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    facility: Mapped["Facility"] = relationship(back_populates="bed_capacity")
