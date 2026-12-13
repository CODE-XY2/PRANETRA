"""CAREMESH AI — FastAPI Application Entry Point with Periodic Compliance Scheduler."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import (
    auth,
    bed_requests,
    compliance,
    dashboard,
    dispensaries,
    emergency_requests,
    facilities,
    feedback,
    health,
    hospitals,
    inventory,
    medigrid,
    notifications,
    patients,
    referrals,
    supply_requests,
)
from backend.core.config import BRAND_CONFIG, get_settings
from backend.database import get_sessionmaker
from backend.services.compliance_service import evaluate_all_facilities_compliance

logger = logging.getLogger("caremesh.compliance")
settings = get_settings()


async def _compliance_scheduler_loop() -> None:
    """Periodically evaluate 48h hospital and 30d dispensary freshness without duplicating alerts."""
    while True:
        try:
            if get_settings().is_database_configured:
                SessionLocal = get_sessionmaker()
                with SessionLocal() as db:
                    evaluate_all_facilities_compliance(db)
        except Exception as exc:  # pragma: no cover - safe background guard
            logger.debug("Scheduled compliance check skipped/deferred: %s", exc)
        await asyncio.sleep(900)  # every 15 minutes


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_compliance_scheduler_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=f"{BRAND_CONFIG['app_name']} API",
    description=(
        f"{BRAND_CONFIG['tagline']} — Unified Healthcare Access, Emergency Coordination, "
        f"and {BRAND_CONFIG['engine_name']} API ({BRAND_CONFIG['event_name']})."
    ),
    version="1.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router_module in (
    health,
    auth,
    patients,
    facilities,
    hospitals,
    dispensaries,
    bed_requests,
    emergency_requests,
    referrals,
    inventory,
    supply_requests,
    feedback,
    notifications,
    medigrid,
    dashboard,
    compliance,
):
    app.include_router(router_module.router)


@app.get("/", tags=["Root"])
def root():
    return {
        "name": BRAND_CONFIG["app_name"],
        "tagline": BRAND_CONFIG["tagline"],
        "docs": "/api/docs",
        "health": "/api/health",
    }
