# CAREMESH AI — Deployment Preparation Guide

Do not commit `.env` or hardcode secrets during deployment. Configure platform environment variables on your chosen host.

## Backend (FastAPI + Supabase PostgreSQL on Railway)
The repository root includes [`Dockerfile`](../Dockerfile), [`.dockerignore`](../.dockerignore), and [`railway.toml`](../railway.toml) configured for Railway:
- **Builder**: `DOCKERFILE` (`Dockerfile` at repo root, Python 3.12-slim)
- **Pre-deploy Command**: `alembic -c backend/alembic.ini upgrade head`
- **Start Command**: `uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1`
  - Running with `--workers 1` ensures the in-process FastAPI `lifespan` compliance scheduler (`_compliance_scheduler_loop`, every 15 minutes) runs once cleanly in a single persistent process without multi-worker startup contention.
- **Healthcheck Endpoint**: `/api/health`
- **Database Seeding (`scripts/seed.py`)**:
  - Do **not** run `python scripts/seed.py` automatically on every Railway startup or deploy: the Supabase database is already seeded (`0002_compliance_and_freshness`), and `scripts/seed.py` prints demo passwords to stdout. Run it manually only once if provisioning a brand-new empty database.
- **Required Railway Environment Variables**:
  - `DATABASE_URL`: Supabase Session Pooler URI (IPv4-safe, SSL `require`)
  - `SECRET_KEY`: Strong random 64+ character cryptographic string (distinct from dev)
  - `ENVIRONMENT`: `production`
  - `CORS_ORIGINS`: Exact production frontend origin (e.g. `https://caremesh-ai-nine.vercel.app`)
  - `COOKIE_SECURE`: `true`
  - `COOKIE_SAMESITE`: `none` (when frontend calls the Railway URL directly via `VITE_API_BASE_URL` across origins) or `lax` (when proxied first-party through Vercel `/api/*` rewrites)
  - `DB_USE_SESSION_POOLER`: `true`
  - `DB_SSL_MODE`: `require`

## Frontend (Vite React on Vercel — Private Deployment)
- **Root Directory**: `frontend`
- **Build Command**: `npm run build`
- **Output Directory**: `dist`
- **Privacy**: Keep **Vercel Authentication** (`All Deployments`) enabled on the Vercel project and keep the GitHub repository `PRIVATE`.
- **Backend Connection**:
  - Set `VITE_API_BASE_URL` in Vercel environment variables to the hosted Railway HTTPS URL (without trailing slash) and redeploy `frontend/`, **or** proxy `/api/:path*` in `frontend/vercel.json` to your Railway backend URL so HTTP-only cookies remain first-party.
