<div align="center">
  <img src="frontend/public/pranetra-logo.jpg" alt="Pranetra — See Health. Stay Ahead." width="260" />

  <h1>PRANETRA</h1>
  <p><strong>SEE HEALTH. STAY AHEAD.</strong></p>
  <p><em>Connected Healthcare Coordination Platform powered by MediGrid Intelligence</em></p>

  <p>
    <a href="https://caremesh-ai-nine.vercel.app"><strong>Live Production App</strong></a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript%20%2B%20Vite-0D9488?style=flat-square" alt="React 18 TypeScript Vite" />
    <img src="https://img.shields.io/badge/UI-Tailwind%20CSS%20%2B%20Leaflet%20%2B%20Recharts-12344A?style=flat-square" alt="Tailwind Leaflet Recharts" />
    <img src="https://img.shields.io/badge/Backend-FastAPI%20%2B%20Python%203.12-075E63?style=flat-square" alt="FastAPI Python 3.12" />
    <img src="https://img.shields.io/badge/Database-Supabase%20PostgreSQL%20%2B%20SQLAlchemy-3ECF8E?style=flat-square" alt="Supabase PostgreSQL" />
    <img src="https://img.shields.io/badge/AI%20Engine-MediGrid%20Intelligence%20(scikit--learn)-0D9488?style=flat-square" alt="MediGrid Intelligence" />
  </p>
</div>

---

## Table of Contents

