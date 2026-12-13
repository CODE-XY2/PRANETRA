"""Idempotent synthetic database seeding for Health Hackathon 3.0."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.security import hash_password
from backend.models import (
    AuditLog,
    BedCapacity,
    BedRequest,
    DemandHistory,
    Department,
    EmergencyRequest,
    Facility,
    FacilityService,
    Feedback,
    InventoryItem,
    MediGridAlert,
    Notification,
    PatientProfile,
    Referral,
    StockMovement,
    SupplyRequest,
    User,
    UserConsent,
)

DEMO_CREDENTIALS = {
    "patient": {
        "email": "patient@caremesh.demo",
        "password": "CareMeshPatient!2026",
        "role": "patient",
        "caremesh_id": "CM-248910",
        "name": "Ananya Sharma (Demo Patient)",
    },
    "hospital": {
        "email": "hospital@caremesh.demo",
        "password": "CareMeshHospital!2026",
        "role": "hospital",
        "facility_code": "HOSP-ASH-01",
        "name": "Dr. Vikram Nair (Asha Community Hospital)",
    },
    "dispensary": {
        "email": "dispensary@caremesh.demo",
        "password": "CareMeshDispensary!2026",
        "role": "dispensary",
        "facility_code": "DISP-CEN-01",
        "name": "Meera Iyer (CareMesh Central Dispensary)",
    },
    "admin": {
        "email": "admin@caremesh.demo",
        "password": "CareMeshAdmin!2026",
        "role": "admin",
        "name": "Platform Compliance Administrator",
    },
}


def classify_expiry(expiry_date: date, today: date | None = None) -> str:
    ref = today or date.today()
    if expiry_date < ref:
        return "expired"
    if expiry_date <= ref + timedelta(days=30):
        return "expiring_soon"
    return "normal"


def classify_stock(quantity: int, reorder_threshold: int) -> str:
    if quantity <= 0:
        return "out_of_stock"
    if quantity <= reorder_threshold:
        return "low_stock"
    return "available"


def seed_database(db: Session) -> Dict[str, int]:
    """Idempotently populate 5 hospitals, 3 dispensaries, demo accounts, inventory, and history."""
    now = datetime.now(timezone.utc)
    today = date.today()
    summary: Dict[str, int] = {
        "facilities": 0,
        "users": 0,
        "departments": 0,
        "services": 0,
        "inventory_items": 0,
        "requests_created": 0,
        "demand_points": 0,
        "feedback_rows": 0,
    }

    facility_specs = [
        # 5 Hospitals
        {
            "code": "HOSP-ASH-01",
            "name": "Asha Community General Hospital",
            "facility_type": "hospital",
            "city": "Bengaluru",
            "address": "14 CMH Road, Indiranagar, Bengaluru",
            "latitude": 12.9784,
            "longitude": 77.6408,
            "phone": "+91-80-4100-1101",
            "email": "ops@asha-hospital.caremesh.demo",
            "emergency_capable": True,
            "verification_status": "verified",
            "hours_old": 1,
            "beds": (120, 82, 38, 16, 10, 6, 12, 5),
            "departments": [
                ("General Medicine", "Dr. Kavita Rao", "Mon-Sat 08:30-18:00", True, 18),
                ("Cardiology", "Dr. Rajesh Kulkarni", "Mon-Fri 09:00-17:00", True, 25),
                ("Emergency & Trauma", "Dr. Sanjay Menon", "24x7 Coordination Unit", True, 10),
                ("Orthopedics", "Dr. Neha Verma", "Mon-Sat 10:00-16:00", True, 30),
            ],
            "services": [
                ("General Ward Care (Per Day)", "Inpatient", 950, "General Medicine"),
                ("Emergency Triage & Stabilization", "Emergency", 600, "Emergency & Trauma"),
                ("ECG & Cardiac Screening", "Cardiology", 450, "Cardiology"),
                ("Fracture Plaster & X-Ray", "Orthopedics", 1100, "Orthopedics"),
                ("Dengue & Fever Panel", "Diagnostics", 550, "General Medicine"),
            ],
        },
        {
            "code": "HOSP-NAV-02",
            "name": "Navjeevan Metro Trauma & Heart Centre",
            "facility_type": "hospital",
            "city": "Bengaluru",
            "address": "88 80 Feet Road, Koramangala, Bengaluru",
            "latitude": 12.9352,
            "longitude": 77.6245,
            "phone": "+91-80-4100-2202",
            "email": "ops@navjeevan-metro.caremesh.demo",
            "emergency_capable": True,
            "verification_status": "verified",
            "hours_old": 2,
            "beds": (150, 139, 11, 24, 22, 2, 18, 2),
            "departments": [
                ("Emergency & Trauma", "Dr. Arjun Sen", "24x7 Trauma Desk", True, 15),
                ("Cardiology", "Dr. Meenakshi Iyer", "Mon-Sat 08:00-20:00", True, 35),
                ("Neurosurgery", "Dr. Pranav Joshi", "Mon-Sat 09:00-17:00", True, 40),
            ],
            "services": [
                ("Cardiac ICU Monitoring (Per Day)", "Critical Care", 6800, "Cardiology"),
                ("Emergency Triage & Stabilization", "Emergency", 1800, "Emergency & Trauma"),
                ("Angiography Screening", "Cardiology", 8500, "Cardiology"),
                ("CT Neuro Trauma Scan", "Neurosurgery", 4200, "Neurosurgery"),
            ],
        },
        {
            "code": "HOSP-SUK-03",
            "name": "Sukriti Maternal & Family Care Hospital",
            "facility_type": "hospital",
            "city": "Bengaluru",
            "address": "22 4th Block Main, Jayanagar, Bengaluru",
            "latitude": 12.9250,
            "longitude": 77.5938,
            "phone": "+91-80-4100-3303",
            "email": "ops@sukriti-care.caremesh.demo",
            "emergency_capable": True,
            "verification_status": "verified",
            "hours_old": 3,
            "beds": (90, 56, 34, 12, 7, 5, 8, 4),
            "departments": [
                ("Maternity & Obstetrics", "Dr. Shalini Deshmukh", "24x7 Labor & OPD", True, 15),
                ("Pediatrics", "Dr. Rohan Kapoor", "Mon-Sat 09:00-18:00", True, 20),
                ("General Medicine", "Dr. Farida Begum", "Mon-Sat 09:00-16:00", True, 15),
            ],
            "services": [
                ("Normal Delivery Package", "Maternity", 7500, "Maternity & Obstetrics"),
                ("Pediatric OPD Consultation", "Pediatrics", 300, "Pediatrics"),
                ("Maternal Ultrasound Scan", "Diagnostics", 800, "Maternity & Obstetrics"),
                ("General Ward Care (Per Day)", "Inpatient", 1100, "General Medicine"),
            ],
        },
        {
            "code": "HOSP-JAN-04",
            "name": "Janata Seva Affordable Care Centre",
            "facility_type": "hospital",
            "city": "Bengaluru",
            "address": "5 Tumkur Road Junction, Yeshwanthpur, Bengaluru",
            "latitude": 13.0285,
            "longitude": 77.5409,
            "phone": "+91-80-4100-4404",
            "email": "ops@janata-seva.caremesh.demo",
            "emergency_capable": True,
            "verification_status": "self_reported",
            "hours_old": 5,
            "beds": (100, 62, 38, 10, 5, 5, 6, 3),
            "departments": [
                ("General Medicine", "Dr. Suresh Patil", "Mon-Sat 08:00-17:00", True, 22),
                ("Fever & Infectious Care", "Dr. Lakshmi Narayanan", "Mon-Sun 08:00-20:00", True, 18),
                ("Diagnostics Lab", "Dr. Anita Thomas", "Mon-Sat 07:00-19:00", True, 12),
            ],
            "services": [
                ("Subsidized General Bed (Per Day)", "Inpatient", 450, "General Medicine"),
                ("Fever & Infectious Screening", "Diagnostics", 250, "Fever & Infectious Care"),
                ("Emergency Triage & Stabilization", "Emergency", 350, "General Medicine"),
                ("Dialysis Session (Subsidized)", "Nephrology", 1200, "General Medicine"),
            ],
        },
        {
            "code": "HOSP-KAV-05",
            "name": "Kaveri Peri-Urban Outreach Hospital",
            "facility_type": "hospital",
            "city": "Bengaluru North",
            "address": "109 Airport Bypass Road, Yelahanka, Bengaluru",
            "latitude": 13.1007,
            "longitude": 77.5963,
            "phone": "+91-80-4100-5505",
            "email": "ops@kaveri-outreach.caremesh.demo",
            "emergency_capable": False,
            "verification_status": "pending_review",
            "hours_old": 14,
            "beds": (70, 64, 6, 8, 7, 1, 4, 1),
            "departments": [
                ("Primary Care OPD", "Dr. Mohan Gowda", "Mon-Sat 09:00-15:00", True, 38),
                ("Community Pediatrics", "Dr. Deepa Shetty", "Mon-Fri 09:00-14:00", True, 28),
            ],
            "services": [
                ("Primary OPD Consultation", "Primary Care", 200, "Primary Care OPD"),
                ("General Ward Care (Per Day)", "Inpatient", 650, "Primary Care OPD"),
                ("Child Immunization & Checkup", "Pediatrics", 150, "Community Pediatrics"),
            ],
        },
        # 3 Dispensaries
        {
            "code": "DISP-CEN-01",
            "name": "CareMesh Central Jan Aushadhi Dispensary",
            "facility_type": "dispensary",
            "city": "Bengaluru",
            "address": "42 Barton Annexe, MG Road, Bengaluru",
            "latitude": 12.9756,
            "longitude": 77.6066,
            "phone": "+91-80-4200-1001",
            "email": "stock@central-disp.caremesh.demo",
            "emergency_capable": False,
            "verification_status": "verified",
            "hours_old": 1,
        },
        {
            "code": "DISP-SOU-02",
            "name": "South Corridor Essential Pharmacy Depot",
            "facility_type": "dispensary",
            "city": "Bengaluru",
            "address": "18 Outer Ring Road, BTM Layout, Bengaluru",
            "latitude": 12.9166,
            "longitude": 77.6101,
            "phone": "+91-80-4200-2002",
            "email": "stock@south-depot.caremesh.demo",
            "emergency_capable": False,
            "verification_status": "verified",
            "hours_old": 2,
        },
        {
            "code": "DISP-NOR-03",
            "name": "North Horizon Community Dispensary",
            "facility_type": "dispensary",
            "city": "Bengaluru North",
            "address": "77 Bellary Road, Hebbal, Bengaluru",
            "latitude": 13.0358,
            "longitude": 77.5970,
            "phone": "+91-80-4200-3003",
            "email": "stock@north-horizon.caremesh.demo",
            "emergency_capable": False,
            "verification_status": "self_reported",
            "hours_old": 4,
        },
    ]

    facilities_by_code: dict[str, Facility] = {}
    for spec in facility_specs:
        fac = db.scalar(select(Facility).where(Facility.code == spec["code"]))
        if fac is None:
            fac = Facility(
                code=spec["code"],
                name=spec["name"],
                facility_type=spec["facility_type"],
                city=spec["city"],
                address=spec["address"],
                latitude=spec["latitude"],
                longitude=spec["longitude"],
                phone=spec["phone"],
                email=spec["email"],
                emergency_capable=spec["emergency_capable"],
                verification_status=spec["verification_status"],
                last_verified_at=now - timedelta(hours=spec["hours_old"]),
                data_updated_at=now - timedelta(hours=spec["hours_old"]),
                is_synthetic=True,
            )
            db.add(fac)
            db.flush()
            summary["facilities"] += 1
        facilities_by_code[spec["code"]] = fac

        if spec["facility_type"] == "hospital":
            dept_map: dict[str, Department] = {}
            for dept_name, head_name, schedule, avail, wait_m in spec["departments"]:
                dept = db.scalar(
                    select(Department).where(
                        Department.facility_id == fac.id,
                        Department.name == dept_name,
                    )
                )
                if dept is None:
                    dept = Department(
                        facility_id=fac.id,
                        name=dept_name,
                        head_name=head_name,
                        opd_schedule=schedule,
                        is_available=avail,
                        wait_time_minutes=wait_m,
                        data_updated_at=now - timedelta(hours=spec["hours_old"]),
                    )
                    db.add(dept)
                    db.flush()
                    summary["departments"] += 1
                dept_map[dept_name] = dept

            for svc_name, cat, cost, dept_ref in spec["services"]:
                svc = db.scalar(
                    select(FacilityService).where(
                        FacilityService.facility_id == fac.id,
                        FacilityService.service_name == svc_name,
                    )
                )
                if svc is None:
                    svc = FacilityService(
                        facility_id=fac.id,
                        department_id=dept_map[dept_ref].id if dept_ref in dept_map else None,
                        service_name=svc_name,
                        category=cat,
                        indicative_cost_inr=Decimal(str(cost)),
                        cost_source="Synthetic Hospital Tariff Schedule (Prototype)",
                        cost_updated_at=now - timedelta(days=2),
                        is_available=True,
                    )
                    db.add(svc)
                    summary["services"] += 1

            cap = db.scalar(select(BedCapacity).where(BedCapacity.facility_id == fac.id))
            if cap is None:
                tg, og, ag, ti, oi, ai, vt, va = spec["beds"]
                cap = BedCapacity(
                    facility_id=fac.id,
                    total_general_beds=tg,
                    occupied_general_beds=og,
                    available_general_beds=ag,
                    total_icu_beds=ti,
                    occupied_icu_beds=oi,
                    available_icu_beds=ai,
                    ventilator_total=vt,
                    ventilator_available=va,
                    verification_status=spec["verification_status"],
                    last_updated_at=now - timedelta(hours=spec["hours_old"]),
                )
                db.add(cap)

    db.flush()

    # Seed Demo Users & Consents
    users_by_email: dict[str, User] = {}
    user_specs = [
        (
            DEMO_CREDENTIALS["patient"]["email"],
            DEMO_CREDENTIALS["patient"]["password"],
            "Ananya Sharma",
            "+91-98450-11223",
            "patient",
            None,
        ),
        (
            DEMO_CREDENTIALS["hospital"]["email"],
            DEMO_CREDENTIALS["hospital"]["password"],
            "Dr. Vikram Nair",
            "+91-80-4100-1199",
            "hospital",
            facilities_by_code["HOSP-ASH-01"].id,
        ),
        (
            "ops@navjeevan-metro.caremesh.demo",
            DEMO_CREDENTIALS["hospital"]["password"],
            "Dr. Arjun Sen",
            "+91-80-4100-2299",
            "hospital",
            facilities_by_code["HOSP-NAV-02"].id,
        ),
        (
            DEMO_CREDENTIALS["dispensary"]["email"],
            DEMO_CREDENTIALS["dispensary"]["password"],
            "Meera Iyer",
            "+91-80-4200-1099",
            "dispensary",
            facilities_by_code["DISP-CEN-01"].id,
        ),
        (
            DEMO_CREDENTIALS["admin"]["email"],
            DEMO_CREDENTIALS["admin"]["password"],
            "Platform Compliance Administrator",
            "+91-80-4000-0001",
            "admin",
            None,
        ),
    ]

    for email, raw_pw, full_name, mobile, role, fac_id in user_specs:
        usr = db.scalar(select(User).where(User.email == email))
        if usr is None:
            usr = User(
                email=email,
                password_hash=hash_password(raw_pw),
                full_name=full_name,
                mobile_number=mobile,
                role=role,
                facility_id=fac_id,
                is_active=True,
                is_demo=True,
            )
            db.add(usr)
            db.flush()
            summary["users"] += 1

            for ctype in ("platform_terms", "coordination_data_sharing", "emergency_location_sharing"):
                db.add(
                    UserConsent(
                        user_id=usr.id,
                        consent_type=ctype,
                        granted=True,
                        consent_version="v1.0-prototype",
                    )
                )
        users_by_email[email] = usr

    # Patient profile for demo patient
    demo_patient_user = users_by_email[DEMO_CREDENTIALS["patient"]["email"]]
    patient_profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == demo_patient_user.id))
    if patient_profile is None:
        patient_profile = PatientProfile(
            user_id=demo_patient_user.id,
            caremesh_id="CM-248910",
            city_location="Indiranagar, Bengaluru",
            preferred_language="English",
            emergency_contact_name="Rohan Sharma",
            emergency_contact_phone="+91-98450-99881",
            accessibility_notes="Prefers ground-floor OPD access",
            registration_mode="digital",
        )
        db.add(patient_profile)
        db.flush()

    # Seed Dispensary Inventories (valid, low-stock, expiring soon, expired)
    disp_user = users_by_email[DEMO_CREDENTIALS["dispensary"]["email"]]
    inventory_specs = [
        ("DISP-CEN-01", "Amoxicillin 500mg Capsules", "Amoxicillin", "Antibiotics", "LOT-AMX-26A", 420, "strips", 80, today + timedelta(days=240)),
        ("DISP-CEN-01", "Ringer Lactate IV 500ml", "Compound Sodium Lactate", "IV Fluids", "LOT-RL-26B", 260, "bottles", 60, today + timedelta(days=190)),
        ("DISP-CEN-01", "Paracetamol IV 100ml", "Acetaminophen", "Analgesics", "LOT-PCM-26C", 55, "vials", 60, today + timedelta(days=18)),
        ("DISP-CEN-01", "Insulin Glargine 100IU", "Insulin Glargine", "Endocrinology", "LOT-INS-26D", 95, "pens", 25, today + timedelta(days=15)),
        ("DISP-CEN-01", "Oral Rehydration Salts (ORS)", "Sodium Chloride + Dextrose", "Electrolytes", "LOT-ORS-26E", 680, "sachets", 100, today + timedelta(days=320)),
        ("DISP-CEN-01", "Ceftriaxone 1g Injection", "Ceftriaxone", "Antibiotics", "LOT-CEF-24X", 45, "vials", 30, today - timedelta(days=14)),  # Expired! Must be excluded from transfer matching
        ("DISP-SOU-02", "Atropine Sulphate 0.6mg", "Atropine", "Emergency Cardiac", "LOT-ATR-26S", 140, "ampoules", 35, today + timedelta(days=210)),
        ("DISP-SOU-02", "Ringer Lactate IV 500ml", "Compound Sodium Lactate", "IV Fluids", "LOT-RL-26S", 190, "bottles", 50, today + timedelta(days=165)),
        ("DISP-SOU-02", "Salbutamol Inhaler 100mcg", "Salbutamol", "Respiratory", "LOT-SAL-26S", 18, "inhalers", 30, today + timedelta(days=20)),
        ("DISP-NOR-03", "Oral Rehydration Salts (ORS)", "Sodium Chloride + Dextrose", "Electrolytes", "LOT-ORS-26N", 310, "sachets", 80, today + timedelta(days=280)),
        ("DISP-NOR-03", "Amoxicillin 500mg Capsules", "Amoxicillin", "Antibiotics", "LOT-AMX-26N", 160, "strips", 50, today + timedelta(days=150)),
        ("DISP-NOR-03", "Azithromycin 500mg Tablets", "Azithromycin", "Antibiotics", "LOT-AZI-26N", 0, "strips", 40, today + timedelta(days=120)),
    ]

    for fac_code, med_name, generic, cat, lot, qty, unit, thresh, exp_date in inventory_specs:
        fac = facilities_by_code[fac_code]
        inv = db.scalar(
            select(InventoryItem).where(
                InventoryItem.facility_id == fac.id,
                InventoryItem.medicine_name == med_name,
                InventoryItem.batch_lot_number == lot,
            )
        )
        if inv is None:
            inv = InventoryItem(
                facility_id=fac.id,
                medicine_name=med_name,
                generic_name=generic,
                category=cat,
                batch_lot_number=lot,
                quantity=qty,
                unit=unit,
                reorder_threshold=thresh,
                expiry_date=exp_date,
                stock_status=classify_stock(qty, thresh),
                expiry_status=classify_expiry(exp_date, today),
                verification_status="verified",
                last_updated_at=now - timedelta(hours=1),
                updated_by_user_id=disp_user.id,
            )
            db.add(inv)
            db.flush()
            summary["inventory_items"] += 1
            db.add(
                StockMovement(
                    inventory_item_id=inv.id,
                    facility_id=fac.id,
                    movement_type="expired_quarantine" if inv.expiry_status == "expired" else "initial_seed",
                    quantity_delta=qty,
                    quantity_after=qty,
                    reference_type="seed",
                    notes="Initial synthetic inventory record (Health Hackathon 3.0)",
                    performed_by_user_id=disp_user.id,
                )
            )

    # Seed sample coordination requests (Workflows A, B, C) if absent
    hosp_user = users_by_email[DEMO_CREDENTIALS["hospital"]["email"]]
    asha = facilities_by_code["HOSP-ASH-01"]
    navjeevan = facilities_by_code["HOSP-NAV-02"]
    janata = facilities_by_code["HOSP-JAN-04"]
    disp_cen = facilities_by_code["DISP-CEN-01"]

    if db.scalar(select(BedRequest).where(BedRequest.request_code == "BR-10001")) is None:
        br = BedRequest(
            request_code="BR-10001",
            patient_id=patient_profile.id,
            facility_id=asha.id,
            requested_bed_type="general",
            required_service="General Ward Care (Per Day)",
            budget_inr=Decimal("1200.00"),
            patient_notes="Requesting observation bed following high fever checkup.",
            status="under_review",
            is_confirmed=False,
        )
        db.add(br)
        summary["requests_created"] += 1

    if db.scalar(select(EmergencyRequest).where(EmergencyRequest.sos_code == "SOS-90001")) is None:
        er = EmergencyRequest(
            sos_code="SOS-90001",
            patient_id=patient_profile.id,
            patient_location_text="Near 100 Feet Road, Indiranagar, Bengaluru",
            latitude=12.9719,
            longitude=77.6412,
            emergency_summary="Synthetic Drill: Sudden chest discomfort and dizziness; family requesting emergency coordination.",
            contact_phone="+91-98450-11223",
            assigned_facility_id=asha.id,
            recommended_facilities_json=[
                {
                    "facility_code": "HOSP-ASH-01",
                    "facility_name": "Asha Community General Hospital",
                    "distance_km": 0.7,
                    "available_icu_beds": 6,
                    "available_general_beds": 38,
                    "score": 94.2,
                    "reason": "Closest emergency-capable hospital (0.7 km) with 6 ICU beds and active Emergency & Trauma unit.",
                },
                {
                    "facility_code": "HOSP-NAV-02",
                    "facility_name": "Navjeevan Metro Trauma & Heart Centre",
                    "distance_km": 4.5,
                    "available_icu_beds": 2,
                    "available_general_beds": 11,
                    "score": 76.5,
                    "reason": "Tertiary cardiac capability, higher occupancy (92% general occupied).",
                },
            ],
            status="facility_reviewing",
        )
        db.add(er)
        summary["requests_created"] += 1

    if db.scalar(select(Referral).where(Referral.referral_code == "REF-40001")) is None:
        db.add(
            Referral(
                referral_code="REF-40001",
                from_facility_id=janata.id,
                to_facility_id=asha.id,
                patient_id=patient_profile.id,
                patient_reference_label="CM-248910 (Ananya Sharma)",
                reason="Orthopedic specialist assessment and X-ray consultation requested.",
                department_needed="Orthopedics",
                urgency_label="priority",
                status="initiated",
                created_by_user_id=hosp_user.id,
            )
        )
        summary["requests_created"] += 1

    if db.scalar(select(SupplyRequest).where(SupplyRequest.request_code == "SUP-70001")) is None:
        db.add(
            SupplyRequest(
                request_code="SUP-70001",
                requesting_hospital_id=asha.id,
                dispensary_id=disp_cen.id,
                medicine_name="Amoxicillin 500mg Capsules",
                category="Antibiotics",
                requested_quantity=120,
                shortage_severity="high",
                status="requested",
                hospital_notes="Ward B antibiotic reserve below 3-day safety buffer.",
                medigrid_match_explanation={
                    "matched_dispensary": "CareMesh Central Jan Aushadhi Dispensary",
                    "available_valid_qty": 420,
                    "excluded_expired_batches": 1,
                    "distance_km": 3.7,
                    "requires_human_verification": True,
                },
                requested_by_user_id=hosp_user.id,
            )
        )
        db.add(
            SupplyRequest(
                request_code="SUP-70002",
                requesting_hospital_id=janata.id,
                dispensary_id=disp_cen.id,
                medicine_name="Oral Rehydration Salts (ORS)",
                category="Electrolytes",
                requested_quantity=200,
                shortage_severity="critical",
                status="requested",
                hospital_notes="Seasonal fever clinic surge; requesting batch verification before dispatch.",
                medigrid_match_explanation={
                    "matched_dispensary": "CareMesh Central Jan Aushadhi Dispensary",
                    "available_valid_qty": 680,
                    "excluded_expired_batches": 0,
                    "distance_km": 9.2,
                    "requires_human_verification": True,
                },
                requested_by_user_id=hosp_user.id,
            )
        )
        summary["requests_created"] += 2

    # Seed 30 days of historical demand data if empty
    existing_history = db.scalar(select(DemandHistory.id).limit(1))
    if existing_history is None:
        hospitals = [
            facilities_by_code["HOSP-ASH-01"],
            facilities_by_code["HOSP-NAV-02"],
            facilities_by_code["HOSP-SUK-03"],
            facilities_by_code["HOSP-JAN-04"],
            facilities_by_code["HOSP-KAV-05"],
        ]
        for day_offset in range(29, -1, -1):
            m_date = today - timedelta(days=day_offset)
            seasonal = math.sin((29 - day_offset) / 4.2) * 5.0
            trend = (29 - day_offset) * 0.25
            for idx, hosp in enumerate(hospitals):
                base_occ = 72 + idx * 4 + seasonal + trend
                db.add(
                    DemandHistory(
                        facility_id=hosp.id,
                        metric_date=m_date,
                        metric_type="bed_occupancy",
                        item_name="General Bed Occupancy %",
                        observed_value=round(min(97.0, max(45.0, base_occ)), 1),
                        capacity_reference=100.0,
                        is_synthetic=True,
                    )
                )
                db.add(
                    DemandHistory(
                        facility_id=hosp.id,
                        metric_date=m_date,
                        metric_type="opd_visits",
                        item_name="Daily OPD Consultations",
                        observed_value=round(95 + idx * 18 + seasonal * 2.2 + trend * 1.4, 1),
                        capacity_reference=180.0,
                        is_synthetic=True,
                    )
                )
                summary["demand_points"] += 2

            # Synthetic medicine demand at central dispensary
            db.add(
                DemandHistory(
                    facility_id=disp_cen.id,
                    metric_date=m_date,
                    metric_type="medicine_demand",
                    item_name="Amoxicillin 500mg Capsules",
                    observed_value=round(48 + trend * 0.8 + abs(seasonal) * 2.1, 1),
                    capacity_reference=120.0,
                    is_synthetic=True,
                )
            )
            db.add(
                DemandHistory(
                    facility_id=disp_cen.id,
                    metric_date=m_date,
                    metric_type="medicine_demand",
                    item_name="Ringer Lactate IV 500ml",
                    observed_value=round(34 + trend * 0.6 + abs(seasonal) * 1.5, 1),
                    capacity_reference=90.0,
                    is_synthetic=True,
                )
            )
            summary["demand_points"] += 2

    # Seed patient feedback rows if empty
    if db.scalar(select(Feedback.id).limit(1)) is None:
        feedback_samples = [
            (asha.id, 4, "wait_time", "Doctors were supportive and costs were clearly explained, though OPD waiting time took around 35 minutes.", ["Long Waiting Times", "Positive Care Experience"]),
            (asha.id, 5, "affordability", "Transparent general ward pricing within our family budget and fast digital check-in via CAREMESH ID.", ["Affordable Care"]),
            (navjeevan.id, 3, "wait_time", "Strong emergency triage, but high occupancy caused delays in bed allocation during evening rush.", ["Long Waiting Times", "Capacity Pressure"]),
            (janata.id, 3, "medicine_availability", "Affordable consultation, however prescribed Amoxicillin and ORS strips were temporarily out of stock locally.", ["Medicine Availability"]),
            (facilities_by_code["HOSP-KAV-05"].id, 2, "missing_service", "Travel distance is difficult at night and oncology or trauma specialist services are missing in our outer zone.", ["Access Difficulties", "Missing Services"]),
            (facilities_by_code["HOSP-SUK-03"].id, 5, "general_experience", "Clean maternal wing, verified availability info, and helpful nursing guidance.", ["Positive Care Experience"]),
        ]
        for fid, rating, cat, comment, themes in feedback_samples:
            db.add(
                Feedback(
                    patient_id=patient_profile.id,
                    facility_id=fid,
                    rating=rating,
                    category=cat,
                    comment=comment,
                    detected_themes_json=themes,
                    is_synthetic=True,
                )
            )
            summary["feedback_rows"] += 1

    # Seed notifications & initial MediGrid alert if empty
    if db.scalar(select(Notification.id).limit(1)) is None:
        db.add_all(
            [
                Notification(
                    user_id=demo_patient_user.id,
                    target_role="patient",
                    title="SOS Coordination Status Updated",
                    message="Asha Community General Hospital is reviewing SOS-90001.",
                    category="emergency",
                    related_entity_type="emergency_request",
                ),
                Notification(
                    facility_id=asha.id,
                    target_role="hospital",
                    title="Pending Bed Request BR-10001",
                    message="Patient CM-248910 requested a General Bed (Budget INR 1,200). Review required before confirmation.",
                    category="bed_request",
                    related_entity_type="bed_request",
                ),
                Notification(
                    facility_id=disp_cen.id,
                    target_role="dispensary",
                    title="2 Incoming Hospital Supply Requests",
                    message="Asha Community Hospital and Janata Seva Centre requested essential stock verification.",
                    category="supply_request",
                    related_entity_type="supply_request",
                ),
            ]
        )

    if db.scalar(select(MediGridAlert.id).limit(1)) is None:
        db.add(
            MediGridAlert(
                alert_type="capacity_gap",
                facility_id=navjeevan.id,
                severity="high",
                title="High Occupancy Alert at Navjeevan Metro Trauma & Heart Centre",
                what_detected="General bed occupancy is 92.7% (139/150) and ICU occupancy is 91.7% (22/24).",
                records_analysed_json={"facility_code": "HOSP-NAV-02", "occupied_general": 139, "total_general": 150, "occupied_icu": 22, "total_icu": 24},
                why_generated="Occupancy exceeded the 85% early-pressure threshold configured in MediGrid rules.",
                data_freshness="Updated ~2 hours ago (verified)",
                confidence_note="Deterministic threshold calculation from reported facility census.",
                suggested_human_action="Hospital coordinators should verify discharge readiness and route non-critical overflow referrals to Asha Community General Hospital.",
            )
        )

    if db.scalar(select(AuditLog.id).limit(1)) is None:
        db.add(
            AuditLog(
                actor_user_id=None,
                actor_role="system",
                action="DATABASE_SEEDED",
                resource_type="system",
                resource_id="health-hackathon-3.0",
                details_json={"facilities_seeded": 8, "synthetic_data": True},
            )
        )

    from backend.services.compliance_service import ensure_default_policies
    ensure_default_policies(db)

    db.commit()
    return summary
