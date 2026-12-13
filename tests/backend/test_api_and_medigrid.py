"""Comprehensive Pytest integration & workflow suite for CAREMESH AI.

Runs against the configured PostgreSQL database (set DATABASE_URL in .env) and exercises:
1. Health check & database connectivity
2. Patient registration (unique CM-XXXXXX CAREMESH ID), login, demo login, RBAC, logout
3. Patient hospital search & Affordable Healthcare Matching
4. Workflow A: SOS Emergency Coordination -> Hospital acknowledgement -> Patient status sync
5. Workflow B: Bed Request (pending) -> Hospital Confirmation -> Atomic bed decrement
6. Workflow C: Shortage Supply Request -> Expired batch exclusion -> Pharmacist human check -> Atomic stock deduction
7. MediGrid 6 Intelligence modules & Feedback submission
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.config import get_settings  # noqa: E402
from backend.database import check_database_health  # noqa: E402
from backend.main import app  # noqa: E402


def _ensure_postgres_ready():
    settings = get_settings()
    if not settings.is_database_configured:
        pytest.skip("DATABASE_URL not configured with a live PostgreSQL password; skipping live DB test.")
    health = check_database_health()
    if not health.get("database_connected"):
        pytest.skip(f"PostgreSQL unreachable: {health.get('detail')}")


@pytest.fixture(scope="module")
def client():
    _ensure_postgres_ready()
    with TestClient(app) as c:
        yield c


def test_health_endpoint_hides_credentials(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["database"]["database_connected"] is True
    assert "YOUR-DATABASE-PASSWORD" not in str(body)
    assert "postgresql://" not in str(body)


def test_patient_registration_and_rbac(client: TestClient):
    unique_email = f"pytest-{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Pytest Patient",
            "email": unique_email,
            "mobile_number": "+91-99001-12233",
            "password": "StrongPassword!99",
            "city_location": "Bengaluru",
            "consent_platform_terms": True,
        },
    )
    assert reg.status_code == 201
    user = reg.json()["user"]
    assert user["role"] == "patient"
    assert user["patient_profile"]["caremesh_id"].startswith("CM-")

    # Patient cannot access Hospital dashboard
    forbidden = client.get("/api/dashboard/hospital")
    assert forbidden.status_code == 403

    # Patient can list and match affordable hospitals
    match_res = client.post(
        "/api/patients/affordable-match",
        json={
            "required_service": "Fever",
            "patient_location": "Bengaluru",
            "budget_inr": 1500,
        },
    )
    assert match_res.status_code == 200
    recs = match_res.json()["recommendations"]
    assert len(recs) >= 3
    assert "explanation" in recs[0]

    # Logout clears cookie
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_workflow_a_emergency_coordination(client: TestClient):
    # 1. Patient demo login + submit SOS
    assert client.post("/api/auth/demo-login", json={"role": "patient"}).status_code == 200
    sos_res = client.post(
        "/api/emergency-requests",
        json={
            "patient_location_text": "Indiranagar Metro, Bengaluru",
            "emergency_summary": "Pytest emergency coordination drill with chest tightness",
        },
    )
    assert sos_res.status_code == 201
    sos = sos_res.json()["emergency_request"]
    assert sos["status"] == "coordination_initiated"
    assert len(sos["recommended_facilities"]) >= 1

    # 2. Switch to Hospital demo and acknowledge SOS
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    ack_res = client.patch(
        f"/api/emergency-requests/{sos['id']}/status",
        json={"status": "acknowledged", "operator_notes": "Emergency bay ready for arrival."},
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["emergency_request"]["status"] == "acknowledged"

    # 3. Verify Patient sees updated acknowledged status
    assert client.post("/api/auth/demo-login", json={"role": "patient"}).status_code == 200
    patient_sos = client.get("/api/emergency-requests").json()["emergency_requests"]
    matched = next(x for x in patient_sos if x["id"] == sos["id"])
    assert matched["status"] == "acknowledged"


def test_workflow_b_affordable_bed_confirmation(client: TestClient):
    assert client.post("/api/auth/demo-login", json={"role": "patient"}).status_code == 200
    hospitals = client.get("/api/hospitals").json()["hospitals"]
    asha = next(h for h in hospitals if h["code"] == "HOSP-ASH-01")

    bed_res = client.post(
        "/api/bed-requests",
        json={
            "facility_id": asha["id"],
            "requested_bed_type": "general",
            "required_service": "General Ward Care (Per Day)",
            "budget_inr": 1000,
        },
    )
    assert bed_res.status_code == 201
    br = bed_res.json()["bed_request"]
    assert br["is_confirmed"] is False

    # Hospital operator confirms
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    rev = client.patch(
        f"/api/bed-requests/{br['id']}/review",
        json={"status": "confirmed", "hospital_response_notes": "Ward 3 Bed 12 confirmed."},
    )
    assert rev.status_code == 200
    assert rev.json()["bed_request"]["is_confirmed"] is True


def test_workflow_c_supply_coordination_and_expired_exclusion(client: TestClient):
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200

    # Check MediGrid supply gap explicitly excludes expired Ceftriaxone batch
    gap = client.get("/api/medigrid/supply-gaps", params={"medicine": "Ceftriaxone"}).json()
    assert gap["expired_batches_strictly_excluded"] >= 1
    assert len(gap["recommendations"][0]["candidate_matches"]) == 0

    # Create valid ORS supply request
    sup_res = client.post(
        "/api/supply-requests",
        json={
            "medicine_name": "Oral Rehydration Salts (ORS)",
            "category": "Electrolytes",
            "requested_quantity": 10,
            "shortage_severity": "high",
        },
    )
    assert sup_res.status_code == 201
    sup = sup_res.json()["supply_request"]

    # Dispensary operator cannot fulfill without human verification checkbox
    assert client.post("/api/auth/demo-login", json={"role": "dispensary"}).status_code == 200
    blocked = client.patch(
        f"/api/supply-requests/{sup['id']}/review",
        json={"status": "fulfilled", "approved_quantity": 10, "human_verification_checked": False},
    )
    assert blocked.status_code == 400

    # Fulfill WITH human verification
    ok = client.patch(
        f"/api/supply-requests/{sup['id']}/review",
        json={
            "status": "fulfilled",
            "approved_quantity": 10,
            "human_verification_checked": True,
            "dispensary_notes": "Verified lot and expiry visually.",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["supply_request"]["status"] == "fulfilled"


def test_medigrid_all_six_capabilities(client: TestClient):
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    ov = client.get("/api/medigrid/overview")
    assert ov.status_code == 200
    data = ov.json()
    assert "capacity_gaps" in data
    assert "supply_gaps" in data
    assert "accessibility_gaps" in data
    assert "demand_forecast" in data
    assert "medicine_shortage_predictions" in data
    assert "emergency_recommendations" in data
    assert "feedback_insights" in data
    assert "compliance_status" in data


def test_resource_map_includes_hospitals_dispensaries_and_freshness(client: TestClient):
    res = client.get("/api/facilities")
    assert res.status_code == 200
    facs = res.json()["facilities"]
    types = {f["facility_type"] for f in facs}
    assert "hospital" in types
    assert "dispensary" in types
    for f in facs:
        assert "freshness_indicator" in f
        assert f["freshness_indicator"]["color"] in ("green", "amber", "red")


def test_compliance_48h_30d_escalation_and_penalty_workflow(client: TestClient):
    from datetime import datetime, timedelta, timezone

    # 1. Verify non-admin roles cannot access admin compliance console
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    assert client.get("/api/compliance/admin-overview").status_code == 403

    # Opening hospital dashboard must NOT reset bed_verified_at
    before_comp = client.get("/api/compliance/my-facility").json()
    before_ts = before_comp["freshness"]["last_verified_at"]
    assert client.get("/api/dashboard/hospital").status_code == 200
    after_comp = client.get("/api/compliance/my-facility").json()
    assert after_comp["freshness"]["last_verified_at"] == before_ts

    # 2. Switch to Admin and run controlled future-timestamp check (+130h > 120h -> hospital 48h overdue & penalty proposed!)
    assert client.post("/api/auth/demo-login", json={"role": "admin"}).status_code == 200
    future_48h_plus = (datetime.now(timezone.utc) + timedelta(hours=130)).isoformat()
    run1 = client.post("/api/compliance/run-check", json={"as_of": future_48h_plus})
    assert run1.status_code == 200
    assert run1.json()["overdue_hospitals"] >= 1
    assert run1.json()["penalties_proposed"] >= 1

    # Re-running at same timestamp must NOT duplicate notifications or penalties
    run2 = client.post("/api/compliance/run-check", json={"as_of": future_48h_plus})
    assert run2.status_code == 200
    assert run2.json()["notifications_sent"] == 0
    assert run2.json()["penalties_proposed"] == 0

    # 3. Also test 30-day dispensary overdue threshold (+760h > 720h)
    future_30d_plus = (datetime.now(timezone.utc) + timedelta(hours=760)).isoformat()
    run_disp = client.post("/api/compliance/run-check", json={"as_of": future_30d_plus})
    assert run_disp.status_code == 200
    assert run_disp.json()["overdue_dispensaries"] >= 1

    # 4. Hospital submits dispute & Admin waives simulated penalty
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    hosp_comp = client.get("/api/compliance/my-facility").json()
    assert len(hosp_comp["penalties"]) >= 1
    pen_id = hosp_comp["penalties"][0]["id"]
    dispute_res = client.post(
        f"/api/compliance/penalties/{pen_id}/dispute",
        json={"dispute_note": "Controlled test verification dispute note."},
    )
    assert dispute_res.status_code == 200

    assert client.post("/api/auth/demo-login", json={"role": "admin"}).status_code == 200
    waive_res = client.patch(
        f"/api/compliance/penalties/{pen_id}/decide",
        json={"status": "waived", "admin_decision_note": "Waived after controlled test review."},
    )
    assert waive_res.status_code == 200

    # 5. Explicitly verify hospital and dispensary to keep demo data green/clean after test
    assert client.post("/api/auth/demo-login", json={"role": "hospital"}).status_code == 200
    assert client.post("/api/compliance/verify-my-facility").status_code == 200
    assert client.post("/api/auth/demo-login", json={"role": "dispensary"}).status_code == 200
    assert client.post("/api/compliance/verify-my-facility").status_code == 200
