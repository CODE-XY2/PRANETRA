"""Dispensary inventory, stock movements, and hospital supply coordination ORM models."""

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
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from backend.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, utc_now

STOCK_STATUSES = ("available", "low_stock", "out_of_stock")
EXPIRY_STATUSES = ("normal", "expiring_soon", "expired")
INVENTORY_VERIFICATION = ("verified", "self_reported")
MOVEMENT_TYPES = (
    "initial_seed",
    "restock",
    "dispense",
    "transfer_out",
    "transfer_in",
    "adjustment",
    "expired_quarantine",
)
SHORTAGE_SEVERITIES = ("moderate", "high", "critical")
SUPPLY_REQUEST_STATUSES = (
    "shortage_reported",
    "requested",
    "under_review",
    "approved",
    "rejected",
    "fulfilled",
)


class InventoryItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("facility_id", "medicine_name", "batch_lot_number", name="uq_facility_med_batch"),
        Index("ix_inventory_facility_status", "facility_id", "stock_status", "expiry_status"),
        CheckConstraint("quantity >= 0", name="ck_inventory_qty_non_negative"),
        CheckConstraint("reorder_threshold >= 0", name="ck_inventory_threshold_non_negative"),
    )

    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medicine_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    generic_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    batch_lot_number: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit: Mapped[str] = mapped_column(String(40), default="units", nullable=False)
    reorder_threshold: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    stock_status: Mapped[str] = mapped_column(
        Enum(*STOCK_STATUSES, name="stock_status_enum", native_enum=False, create_constraint=True),
        default="available",
        nullable=False,
    )
    expiry_status: Mapped[str] = mapped_column(
        Enum(*EXPIRY_STATUSES, name="expiry_status_enum", native_enum=False, create_constraint=True),
        default="normal",
        nullable=False,
    )
    verification_status: Mapped[str] = mapped_column(
        Enum(*INVENTORY_VERIFICATION, name="inv_verification_enum", native_enum=False, create_constraint=True),
        default="verified",
        nullable=False,
    )
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )
    updated_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    facility = relationship("Facility")
    movements: Mapped[list["StockMovement"]] = relationship(
        back_populates="inventory_item",
        cascade="all, delete-orphan",
    )


class StockMovement(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        Index("ix_stock_movements_item_created", "inventory_item_id", "created_at"),
    )

    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("inventory_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    facility_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    movement_type: Mapped[str] = mapped_column(
        Enum(*MOVEMENT_TYPES, name="movement_type_enum", native_enum=False, create_constraint=True),
        nullable=False,
    )
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    performed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        nullable=False,
    )

    inventory_item: Mapped["InventoryItem"] = relationship(back_populates="movements")


class SupplyRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "supply_requests"
    __table_args__ = (
        Index("ix_supply_requests_hospital_status", "requesting_hospital_id", "status"),
        Index("ix_supply_requests_dispensary_status", "dispensary_id", "status"),
        CheckConstraint("requested_quantity > 0", name="ck_supply_req_qty_positive"),
    )

    request_code: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    requesting_hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
    )
    dispensary_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    medicine_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    requested_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    approved_quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shortage_severity: Mapped[str] = mapped_column(
        Enum(*SHORTAGE_SEVERITIES, name="shortage_severity_enum", native_enum=False, create_constraint=True),
        default="high",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        Enum(*SUPPLY_REQUEST_STATUSES, name="supply_req_status_enum", native_enum=False, create_constraint=True),
        default="shortage_reported",
        nullable=False,
    )
    hospital_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dispensary_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medigrid_match_explanation: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    human_verification_checked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_batch_lot: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reviewed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    requesting_hospital = relationship("Facility", foreign_keys=[requesting_hospital_id])
    dispensary = relationship("Facility", foreign_keys=[dispensary_id])
