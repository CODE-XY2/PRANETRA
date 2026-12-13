"""Health check and centralized public branding endpoint."""

from fastapi import APIRouter

from backend.core.config import BRAND_CONFIG, get_settings
from backend.database import check_database_health

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("")
def get_health():
    settings = get_settings()
    db_status = check_database_health()
    return {
        "service": BRAND_CONFIG["app_name"],
        "tagline": BRAND_CONFIG["tagline"],
        "engine": BRAND_CONFIG["engine_name"],
        "environment": settings.ENVIRONMENT,
        "status": "healthy" if db_status.get("database_connected") else "degraded",
        "database": db_status,
        "prototype_disclaimer": BRAND_CONFIG["prototype_disclaimer"],
    }
