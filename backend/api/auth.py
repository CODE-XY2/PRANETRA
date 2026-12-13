"""Authentication, registration, demo quick-login, HTTP-only cookies, and session state."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import record_audit_log
from backend.core.config import BRAND_CONFIG, get_settings
from backend.core.deps import get_client_ip, get_current_user, get_optional_user
from backend.core.security import (
    create_session_token,
    generate_caremesh_id,
    hash_password,
    verify_password,
)
from backend.database import get_db
from backend.models import PatientProfile, User, UserConsent
from backend.schemas.auth import (
    AuthResponse,
    DemoLoginRequest,
    LoginRequest,
    PatientRegisterRequest,
    UserOut,
)
from backend.services.seed_service import DEMO_CREDENTIALS

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _set_auth_cookie(response: Response, user: User) -> None:
    settings = get_settings()
    token = create_session_token(
        user_id=str(user.id),
        role=user.role,
        facility_id=str(user.facility_id) if user.facility_id else None,
    )
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.SESSION_EXPIRE_HOURS * 3600,
        path="/",
    )


def _load_user_with_relations(db: Session, user_id) -> User:
    return db.scalar(
        select(User)
        .where(User.id == user_id)
        .options(joinedload(User.patient_profile), joinedload(User.facility))
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: PatientRegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    if not payload.consent_platform_terms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Platform terms consent is required to register a CAREMESH account.",
        )

    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Generate unique non-Aadhaar CAREMESH ID
    caremesh_id = generate_caremesh_id(BRAND_CONFIG["caremesh_id_prefix"])
    while db.scalar(select(PatientProfile).where(PatientProfile.caremesh_id == caremesh_id)):
        caremesh_id = generate_caremesh_id(BRAND_CONFIG["caremesh_id_prefix"])

    ip_addr = get_client_ip(request)
    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        mobile_number=payload.mobile_number.strip(),
        role="patient",
        is_active=True,
        is_demo=False,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    profile = PatientProfile(
        user_id=user.id,
        caremesh_id=caremesh_id,
        city_location=payload.city_location.strip(),
        preferred_language=payload.preferred_language.strip(),
        emergency_contact_name=payload.emergency_contact_name,
        emergency_contact_phone=payload.emergency_contact_phone,
        registration_mode=payload.registration_mode,
    )
    db.add(profile)

    consents = [
        ("platform_terms", payload.consent_platform_terms),
        ("coordination_data_sharing", payload.consent_coordination_sharing),
        ("emergency_location_sharing", payload.consent_emergency_location),
    ]
    for c_type, granted in consents:
        db.add(
            UserConsent(
                user_id=user.id,
                consent_type=c_type,
                granted=granted,
                consent_version="v1.0-prototype",
                ip_address=ip_addr,
            )
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role="patient",
        action="PATIENT_REGISTERED",
        resource_type="patient_profile",
        resource_id=caremesh_id,
        details={"registration_mode": payload.registration_mode, "city": payload.city_location},
        ip_address=ip_addr,
    )
    db.commit()

    hydrated = _load_user_with_relations(db, user.id)
    _set_auth_cookie(response, hydrated)
    return AuthResponse(message=f"Registered successfully with CAREMESH ID {caremesh_id}.", user=UserOut.model_validate(hydrated))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User)
        .where(User.email == payload.email.lower())
        .options(joinedload(User.patient_profile), joinedload(User.facility))
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive.")

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="USER_LOGIN",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=get_client_ip(request),
    )
    db.commit()

    _set_auth_cookie(response, user)
    return AuthResponse(message="Signed in successfully.", user=UserOut.model_validate(user))


@router.post("/demo-login", response_model=AuthResponse)
def demo_login(
    payload: DemoLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    demo_meta = DEMO_CREDENTIALS.get(payload.role)
    if not demo_meta:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported demo role.")

    user = db.scalar(
        select(User)
        .where(User.email == demo_meta["email"])
        .options(joinedload(User.patient_profile), joinedload(User.facility))
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo accounts have not been seeded yet. Run python scripts/seed.py.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="DEMO_LOGIN",
        resource_type="user",
        resource_id=str(user.id),
        details={"demo_role": payload.role},
        ip_address=get_client_ip(request),
    )
    db.commit()

    _set_auth_cookie(response, user)
    return AuthResponse(message=f"Signed in as Demo {payload.role.title()}.", user=UserOut.model_validate(user))


@router.post("/logout")
def logout(response: Response, current_user: User | None = Depends(get_optional_user), request: Request = None, db: Session = Depends(get_db)):
    settings = get_settings()
    if current_user is not None:
        record_audit_log(
            db,
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            action="USER_LOGOUT",
            resource_type="user",
            resource_id=str(current_user.id),
            ip_address=get_client_ip(request) if request else None,
        )
        db.commit()
    response.delete_cookie(
        key=settings.COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    return {"message": "Signed out cleanly."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    hydrated = _load_user_with_relations(db, current_user.id)
    return UserOut.model_validate(hydrated)
