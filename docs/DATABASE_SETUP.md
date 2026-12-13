# CAREMESH AI — Supabase PostgreSQL Setup Guide

CAREMESH AI uses **Supabase Managed PostgreSQL** via **SQLAlchemy 2.x**, **Psycopg 3 (`psycopg`)**, and **Alembic**. Application logic and database access live exclusively inside the FastAPI backend—never in frontend JavaScript.

---

## 1. Prerequisites & Credentials You Must Supply

Before running database migrations, seeding, or starting the backend against Supabase, create a `.env` file in the project root from `.env.example` and provide:

1. **`DATABASE_URL`**: Your PostgreSQL connection string from **Supabase Dashboard → Project Settings / Connect**.
   - Replace `[YOUR-DATABASE-PASSWORD]` with your real Supabase database password.
   - Example format (Supabase Session Pooler for IPv4 environments):
     ```env
     DATABASE_URL=postgresql://postgres.bgmibqojyptahmvdgacy:[YOUR-DATABASE-PASSWORD]@aws-0-ap-northeast-2.pooler.supabase.com:5432/postgres
     ```
2. **`SECRET_KEY`**: A strong random signing secret (minimum 32 characters). Generate one with:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
3. **`CORS_ORIGINS`**: Comma-separated allowed origins (default `http://localhost:5173,http://127.0.0.1:5173`).
4. **`ENVIRONMENT`**: `development` locally, or `production` when deployed.

> **Security Reminder:** Never commit `.env` to Git, never paste database passwords into source files, and never expose `DATABASE_URL` or service role keys in `frontend/`.

---

## 2. Direct Connection vs. Session Pooler (IPv4 / IPv6)

- **Session Pooler (`*.pooler.supabase.com:5432`)**:
  - Recommended for Windows local development or cloud environments that are **IPv4-only**.
  - Set `DB_USE_SESSION_POOLER=true` (uses compact pool sizing: `pool_size=5`, `max_overflow=5`, `pool_pre_ping=True`).
- **Direct Connection (`db.<project-ref>.supabase.co:5432`)**:
  - Recommended when your runtime environment has native **IPv6** connectivity.
  - Set `DB_USE_SESSION_POOLER=false` to allow slightly larger SQLAlchemy connection pools.
- **SSL Encryption**:
  - Enabled automatically (`sslmode=require` for non-localhost hosts).

---

## 3. Running Verification, Migrations, and Seeding

From the project root (after activating your Python virtual environment and creating `.env`):

### Step 1 — Test Database Connectivity
```powershell
python scripts/verify_db.py
```
This script verifies:
- `DATABASE_URL` is configured (no placeholder password left).
- Encrypted PostgreSQL connection succeeds (`SELECT 1` + PostgreSQL server version).
- Lists existing schema tables without exposing credentials.

### Step 2 — Run Alembic Migrations
```powershell
cd backend
alembic upgrade head
```

### Step 3 — Seed Realistic Synthetic Demo Data (Idempotent)
```powershell
python scripts/seed.py
```
Re-running `scripts/seed.py` updates/preserves seeded records idempotently without duplicating facilities or demo users.

### Step 4 — Verify Health Endpoint
Start FastAPI and query:
```powershell
uvicorn backend.main:app --reload --port 8000
# Then check: GET http://localhost:8000/api/health
```
The `/api/health` endpoint reports database connectivity status (`connected` / `error` class), migration table count, and environment metadata without exposing `DATABASE_URL` or secrets.
