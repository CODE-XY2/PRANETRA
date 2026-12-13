"""SQLAlchemy 2.x PostgreSQL engine, Psycopg 3 configuration, and session management."""

from __future__ import annotations

from typing import Generator, Optional
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlparse, urlunparse

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all CAREMESH AI ORM models."""


def normalize_postgres_url(raw_url: str, ssl_mode: str = "require") -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy 2.x + Psycopg 3 with SSL support."""
    if not raw_url:
        return ""

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    netloc = parsed.netloc
    if "@" in netloc:
        userinfo, _, hostinfo = netloc.rpartition("@")
        if ":" in userinfo:
            raw_user, _, raw_pass = userinfo.partition(":")
            netloc = f"{quote(unquote(raw_user), safe='')}:{quote(unquote(raw_pass), safe='')}@{hostinfo}"
        else:
            netloc = f"{quote(unquote(userinfo), safe='')}@{hostinfo}"

    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))

    if ssl_mode and "sslmode" not in query_params and host not in ("localhost", "127.0.0.1", ""):
        query_params["sslmode"] = ssl_mode

    new_query = urlencode(query_params)
    return urlunparse(parsed._replace(netloc=netloc, query=new_query))


def redact_database_target(raw_url: str) -> dict[str, Optional[str]]:
    """Return non-sensitive connection metadata (never password or full credentials)."""
    if not raw_url:
        return {"configured": "false", "host": None, "port": None, "database": None, "mode": None}
    parsed = urlparse(raw_url)
    host = parsed.hostname or ""
    mode = "session_pooler" if "pooler.supabase.com" in host else "direct_or_custom"
    return {
        "configured": "true",
        "host": host or None,
        "port": str(parsed.port) if parsed.port else "5432",
        "database": parsed.path.lstrip("/") or "postgres",
        "mode": mode,
    }


_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker[Session]] = None


def get_engine() -> Engine:
    """Create or return the singleton SQLAlchemy engine configured for Supabase PostgreSQL."""
    global _engine
    if _engine is not None:
        return _engine

    settings = get_settings()
    if not settings.is_database_configured:
        raise RuntimeError(
            "DATABASE_URL is missing or still contains [YOUR-DATABASE-PASSWORD]. "
            "Configure .env using .env.example and docs/DATABASE_SETUP.md."
        )

    db_url = normalize_postgres_url(settings.DATABASE_URL, ssl_mode=settings.DB_SSL_MODE)
    pool_size = min(settings.DB_POOL_SIZE, 5) if settings.DB_USE_SESSION_POOLER else settings.DB_POOL_SIZE
    max_overflow = min(settings.DB_MAX_OVERFLOW, 5) if settings.DB_USE_SESSION_POOLER else settings.DB_MAX_OVERFLOW

    _engine = create_engine(
        db_url,
        echo=settings.DB_ECHO_SQL,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=300,
    )
    return _engine


def reset_engine() -> None:
    """Dispose and reset cached engine/sessionmaker (useful in tests)."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def get_sessionmaker() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI request dependency providing a PostgreSQL session."""
    SessionFactory = get_sessionmaker()
    db = SessionFactory()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> dict:
    """Execute a live SELECT 1 check without exposing credentials."""
    settings = get_settings()
    target = redact_database_target(settings.DATABASE_URL)
    if not settings.is_database_configured:
        return {
            "status": "unconfigured",
            "database_connected": False,
            "target": target,
            "detail": (
                "DATABASE_URL is not configured or still contains placeholder credentials. "
                "See docs/DATABASE_SETUP.md."
            ),
        }

    try:
        engine = get_engine()
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version()")).scalar_one()
            tables_count = conn.execute(
                text(
                    "SELECT count(*) FROM information_schema.tables "
                    "WHERE table_schema = 'public'"
                )
            ).scalar_one()
        return {
            "status": "ok",
            "database_connected": True,
            "target": target,
            "postgres_version": str(version).split(",")[0],
            "public_tables_count": int(tables_count),
        }
    except Exception as exc:
        return {
            "status": "error",
            "database_connected": False,
            "target": target,
            "error_type": type(exc).__name__,
            "detail": str(exc).split("\n")[0][:240],
        }
