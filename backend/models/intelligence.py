"""Feedback, historical demand, notifications, audit log, and MediGrid alerts ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, utc_now

FEEDBACK_CATEGORIES = (
    "wait_time",
    "medicine_availability",
    "missing_service",
    "access_difficulty",
    "affordability",
    "general_experience",
)
DEMAND_METRIC_TYPES = ("bed_occupancy", "opd_visits", "emergency_calls", "medicine_demand")
ALERT_TYPES = (
    "capacity_gap",
    "supply_gap",
    "accessibility_gap",
    "demand_forecast",
    "emergency_coordination",
    "feedback_insight",
)
ALERT_SEVERITIES = ("info", "warning", "high")


class Feedback(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"),
        Index("ix_feedback_facility_created", "facility_id", "created_at"),
    )

    patient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(
        Enum(*FEEDBACK_CATEGORIES, name="feedback_category_enum", native_enum=False, create_constraint=True),
        default="general_experience",
        nullable=False,
    )
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    detected_themes_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    patient = relationship("PatientProfile")
    facility = relationship("Facility")


class DemandHistory(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "demand_history"
    __table_args__ = (
        Index("ix_demand_history_lookup", "facility_id", "metric_type", "metric_date"),
    )

    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    metric_type: Mapped[str] = mapped_column(
        Enum(*DEMAND_METRIC_TYPES, name="demand_metric_type_enum", native_enum=False, create_constraint=True),
        nullable=False,
    )
    item_name: Mapped[str] = mapped_column(String(160), default="General Demand", nullable=False)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    capacity_reference: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    facility = relationship("Facility")


class Notification(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "is_read"),
        Index("ix_notifications_facility_role", "facility_id", "target_role", "is_read"),
    )

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
    )
    facility_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=True,
    )
    target_role: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="coordination", nullable=False)
    related_entity_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    related_entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )


class AuditLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_actor_created", "actor_user_id", "created_at"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
    )

    actor_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_role: Mapped[str] = mapped_column(String(32), default="system", nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(120), nullable=False)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )


class MediGridAlert(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "medi_grid_alerts"
    __table_args__ = (
        Index("ix_medigrid_alerts_type_resolved", "alert_type", "is_resolved"),
    )

    alert_type: Mapped[str] = mapped_column(
        Enum(*ALERT_TYPES, name="medigrid_alert_type_enum", native_enum=False, create_constraint=True),
        nullable=False,
    )
    facility_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=True,
    )
    severity: Mapped[str] = mapped_column(
        Enum(*ALERT_SEVERITIES, name="medigrid_severity_enum", native_enum=False, create_constraint=True),
        default="info",
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    what_detected: Mapped[str] = mapped_column(Text, nullable=False)
    records_analysed_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    why_generated: Mapped[str] = mapped_column(Text, nullable=False)
    data_freshness: Mapped[str] = mapped_column(String(120), nullable=False)
    confidence_note: Mapped[str] = mapped_column(String(255), nullable=False)
    suggested_human_action: Mapped[str] = mapped_column(Text, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    facility = relationship("Facility")
