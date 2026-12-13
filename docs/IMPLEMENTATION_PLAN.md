# CAREMESH AI — Technical Implementation Plan

> **Platform Identity**: **CAREMESH AI** (`CONNECT • COORDINATE • CARE`) powered by **MediGrid Intelligence** — Built for **Health Hackathon 3.0**.

---

## 1. Architecture Summary

CAREMESH AI is an interconnected healthcare coordination ecosystem uniting **three role-based portals** with **one central backend intelligence engine (MediGrid)** over a **single shared PostgreSQL database (Supabase Managed PostgreSQL)**:

```
┌─────────────────────────┐   ┌─────────────────────────┐   ┌─────────────────────────┐
│     Patient Portal      │   │     Hospital Portal     │   │    Dispensary Portal    │
│        /patient         │   │        /hospital        │   │       /dispensary       │
└────────────┬────────────┘   └────────────┬────────────┘   └────────────┬────────────┘
             │ HTTP-only Cookie Auth + REST JSON API (Vite / React / TS)  │
             └─────────────────────────────┼─────────────────────────────┘
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │         FastAPI Backend (/api/*)        │
                      │  Auth/RBAC • Facilities • Requests •    │
                      │  Inventory • Audit • MediGrid Engine    │
                      └────────────────────┬────────────────────┘
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │  Supabase Managed PostgreSQL (18 Tables)│
                      │  SQLAlchemy 2.x • Alembic • Psycopg 3   │
                      └─────────────────────────────────────────┘
```

### Core Prototype Safeguards
- **Human-in-the-loop**: No autonomous clinical diagnosis, prescribing, ambulance dispatch, or automatic medicine transfer.
- **Data Freshness**: Every availability, cost, and inventory metric records `last_updated_at` and `verification_status`.
- **Privacy by Design**: Random non-Aadhaar `CAREMESH ID` (`CM-XXXXXX`), minimal patient fields, HTTP-only cookies, Argon2/bcrypt password hashing, explicit consent recording, and backend RBAC + audit logs.
- **Honest Prototype Framing**: All seeded data, indicative costs, statistical baselines (moving averages), and simulated coordination statuses are clearly labelled.

---

## 2. Planned File Structure

- `.env.example`, `.gitignore`, `README.md`
- `docs/`: `IMPLEMENTATION_PLAN.md`, `DATABASE_SETUP.md`, `ARCHITECTURE.md`
- `backend/`:
  - `main.py`, `database.py`, `requirements.txt`, `alembic.ini`
  - `alembic/`: `env.py`, `script.py.mako`, `versions/0001_initial_schema.py`
  - `core/`: `config.py`, `security.py`, `deps.py`, `audit.py`
  - `models/`: all 18 SQLAlchemy 2.x PostgreSQL models
  - `schemas/`: Pydantic v2 request/response schemas
  - `services/`: `medigrid.py` (all 6 AI capabilities), `workflows.py`, `seed_service.py`
  - `api/`: modular routers (`/api/auth`, `/api/patients`, `/api/facilities`, `/api/hospitals`, `/api/dispensaries`, `/api/bed-requests`, `/api/emergency-requests`, `/api/referrals`, `/api/inventory`, `/api/supply-requests`, `/api/feedback`, `/api/notifications`, `/api/medigrid`, `/api/dashboard`, `/api/health`)
- `scripts/`: `verify_db.py`, `seed.py`
- `frontend/`:
  - `package.json`, `tsconfig.json`, `vite.config.ts`, `tailwind.config.js`, `postcss.config.js`, `components.json`, `index.html`
  - `src/config/brand.ts` (centralised branding & theme tokens)
  - `src/components/` (`CaremeshLogo.tsx`, `ui/*`, shared layout, charts, map, skeleton/toast/dialog components)
  - `src/context/AuthContext.tsx`
  - `src/lib/api.ts`
  - `src/pages/`: `LandingPage.tsx`, `AuthPage.tsx`, `PatientPortal.tsx`, `HospitalPortal.tsx`, `DispensaryPortal.tsx`
- `tests/`: `backend/test_api_and_medigrid.py`, `e2e/workflows.spec.ts`

---

## 3. Phased Execution Plan

1. **Phase 1**: Project scaffold, branding config, `.env.example`, `.gitignore`, backend & frontend configuration, and `DATABASE_SETUP.md`.
2. **Phase 2**: 18 PostgreSQL models, Alembic initial migration, security/RBAC, `/api/health`, `verify_db.py`, idempotent synthetic seeding (5 hospitals, 3 dispensaries, demo accounts).
3. **Phase 3 & 4**: Complete FastAPI endpoints and end-to-end workflows (SOS emergency coordination, affordable matching + bed confirmation, hospital-dispensary supply coordination).
4. **Phase 5**: MediGrid Intelligence Python engine covering all 6 explainable capabilities.
5. **Phase 3 & 6 (Frontend)**: Public landing page + Patient, Hospital, and Dispensary portals with Leaflet/OSM, Recharts, responsive collapsible sidebars, skeletons, toasts, and confirmation dialogs.
6. **Phase 7**: Database/migration verification, Pytest suite, frontend build & unit tests, Playwright E2E tests.
