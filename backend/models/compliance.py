"""Facility accountability, compliance policies, escalation cases, and simulated penalties."""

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
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

COMPLIANCE_FACILITY_TYPES = ("hospital", "dispensary")
ESCALATION_STAGES = (
    "compliant",
    "first_reminder",
    "second_warning",
    "final_warning",
    "penalty_proposed",
    "resolved",
)
PENALTY_STATUSES = ("pending_approval", "approved", "waived", "disputed", "dismissed")


class CompliancePolicy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "compliance_policies"
    __table_args__ = (
        CheckConstraint("verification_threshold_hours > 0", name="ck_policy_threshold_pos"),
        CheckConstraint("second_warning_grace_hours >= 0", name="ck_policy_second_grace_non_neg"),
        CheckConstraint("final_warning_grace_hours >= 0", name="ck_policy_final_grace_non_neg"),
        CheckConstraint("proposed_penalty_amount_inr >= 0", name="ck_policy_penalty_non_neg"),
    )

    facility_type: Mapped[str] = mapped_column(
        Enum(*COMPLIANCE_FACILITY_TYPES, name="compliance_facility_type_enum", native_enum=False, create_constraint=True),
        unique=True,
        nullable=False,
    )
    verification_threshold_hours: Mapped[int] = mapped_column(nullable=False)
    second_warning_grace_hours: Mapped[int] = mapped_column(nullable=False)
    final_warning_grace_hours: Mapped[int] = mapped_column(nullable=False)
    proposed_penalty_amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    auto_notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )


class ComplianceCase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "compliance_cases"
    __table_args__ = (
        UniqueConstraint("facility_id", "cycle_started_from_verified_at", name="uq_compliance_fac_cycle"),
        Index("ix_compliance_cases_fac_stage", "facility_id", "escalation_stage"),
    )

    case_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    facility_type: Mapped[str] = mapped_column(
        Enum(*COMPLIANCE_FACILITY_TYPES, name="case_facility_type_enum", native_enum=False, create_constraint=True),
        nullable=False,
    )
    cycle_started_from_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    escalation_stage: Mapped[str] = mapped_column(
        Enum(*ESCALATION_STAGES, name="escalation_stage_enum", native_enum=False, create_constraint=True),
        default="first_reminder",
        nullable=False,
    )
    overdue_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_notified_stage: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    last_notified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    facility_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    explanation_submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    facility = relationship("Facility")
    penalties: Mapped[list["CompliancePenalty"]] = relationship(
        back_populates="compliance_case",
        cascade="all, delete-orphan",
    )


class CompliancePenalty(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "compliance_penalties"
    __table_args__ = (
        CheckConstraint("proposed_amount_inr >= 0", name="ck_penalty_amount_non_neg"),
        Index("ix_compliance_penalties_fac_status", "facility_id", "status"),
    )

    penalty_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("compliance_cases.id", ondelete="CASCADE"),
        nullable=False,
    )
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    proposed_amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(*PENALTY_STATUSES, name="penalty_status_enum", native_enum=False, create_constraint=True),
        default="pending_approval",
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    facility_dispute_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    admin_decision_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_simulated_record: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    compliance_case: Mapped["ComplianceCase"] = relationship(back_populates="penalties")
    facility = relationship("Facility")
