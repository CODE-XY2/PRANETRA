"""Unit tests for CAREMESH AI core logic, security, MediGrid helpers, and FastAPI routes."""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.security import (  # noqa: E402
    create_session_token,
    decode_session_token,
    generate_caremesh_id,
    hash_password,
    verify_password,
)
from backend.database import normalize_postgres_url, redact_database_target  # noqa: E402
from backend.main import app  # noqa: E402
from backend.models import Base  # noqa: E402
from backend.services.medigrid import classify_feedback_themes, haversine_km  # noqa: E402
from backend.services.seed_service import classify_expiry, classify_stock  # noqa: E402


def test_all_18_tables_registered():
    expected = {
        "users",
        "patient_profiles",
        "facilities",
        "facility_services",
        "departments",
        "bed_capacity",
        "bed_requests",
        "emergency_requests",
        "referrals",
        "inventory_items",
        "stock_movements",
        "supply_requests",
        "feedback",
        "demand_history",
        "notifications",
        "audit_logs",
        "medi_grid_alerts",
        "user_consents",
        "compliance_policies",
        "compliance_cases",
        "compliance_penalties",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_postgres_url_normalization_and_redaction():
    raw = "postgresql://postgres.bgmibqojyptahmvdgacy:SecretPass@aws-0-ap-northeast-2.pooler.supabase.com:5432/postgres"
    normalized = normalize_postgres_url(raw)
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=require" in normalized

    redacted = redact_database_target(raw)
    assert redacted["mode"] == "session_pooler"
    assert "SecretPass" not in str(redacted)


def test_password_hashing_and_jwt_cookie_tokens():
    hashed = hash_password("CareMeshDemo!2026")
    assert hashed != "CareMeshDemo!2026"
    assert verify_password("CareMeshDemo!2026", hashed) is True
    assert verify_password("wrong", hashed) is False

    token = create_session_token(user_id="user-123", role="patient")
    decoded = decode_session_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user-123"
    assert decoded["role"] == "patient"


def test_caremesh_id_and_inventory_expiry_classifiers():
    cid = generate_caremesh_id()
    assert cid.startswith("CM-")
    assert len(cid) == 9

    today = date.today()
    assert classify_expiry(today - timedelta(days=1), today) == "expired"
    assert classify_expiry(today + timedelta(days=10), today) == "expiring_soon"
    assert classify_expiry(today + timedelta(days=90), today) == "normal"

    assert classify_stock(0, 25) == "out_of_stock"
    assert classify_stock(20, 25) == "low_stock"
    assert classify_stock(50, 25) == "available"


def test_medigrid_helpers_and_fastapi_routes():
    dist = haversine_km(12.9784, 77.6408, 12.9352, 77.6245)
    assert 4.0 < dist < 6.0

    themes = classify_feedback_themes("Long queue wait and prescribed medicine was out of stock")
    assert "Long Waiting Times" in themes
    assert "Medicine Availability" in themes

    paths = set(app.openapi()["paths"].keys())
    for prefix in [
        "/api/health",
        "/api/auth/register",
        "/api/auth/login",
        "/api/auth/demo-login",
        "/api/patients/affordable-match",
        "/api/facilities",
        "/api/hospitals",
        "/api/dispensaries",
        "/api/bed-requests",
        "/api/emergency-requests",
        "/api/referrals",
        "/api/inventory",
        "/api/supply-requests",
        "/api/feedback",
        "/api/notifications",
        "/api/medigrid/overview",
        "/api/dashboard/hospital",
    ]:
        assert prefix in paths