- [About the Project](#about-the-project)
- [Problem Statement](#problem-statement)
- [Our Solution](#our-solution)
- [System Architecture](#system-architecture)
- [Three Main Portals](#three-main-portals)
- [MediGrid Intelligence — Core Innovation](#medigrid-intelligence--core-innovation)
- [Important End-to-End Workflows](#important-end-to-end-workflows)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Local Development Setup](#local-development-setup)
- [Testing & Verification](#testing--verification)
- [Security & Prototype Boundaries](#security--prototype-boundaries)

---

## About the Project

**PRANETRA** (*SEE HEALTH. STAY AHEAD.*) is a unified healthcare access, emergency coordination, and resource intelligence platform built for **Health Hackathon 3.0**.

Instead of treating patient discovery, hospital operations, and medicine supply chains as separate tools, PRANETRA connects **patients**, **hospitals**, and **medical dispensaries** through a shared FastAPI backend, a persistent PostgreSQL database on Supabase, and **MediGrid Intelligence**—an explainable analytical coordination layer.

Every critical decision—confirming a hospital bed, acknowledging an SOS alert, or approving a dispensary stock transfer—requires **explicit human verification** while keeping real-time operational state synchronized across portals.

---

## Problem Statement

Healthcare coordination frequently fails due to five interconnected operational gaps:

1. **Fragmented Healthcare Information:** Patients, clinics, hospitals, and pharmacies maintain isolated records with no shared visibility across facilities.
2. **Difficulty Finding Affordable and Suitable Care:** Families lack transparent upfront service tariffs in INR to compare hospitals within their budget alongside proximity and open capacity.
3. **Limited Visibility of Hospital Resources:** General beds, ICU beds, ventilators, and OPD wait times change rapidly, leading to overcrowding at one center while nearby hospitals have available capacity.
4. **Medicine and Supply Shortages:** Hospitals run low on essential drugs while valid, non-expired batches sit untracked at nearby dispensaries—or risk confusion with expired inventory.
5. **Lack of Coordination Between Healthcare Facilities:** Emergency requests, inter-hospital referrals, and supply escalations lack tracked status histories, accountability timestamps, and structured cross-facility handoffs.

---

## Our Solution

PRANETRA unifies healthcare stakeholders inside one coordinated ecosystem backed by a single relational PostgreSQL schema:

| Stakeholder | Role in PRANETRA | How They Interact |
|---|---|---|
| **1. Patients** | Discover accessible, budget-aligned care and track requests | Search facilities on an interactive map, compare INR tariffs and freshness badges, run budget-aware matching, request beds, initiate SOS coordination, and submit feedback using a privacy-first non-Aadhaar Health ID (`CM-XXXXXX`). |
| **2. Hospitals** | Manage capacity, patient requests, SOS alerts, referrals, and shortages | Maintain general/ICU/ventilator census and OPD schedules, confirm or reject bed requests, acknowledge SOS coordination requests, send inter-facility referrals, and raise medicine shortage requests. |
| **3. Medical Dispensaries** | Manage batch inventory, expiry safety, and hospital fulfillment | Track lot quantities and expiry windows (`normal`, `expiring_soon`, `expired`), review hospital supply requests, verify valid non-expired batches manually, and update stock atomically. |

Sitting centrally inside the FastAPI backend, **MediGrid Intelligence** analyses permitted database records across all three interfaces to surface capacity pressure, supply-shortage matches, accessibility gaps, statistical demand baselines, emergency candidate rankings, and patient feedback themes—always with transparent explanations and uncertainty notes.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend SPA — React + TypeScript + Vite (Vercel)"]
        PP["Patient Portal (/patient)"]
        HH["Hospital Hub (/hospital)"]
        DH["Dispensary Hub (/dispensary)"]
    end

    subgraph Backend["Shared Backend — Python FastAPI (Railway)"]
        API["Modular REST APIs + RBAC & HTTP-Only Cookies"]
        MG["MediGrid Intelligence Engine (6 Analytical Capabilities)"]
        CM["Background Compliance Monitor (48h / 30d Freshness)"]
    end

    subgraph Data["Persistent Relational Database (Supabase)"]
        PG[("Supabase Managed PostgreSQL (SQLAlchemy 2.x + Alembic)")]
    end

    PP -- "HTTPS JSON + Credentials" --> API
    HH -- "HTTPS JSON + Credentials" --> API
    DH -- "HTTPS JSON + Credentials" --> API

    API -- "Permitted Queries & Matching Requests" --> MG
    MG -- "Explainable Recommendations & Scores" --> API
    CM -- "Scheduled Freshness Checks" --> PG
    API -- "Transactional ORM Read / Write" --> PG
    MG -- "Read Capacity, Inventory, Demand & Feedback" --> PG
```

---

## Three Main Portals

### 1. Patient Portal (`/patient`)
- **Registration & Unique Health ID:** Account registration automatically issues a non-Aadhaar Health ID (`CM-XXXXXX`) and captures explicit user consents.
- **Hospital & Facility Discovery:** Search hospitals and dispensaries by city, department, service, or medicine, complete with verification badges and freshness timestamps.
- **Map & Location Information:** Interactive **Leaflet + OpenStreetMap** resource discovery map showing coordinates, contacts, bed status, and indicative fees.
- **Budget-Aware Care Matching:** Enter required healthcare service, location, and INR budget to receive ranked hospitals with score breakdowns and explanations.
- **Bed Requests & Status Tracking:** Submit bed requests (always unconfirmed until explicitly accepted by hospital staff) and inspect live request histories.
- **Emergency SOS Coordination:** Submit location and situation details immediately to initiate hospital coordination and track milestones (`submitted` → `coordination_initiated` → `facility_reviewing` → `acknowledged` → `closed`).
- **Patient Profile & Feedback:** Manage accessibility notes, emergency contacts, and preferred language, and submit facility ratings and feedback.

### 2. Hospital Hub (`/hospital`)
- **Hospital Dashboard:** Live PostgreSQL KPIs (total beds, occupied beds, available beds, ICU capacity, pending bed requests, active SOS requests) with **Recharts** visualizations.
- **Bed & ICU Capacity Management:** Update general beds, ICU beds, and ventilators with server-side validation and automatic 48-hour freshness timestamp verification.
- **Departments & OPD:** Manage hospital departments, wait times, operating schedules, and indicative INR service tariffs.
- **Incoming Patient Requests:** Review submitted bed requests, accept or reject with operator notes, and atomically decrement open general/ICU counts upon confirmation.
- **Emergency Coordination:** View incoming SOS details, inspect MediGrid facility context, acknowledge coordination, and update status milestones.
- **Referrals:** Create inter-hospital referrals and track acknowledgement/acceptance across partner hospitals.
- **Resource Shortage Reporting:** Submit medicine shortage requests matched by MediGrid against valid dispensary stock.
- **Operational Insights:** Dedicated **MediGrid Insights** tab plus **Compliance & Freshness** monitoring (with an administrative `/admin` Compliance & Accountability Console for escalation policies and simulated penalty review).

### 3. Dispensary Hub (`/dispensary`)
- **Inventory Management:** Create, search, filter, and edit medicine inventory records including generic names, categories, quantities, and reorder thresholds.
- **Medicine Batch Tracking:** Track batch/lot numbers (`batch_lot_number`) and full ledger history (`stock_movements`) per dispensary.
- **Expiry Monitoring:** Automatically classify every batch as `normal`, `expiring_soon` (≤30 days), or `expired`, strictly excluding expired batches from transfer suggestions.
- **Low-Stock Indicators:** Real-time dashboard counts and status badges for `available`, `low_stock`, and `out_of_stock` items.
- **Incoming Supply Requests:** Inspect hospital shortage requests, verify batch lot & expiry manually (`human_verification_checked`), and approve, fulfill, or reject with audit notes.
- **Request Verification & Response:** Atomically updates dispensary stock only after authorised pharmacist confirmation.

---

## MediGrid Intelligence — Core Innovation

**MediGrid Intelligence** is implemented centrally in [`backend/services/medigrid.py`](backend/services/medigrid.py) as an explainable backend Python engine rather than a fourth disconnected portal. Every recommendation includes: *what was detected*, *which records were analysed*, *why it was generated*, *data freshness*, *confidence/uncertainty limits*, and *suggested human action*.

| # | Capability | Purpose & Analytical Method |
|---|---|---|
| 1 | **Capacity Gap Intelligence** | Analyses general/ICU occupancy rates, open bed requests, and active SOS counts to surface early capacity pressure and nearby facilities with spare capacity. |
| 2 | **Supply Gap Intelligence** | Matches open hospital medicine shortages against valid non-expired dispensary batches (`expiry_status != "expired"`), ranking candidates by quantity coverage, Haversine distance, freshness, and shelf life. |
| 3 | **Accessibility Gap Intelligence** | Evaluates geographic facility distribution, service coverage, and indicative INR cost barriers across areas to highlight underserved zones and budget-friendly options. |
| 4 | **Demand-Supply Prediction** | Uses **Pandas**, **NumPy**, and **scikit-learn** (`LinearRegression` + 7-day moving averages) on historical synthetic demand series to project 7-day occupancy and medicine demand baselines with explicit statistical limitations. |
| 5 | **Emergency Coordination** | Ranks emergency-capable facilities near the SOS coordinates by proximity, reported bed/ICU openness, and data freshness—strictly **non-diagnostic** and never dispatching ambulances autonomously. |
| 6 | **Feedback Intelligence** | Clusters patient feedback comments and categories into recurring operational themes (Wait Time, Medicine Availability, Missing Services, Access Difficulties, Affordability, Care Experience). |

---

## Important End-to-End Workflows

### 1. Budget-Aware Patient-to-Hospital Matching
```text
Patient enters service + location + INR budget (/patient)
   └─▶ FastAPI + MediGrid scores hospitals (service match, budget, distance, beds, freshness)
         └─▶ Patient submits Bed Request (status: submitted, unconfirmed)
               └─▶ Hospital reviews in Hospital Hub (/hospital) and confirms or rejects
                     └─▶ Bed count updates atomically in PostgreSQL & Patient sees live status
```

### 2. Emergency SOS and Hospital Coordination
```text
Patient submits SOS location & summary (/patient)
   └─▶ Saved immediately in PostgreSQL (no AI screening delay) + top emergency hospitals identified
         └─▶ Hospital receives notification & SOS entry (/hospital)
               └─▶ Authorised staff acknowledge and update status (acknowledged / closed)
                     └─▶ Patient SOS tracker & notifications update from PostgreSQL
```

### 3. Hospital Shortage and Dispensary Supply Coordination
```text
Hospital reports medicine shortage (/hospital)
   └─▶ MediGrid scans dispensary batches while excluding all expired lots
         └─▶ Dispensary receives hospital supply request (/dispensary)
               └─▶ Pharmacist checks physical batch/expiry & explicitly approves/fulfills
                     └─▶ Inventory & StockMovement ledger update atomically; Hospital sees status
```

---

## Key Features

- **Role-Based Authentication & Security:** Argon2/bcrypt password hashing via Passlib, signed JWT HTTP-only session cookies, backend-enforced RBAC (`patient`, `hospital`, `dispensary`, `admin`), input validation, and persistent `audit_logs`.
- **Data Freshness & Compliance Monitoring:** Automated 48-hour hospital bed verification and 30-day dispensary inventory checks via background FastAPI `lifespan` monitor, Green/Amber/Red freshness badges, and configurable warning escalation without automatic financial charges.
- **Privacy & Access Restrictions:** Non-Aadhaar patient IDs (`CM-XXXXXX`), explicit `user_consents` capture, hidden batch lots until pharmacist review, and server-side database credentials.
- **Bilingual Hindi–English Interface:** Complete runtime language toggle (`EN` / `हिंदी`) persisted in `localStorage` across landing, auth, Privacy Policy, and all role portals.
- **Dark & Light Themes:** Persistent theme switcher supporting accessible contrast across cards, tables, forms, maps, and charts.
- **Responsive Multi-Device UI:** Mobile, tablet, and desktop layouts with collapsible sidebars and responsive portal headers.

---

## Technology Stack

Verified directly against project manifests ([`frontend/package.json`](frontend/package.json), [`backend/requirements.txt`](backend/requirements.txt), [`Dockerfile`](Dockerfile), [`frontend/vercel.json`](frontend/vercel.json), and [`railway.toml`](railway.toml)):

| Layer | Verified Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Shadcn-style UI primitives (`class-variance-authority`, `clsx`, `tailwind-merge`), React Router (`react-router-dom`), Lucide React, Recharts, Leaflet & React Leaflet (OpenStreetMap) |
| **Backend** | Python 3.12, FastAPI, Uvicorn (`--workers 1`), SQLAlchemy 2.x, Pydantic v2 & Pydantic Settings, Alembic, Psycopg 3 (`psycopg[binary]`) |
| **Authentication** | Passlib (`argon2-cffi`, `bcrypt`), PyJWT, HTTP-only cookies, role-based dependencies |
| **Intelligence** | Pandas, NumPy, scikit-learn (`LinearRegression`), Haversine geospatial distance & rule-based explainability |
| **Database** | Managed PostgreSQL via **Supabase** (21 application tables + `alembic_version`) |
| **Testing** | Pytest, HTTPX (`FastAPI TestClient`), Vitest, React Testing Library, Playwright |
| **Deployment** | **Vercel** (Frontend SPA hosting with Standard Deployment Protection) & **Railway** (Dockerized FastAPI backend) |

---

## Repository Structure

```text
PRANETRA/
├── backend/                  # FastAPI app, SQLAlchemy models, Alembic migrations & MediGrid AI
│   ├── alembic/              # Schema revisions (0001_initial_schema, 0002_compliance_and_freshness)
│   ├── api/                  # Modular routers (/api/auth, /patients, /hospitals, /dispensaries, ...)
│   ├── core/                 # Settings, Argon2/JWT cookie security, RBAC dependencies, audit logging
│   ├── models/               # PostgreSQL ORM models (UUID PKs, foreign keys, check constraints)
│   ├── schemas/              # Pydantic v2 validation schemas
│   ├── services/             # MediGrid Intelligence, compliance monitor, synthetic seed service
│   ├── database.py           # Psycopg 3 PostgreSQL engine, URL normalization, Session Pooler support
│   ├── main.py               # FastAPI entry point, CORS middleware, lifespan scheduler
│   └── requirements.txt      # Pinned Python runtime and test dependencies
├── frontend/                 # React + TypeScript + Vite SPA
│   ├── public/               # Official Pranetra logo asset (pranetra-logo.jpg)
│   ├── src/
│   │   ├── components/       # Logo, PortalShell, FacilityMap, FreshnessBadge, Compliance & UI primitives
│   │   ├── config/brand.ts   # Centralized PRANETRA branding configuration
│   │   ├── context/          # AuthContext, LanguageContext (EN/HI), ThemeContext, ToastContext
│   │   ├── lib/api.ts        # Fetch client with VITE_API_BASE_URL & credentials: "include"
│   │   └── pages/            # LandingPage, AuthPage, PatientPortal, HospitalPortal, DispensaryPortal, PrivacyPolicyPage, AdminCompliancePage
│   ├── index.html            # Browser metadata, favicon & Open Graph tags
│   └── vercel.json           # SPA routing rewrites (excluding /api/*)
├── docs/                     # DATABASE_SETUP.md, DEPLOYMENT.md, IMPLEMENTATION_PLAN.md
├── scripts/                  # verify_db.py, seed.py
├── tests/                    # Backend Pytest suites & Playwright E2E spec
├── Dockerfile                # Production Python 3.12-slim container image for Railway
├── railway.toml              # Railway Docker build, Alembic pre-deploy & /api/health check config
├── .dockerignore             # Excludes .env*, .venv, frontend, node_modules & PDFs from image builds
├── .env.example              # Safe environment variable template (no real credentials)
└── .gitignore                # Excludes secrets, virtualenvs, node_modules & build artifacts
```

---

## Local Development Setup

### 1. Environment Configuration
1. Copy `.env.example` to `.env` in the repository root and replace placeholders with your local **Supabase PostgreSQL** URI and a generated random `SECRET_KEY`:
   ```powershell
   Copy-Item .env.example .env
   ```
   See [`docs/DATABASE_SETUP.md`](docs/DATABASE_SETUP.md) for Supabase Session Pooler (IPv4) vs. Direct IPv6 details and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for Vercel/Railway environment configuration. **Never commit `.env` or real secrets.**

### 2. Backend Setup, Migrations & Synthetic Seeding
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# Verify PostgreSQL connectivity (credentials are redacted automatically)
python scripts/verify_db.py

# Apply database migrations from repo root
alembic -c backend/alembic.ini upgrade head

# Seed synthetic prototype facilities, inventory, demand history, and demo accounts
python scripts/seed.py

# Start FastAPI server (Swagger UI available at http://localhost:8000/api/docs)
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` (Vite proxies `/api/*` to `http://127.0.0.1:8000` cleanly in local development). Role-based quick demo buttons are available directly on `/` and `/login` once seeded.

---

## Testing & Verification

```powershell
# Backend unit, RBAC, MediGrid & live workflow tests (from repository root)
pytest tests/backend/test_unit_logic.py tests/backend/test_api_and_medigrid.py -v

# Frontend unit tests and production build (from frontend/)
cd frontend
npm test
npm run build
```

---

## Security & Prototype Boundaries

- **Hackathon Prototype Disclaimer:** PRANETRA is a **Health Hackathon 3.0** demonstration prototype populated with synthetic facilities, inventory lots, and patient accounts.
- **No Clinical or Emergency Automation:** PRANETRA does **not** diagnose conditions, prescribe medications, dispatch live `108` / `112` ambulances, execute automatic medicine transfers, or collect real Aadhaar numbers.
- **Human-in-the-Loop Controls:** Bed confirmations, SOS acknowledgements, dispensary stock transfers, and compliance penalties require explicit authorised operator action.
- **Credential Hygiene:** Database URLs and signing keys stay strictly server-side; `.gitignore` and `.dockerignore` exclude `.env*` files from Git and Docker contexts.
