"""Export all 18 PostgreSQL ORM models and Base for Alembic discovery."""

from backend.database import Base
from backend.models.compliance import ComplianceCase, CompliancePenalty, CompliancePolicy
from backend.models.coordination import BedRequest, EmergencyRequest, Referral
from backend.models.facility import BedCapacity, Department, Facility, FacilityService
from backend.models.identity import PatientProfile, User, UserConsent
from backend.models.intelligence import (
    AuditLog,
    DemandHistory,
    Feedback,
    MediGridAlert,
    Notification,
)
from backend.models.inventory import InventoryItem, StockMovement, SupplyRequest

__all__ = [
    "Base",
    "User",
    "PatientProfile",
    "UserConsent",
    "Facility",
    "Department",
    "FacilityService",
    "BedCapacity",
    "BedRequest",
    "EmergencyRequest",
    "Referral",
    "InventoryItem",
    "StockMovement",
    "SupplyRequest",
    "Feedback",
    "DemandHistory",
    "Notification",
    "AuditLog",
    "MediGridAlert",
    "CompliancePolicy",
    "ComplianceCase",
    "CompliancePenalty",
]
