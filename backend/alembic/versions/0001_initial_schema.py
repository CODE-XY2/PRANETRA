"""Initial CAREMESH AI PostgreSQL schema (all 18 relational tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. facilities
    op.create_table(
        "facilities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column(
            "facility_type",
            sa.Enum("hospital", "dispensary", name="facility_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("address", sa.String(length=300), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("emergency_capable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "verification_status",
            sa.Enum("verified", "self_reported", "pending_review", "stale", name="verification_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("data_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_facilities_code"),
    )
    op.create_index("ix_facilities_code", "facilities", ["code"], unique=True)
    op.create_index("ix_facilities_facility_type", "facilities", ["facility_type"])
    op.create_index("ix_facilities_city", "facilities", ["city"])
    op.create_index("ix_facilities_type_city", "facilities", ["facility_type", "city"])

    # 2. users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("mobile_number", sa.String(length=32), nullable=False),
        sa.Column(
            "role",
            sa.Enum("patient", "hospital", "dispensary", name="user_role_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_role_facility", "users", ["role", "facility_id"])

    # 3. patient_profiles
    op.create_table(
        "patient_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("caremesh_id", sa.String(length=24), nullable=False),
        sa.Column("city_location", sa.String(length=150), nullable=False),
        sa.Column("preferred_language", sa.String(length=50), nullable=False, server_default="English"),
        sa.Column("emergency_contact_name", sa.String(length=150), nullable=True),
        sa.Column("emergency_contact_phone", sa.String(length=32), nullable=True),
        sa.Column("accessibility_notes", sa.Text(), nullable=True),
        sa.Column(
            "registration_mode",
            sa.Enum("digital", "assisted", name="registration_mode_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="digital",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", name="uq_patient_profiles_user_id"),
        sa.UniqueConstraint("caremesh_id", name="uq_patient_profiles_caremesh_id"),
    )
    op.create_index("ix_patient_profiles_caremesh_id", "patient_profiles", ["caremesh_id"], unique=True)

    # 4. user_consents
    op.create_table(
        "user_consents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "consent_type",
            sa.Enum("platform_terms", "coordination_data_sharing", "emergency_location_sharing", name="consent_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("granted", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("consent_version", sa.String(length=32), nullable=False, server_default="v1.0-prototype"),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.UniqueConstraint("user_id", "consent_type", name="uq_user_consent_type"),
    )
    op.create_index("ix_user_consents_user_id", "user_consents", ["user_id"])

    # 5. departments
    op.create_table(
        "departments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("head_name", sa.String(length=150), nullable=True),
        sa.Column("opd_schedule", sa.String(length=180), nullable=False, server_default="Mon-Sat 09:00-17:00"),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("wait_time_minutes", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("data_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("facility_id", "name", name="uq_facility_department_name"),
    )
    op.create_index("ix_departments_facility_id", "departments", ["facility_id"])

    # 6. facility_services
    op.create_table(
        "facility_services",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("department_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("service_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("indicative_cost_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("cost_source", sa.String(length=150), nullable=False, server_default="Synthetic Facility Tariff Schedule (Prototype)"),
        sa.Column("cost_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("indicative_cost_inr >= 0", name="ck_service_cost_non_negative"),
    )
    op.create_index("ix_facility_services_facility_id", "facility_services", ["facility_id"])
    op.create_index("ix_facility_services_lookup", "facility_services", ["facility_id", "category", "service_name"])

    # 7. bed_capacity
    op.create_table(
        "bed_capacity",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("total_general_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("occupied_general_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_general_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("occupied_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ventilator_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ventilator_available", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "verification_status",
            sa.Enum("verified", "self_reported", "pending_review", "stale", name="bed_verification_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("reported_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("facility_id", name="uq_bed_capacity_facility_id"),
        sa.CheckConstraint("total_general_beds >= 0", name="ck_bed_total_general_non_neg"),
        sa.CheckConstraint("occupied_general_beds >= 0", name="ck_bed_occupied_general_non_neg"),
        sa.CheckConstraint("available_general_beds >= 0", name="ck_bed_available_general_non_neg"),
        sa.CheckConstraint("occupied_general_beds + available_general_beds <= total_general_beds", name="ck_bed_general_sum"),
        sa.CheckConstraint("total_icu_beds >= 0", name="ck_bed_total_icu_non_neg"),
        sa.CheckConstraint("occupied_icu_beds >= 0", name="ck_bed_occupied_icu_non_neg"),
        sa.CheckConstraint("available_icu_beds >= 0", name="ck_bed_available_icu_non_neg"),
        sa.CheckConstraint("occupied_icu_beds + available_icu_beds <= total_icu_beds", name="ck_bed_icu_sum"),
        sa.CheckConstraint("ventilator_total >= 0 AND ventilator_available >= 0 AND ventilator_available <= ventilator_total", name="ck_ventilator_bounds"),
    )

    # 8. bed_requests
    op.create_table(
        "bed_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("request_code", sa.String(length=24), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patient_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "requested_bed_type",
            sa.Enum("general", "icu", name="bed_request_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="general",
        ),
        sa.Column("required_service", sa.String(length=180), nullable=False),
        sa.Column("budget_inr", sa.Numeric(10, 2), nullable=True),
        sa.Column("patient_notes", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("submitted", "under_review", "confirmed", "rejected", "cancelled", name="bed_request_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="submitted",
        ),
        sa.Column("is_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("hospital_response_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("request_code", name="uq_bed_requests_code"),
    )
    op.create_index("ix_bed_requests_request_code", "bed_requests", ["request_code"], unique=True)
    op.create_index("ix_bed_requests_facility_status", "bed_requests", ["facility_id", "status"])
    op.create_index("ix_bed_requests_patient_status", "bed_requests", ["patient_id", "status"])

    # 9. emergency_requests
    op.create_table(
        "emergency_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("sos_code", sa.String(length=24), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patient_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("patient_location_text", sa.String(length=255), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("emergency_summary", sa.Text(), nullable=False),
        sa.Column("contact_phone", sa.String(length=32), nullable=False),
        sa.Column("assigned_facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recommended_facilities_json", sa.JSON(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("submitted", "coordination_initiated", "facility_reviewing", "acknowledged", "closed", name="emergency_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="coordination_initiated",
        ),
        sa.Column("acknowledged_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("operator_notes", sa.Text(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("sos_code", name="uq_emergency_requests_code"),
    )
    op.create_index("ix_emergency_requests_sos_code", "emergency_requests", ["sos_code"], unique=True)
    op.create_index("ix_emergency_requests_status", "emergency_requests", ["status"])
    op.create_index("ix_emergency_requests_facility", "emergency_requests", ["assigned_facility_id", "status"])

    # 10. referrals
    op.create_table(
        "referrals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("referral_code", sa.String(length=24), nullable=False),
        sa.Column("from_facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("to_facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patient_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("patient_reference_label", sa.String(length=120), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("department_needed", sa.String(length=150), nullable=False),
        sa.Column(
            "urgency_label",
            sa.Enum("routine", "priority", "urgent_coordination", name="referral_urgency_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="priority",
        ),
        sa.Column(
            "status",
            sa.Enum("initiated", "acknowledged", "accepted", "declined", "completed", name="referral_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="initiated",
        ),
        sa.Column("receiving_notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("acknowledged_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("referral_code", name="uq_referrals_code"),
    )
    op.create_index("ix_referrals_referral_code", "referrals", ["referral_code"], unique=True)
    op.create_index("ix_referrals_from_to_status", "referrals", ["from_facility_id", "to_facility_id", "status"])

    # 11. inventory_items
    op.create_table(
        "inventory_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("medicine_name", sa.String(length=180), nullable=False),
        sa.Column("generic_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("batch_lot_number", sa.String(length=64), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unit", sa.String(length=40), nullable=False, server_default="units"),
        sa.Column("reorder_threshold", sa.Integer(), nullable=False, server_default="25"),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column(
            "stock_status",
            sa.Enum("available", "low_stock", "out_of_stock", name="stock_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="available",
        ),
        sa.Column(
            "expiry_status",
            sa.Enum("normal", "expiring_soon", "expired", name="expiry_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="normal",
        ),
        sa.Column(
            "verification_status",
            sa.Enum("verified", "self_reported", name="inv_verification_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("last_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("facility_id", "medicine_name", "batch_lot_number", name="uq_facility_med_batch"),
        sa.CheckConstraint("quantity >= 0", name="ck_inventory_qty_non_negative"),
        sa.CheckConstraint("reorder_threshold >= 0", name="ck_inventory_threshold_non_negative"),
    )
    op.create_index("ix_inventory_items_facility_id", "inventory_items", ["facility_id"])
    op.create_index("ix_inventory_items_medicine_name", "inventory_items", ["medicine_name"])
    op.create_index("ix_inventory_facility_status", "inventory_items", ["facility_id", "stock_status", "expiry_status"])

    # 12. stock_movements
    op.create_table(
        "stock_movements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("inventory_item_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "movement_type",
            sa.Enum("initial_seed", "restock", "dispense", "transfer_out", "transfer_in", "adjustment", "expired_quarantine", name="movement_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("quantity_delta", sa.Integer(), nullable=False),
        sa.Column("quantity_after", sa.Integer(), nullable=False),
        sa.Column("reference_type", sa.String(length=64), nullable=True),
        sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("performed_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_stock_movements_item_created", "stock_movements", ["inventory_item_id", "created_at"])

    # 13. supply_requests
    op.create_table(
        "supply_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("request_code", sa.String(length=24), nullable=False),
        sa.Column("requesting_hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dispensary_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("medicine_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("requested_quantity", sa.Integer(), nullable=False),
        sa.Column("approved_quantity", sa.Integer(), nullable=True),
        sa.Column(
            "shortage_severity",
            sa.Enum("moderate", "high", "critical", name="shortage_severity_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="high",
        ),
        sa.Column(
            "status",
            sa.Enum("shortage_reported", "requested", "under_review", "approved", "rejected", "fulfilled", name="supply_req_status_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="shortage_reported",
        ),
        sa.Column("hospital_notes", sa.Text(), nullable=True),
        sa.Column("dispensary_notes", sa.Text(), nullable=True),
        sa.Column("medigrid_match_explanation", sa.JSON(), nullable=True),
        sa.Column("human_verification_checked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verified_batch_lot", sa.String(length=64), nullable=True),
        sa.Column("requested_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewed_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("request_code", name="uq_supply_requests_code"),
        sa.CheckConstraint("requested_quantity > 0", name="ck_supply_req_qty_positive"),
    )
    op.create_index("ix_supply_requests_request_code", "supply_requests", ["request_code"], unique=True)
    op.create_index("ix_supply_requests_hospital_status", "supply_requests", ["requesting_hospital_id", "status"])
    op.create_index("ix_supply_requests_dispensary_status", "supply_requests", ["dispensary_id", "status"])

    # 14. feedback
    op.create_table(
        "feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patient_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column(
            "category",
            sa.Enum("wait_time", "medicine_availability", "missing_service", "access_difficulty", "affordability", "general_experience", name="feedback_category_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="general_experience",
        ),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("detected_themes_json", sa.JSON(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"),
    )
    op.create_index("ix_feedback_facility_created", "feedback", ["facility_id", "created_at"])

    # 15. demand_history
    op.create_table(
        "demand_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("metric_date", sa.Date(), nullable=False),
        sa.Column(
            "metric_type",
            sa.Enum("bed_occupancy", "opd_visits", "emergency_calls", "medicine_demand", name="demand_metric_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("item_name", sa.String(length=160), nullable=False, server_default="General Demand"),
        sa.Column("observed_value", sa.Float(), nullable=False),
        sa.Column("capacity_reference", sa.Float(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_demand_history_lookup", "demand_history", ["facility_id", "metric_type", "metric_date"])

    # 16. notifications
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=True),
        sa.Column("target_role", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False, server_default="coordination"),
        sa.Column("related_entity_type", sa.String(length=64), nullable=True),
        sa.Column("related_entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "is_read"])
    op.create_index("ix_notifications_facility_role", "notifications", ["facility_id", "target_role", "is_read"])

    # 17. audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_role", sa.String(length=32), nullable=False, server_default="system"),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("resource_type", sa.String(length=80), nullable=False),
        sa.Column("resource_id", sa.String(length=120), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_logs_actor_created", "audit_logs", ["actor_user_id", "created_at"])
    op.create_index("ix_audit_logs_resource", "audit_logs", ["resource_type", "resource_id"])

    # 18. medi_grid_alerts
    op.create_table(
        "medi_grid_alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "alert_type",
            sa.Enum("capacity_gap", "supply_gap", "accessibility_gap", "demand_forecast", "emergency_coordination", "feedback_insight", name="medigrid_alert_type_enum", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("facility_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=True),
        sa.Column(
            "severity",
            sa.Enum("info", "warning", "high", name="medigrid_severity_enum", native_enum=False, create_constraint=True),
            nullable=False,
            server_default="info",
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("what_detected", sa.Text(), nullable=False),
        sa.Column("records_analysed_json", sa.JSON(), nullable=False),
        sa.Column("why_generated", sa.Text(), nullable=False),
        sa.Column("data_freshness", sa.String(length=120), nullable=False),
        sa.Column("confidence_note", sa.String(length=255), nullable=False),
        sa.Column("suggested_human_action", sa.Text(), nullable=False),
        sa.Column("is_resolved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_medigrid_alerts_type_resolved", "medi_grid_alerts", ["alert_type", "is_resolved"])


def downgrade() -> None:
    for tbl in [
        "medi_grid_alerts",
        "audit_logs",
        "notifications",
        "demand_history",
        "feedback",
        "supply_requests",
        "stock_movements",
        "inventory_items",
        "referrals",
        "emergency_requests",
        "bed_requests",
        "bed_capacity",
        "facility_services",
        "departments",
        "user_consents",
        "patient_profiles",
        "users",
        "facilities",
    ]:
        op.drop_table(tbl)
