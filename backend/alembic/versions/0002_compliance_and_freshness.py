"""Add facility freshness timestamps, admin role, and compliance accountability tables.

Revision ID: 0002_compliance_and_freshness
Revises: 0001_initial_schema
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_compliance_and_freshness"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Expand user_role_enum check constraint to allow authorized platform 'admin'
    op.drop_constraint("user_role_enum", "users", type_="check")
    op.create_check_constraint(
        "user_role_enum",
        "users",
        "role IN ('patient', 'hospital', 'dispensary', 'admin')",
    )

    # 2. Add explicit freshness verification timestamps to facilities
    op.add_column("facilities", sa.Column("bed_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("facilities", sa.Column("inventory_verified_at", sa.DateTime(timezone=True), nullable=True))

    # Backfill safely from existing timestamps without discarding any rows
    op.execute(
        """
        UPDATE facilities f
        SET bed_verified_at = COALESCE(
            (SELECT bc.last_updated_at FROM bed_capacity bc WHERE bc.facility_id = f.id),
            f.last_verified_at,
            f.data_updated_at
        )
        WHERE f.facility_type = 'hospital' AND f.bed_verified_at IS NULL
        """
    )
    op.execute(
        """
        UPDATE facilities f
        SET inventory_verified_at = COALESCE(f.last_verified_at, f.data_updated_at)
        WHERE f.facility_type = 'dispensary' AND f.inventory_verified_at IS NULL
        """
    )

    # 3. Create compliance_policies
    op.create_table(
        "compliance_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "facility_type",
            sa.Enum("hospital", "dispensary", name="compliance_facility_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("verification_threshold_hours", sa.Integer(), nullable=False),
        sa.Column("second_warning_grace_hours", sa.Integer(), nullable=False),
        sa.Column("final_warning_grace_hours", sa.Integer(), nullable=False),
        sa.Column("proposed_penalty_amount_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("auto_notifications_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("facility_type", name="uq_compliance_policies_facility_type"),
        sa.CheckConstraint("verification_threshold_hours > 0", name="ck_policy_threshold_pos"),
        sa.CheckConstraint("second_warning_grace_hours >= 0", name="ck_policy_second_grace_non_neg"),
        sa.CheckConstraint("final_warning_grace_hours >= 0", name="ck_policy_final_grace_non_neg"),
        sa.CheckConstraint("proposed_penalty_amount_inr >= 0", name="ck_policy_penalty_non_neg"),
    )

    # 4. Create compliance_cases
    op.create_table(
        "compliance_cases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_code", sa.String(length=24), nullable=False),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "facility_type",
            sa.Enum("hospital", "dispensary", name="case_facility_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("cycle_started_from_verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "escalation_stage",
            sa.Enum(
                "compliant",
                "first_reminder",
                "second_warning",
                "final_warning",
                "penalty_proposed",
                "resolved",
                name="escalation_stage_enum",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
            server_default="first_reminder",
        ),
        sa.Column("overdue_hours", sa.Float(), nullable=False, server_default="0"),
        sa.Column("last_notified_stage", sa.String(length=40), nullable=True),
        sa.Column("last_notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("facility_explanation", sa.Text(), nullable=True),
        sa.Column("explanation_submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("case_code", name="uq_compliance_cases_code"),
        sa.UniqueConstraint("facility_id", "cycle_started_from_verified_at", name="uq_compliance_fac_cycle"),
    )
    op.create_index("ix_compliance_cases_case_code", "compliance_cases", ["case_code"], unique=True)
    op.create_index("ix_compliance_cases_fac_stage", "compliance_cases", ["facility_id", "escalation_stage"])

    # 5. Create compliance_penalties
    op.create_table(
        "compliance_penalties",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("penalty_code", sa.String(length=24), nullable=False),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("compliance_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("proposed_amount_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "pending_approval",
                "approved",
                "waived",
                "disputed",
                "dismissed",
                name="penalty_status_enum",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
            server_default="pending_approval",
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("facility_dispute_note", sa.Text(), nullable=True),
        sa.Column("admin_decision_note", sa.Text(), nullable=True),
        sa.Column("decided_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_simulated_record", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("penalty_code", name="uq_compliance_penalties_code"),
        sa.CheckConstraint("proposed_amount_inr >= 0", name="ck_penalty_amount_non_neg"),
    )
    op.create_index("ix_compliance_penalties_penalty_code", "compliance_penalties", ["penalty_code"], unique=True)
    op.create_index("ix_compliance_penalties_fac_status", "compliance_penalties", ["facility_id", "status"])


def downgrade() -> None:
    op.drop_table("compliance_penalties")
    op.drop_table("compliance_cases")
    op.drop_table("compliance_policies")
    op.drop_column("facilities", "inventory_verified_at")
    op.drop_column("facilities", "bed_verified_at")
    op.drop_constraint("user_role_enum", "users", type_="check")
    op.create_check_constraint("user_role_enum", "users", "role IN ('patient', 'hospital', 'dispensary')")
