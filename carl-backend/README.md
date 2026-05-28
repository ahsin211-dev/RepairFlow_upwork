# CARL Backend (v1 MVP)

Backend-only **FastAPI** service for an AI-assisted automotive repair estimate workflow (RepairFlow / CARL).

Interactive API documentation is built in via **OpenAPI 3** — use **Swagger UI** to explore and call every endpoint without a separate client.

---

## Table of contents

- [Architecture](#architecture)
- [Core workflow](#core-workflow)
- [Swagger / OpenAPI](#swagger--openapi)
- [Prerequisites](#prerequisites)
- [Setup guide](#setup-guide)
- [Environment variables](#environment-variables)
- [API reference](#api-reference)
- [Example session (curl)](#example-session-curl)
- [Database](#database)
- [Background jobs](#background-jobs)
- [Project layout](#project-layout)
- [Tests](#tests)
- [Production notes](#production-notes)

---

## Architecture

High-level system map:

```mermaid
flowchart TB
    subgraph external [External systems]
        SW[Shop-Ware API]
        OAI[OpenAI API]
        GM[Gmail / Workspace]
    end

    subgraph carl [CARL Backend - FastAPI]
        POLL[Background poller]
        SYNC["POST /repair-orders/sync"]
        ING[RO ingestion service]
        MATCH[Historical matcher]
        GEN[Estimate generator]
        CONF[Confidence engine]
        ADV[Advisor review API]
        AUD[Audit log service]
    end

    DB[(PostgreSQL)]

    SW --> POLL
    SW --> SYNC
    POLL --> ING
    SYNC --> ING
    ING --> DB
    MATCH --> DB
    ING --> MATCH
    MATCH --> GEN
    GEN --> OAI
    GEN --> CONF
    CONF --> ADV
    ADV --> AUD
    GEN --> AUD
    ADV --> GM
    AUD --> DB
```

### Components

| Component | Module | Responsibility |
|-----------|--------|----------------|
| Shop-Ware poller | `app/jobs/poll_shopware.py` | Periodic pull of ROs with status *Needs Estimate* |
| Manual sync | `app/api/repair_orders.py` | On-demand Shop-Ware sync |
| RO ingestion | `app/services/ro_ingestion.py` | Persist RO, vehicle, customer, technician findings |
| Historical matcher | `app/services/historical_matcher.py` | Match vehicle to `historical_jobs` / canned jobs |
| Estimate generator | `app/services/estimate_generator.py` | OpenAI draft estimate + line items |
| Confidence engine | `app/services/confidence_engine.py` | `approve_ready` flag + escalation reason |
| Advisor review | `app/api/estimates.py` | Approve, reject, edit |
| Audit log | `app/services/audit_service.py` | Immutable AI + human event trail |
| Gmail router | `app/services/gmail_router.py` | Advisor email notifications (placeholder) |

### Request flow (estimate path)

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant SW as Shop-Ware
    participant DB as PostgreSQL
    participant AI as OpenAI

    Client->>API: POST /repair-orders/sync
    API->>SW: Fetch Needs Estimate ROs
    SW-->>API: RO payloads
    API->>DB: Upsert RO + vehicle + findings

    Client->>API: POST /estimates/generate/{ro_id}
    API->>DB: Load RO + historical jobs
    API->>AI: Generate line items
    AI-->>API: JSON estimate
    API->>API: Confidence scoring
    API->>DB: Save estimate + audit log
    API-->>Client: estimate_id, confidence, approve_ready

    Client->>API: POST /estimates/{id}/approve
    API->>DB: Update status + advisor_review + audit
```

---

## Core workflow

1. **Ingest** — Shop-Ware poller or `POST /repair-orders/sync` loads repair orders.
2. **Match** — Historical matcher finds similar canned/prior jobs.
3. **Generate** — OpenAI (or mock) produces draft line items.
4. **Score** — Confidence engine sets `approve_ready` and `escalation_reason`.
5. **Review** — Advisor approves, rejects, or edits via API.
6. **Audit** — Every AI and human action is stored in `audit_logs`.

---

## Swagger / OpenAPI

FastAPI generates an OpenAPI 3 schema automatically. CARL configures tagged groups, descriptions, and request examples for a usable **Swagger UI**.

| URL | Purpose |
|-----|---------|
| [http://localhost:8000/](http://localhost:8000/) | Redirects to Swagger UI |
| [http://localhost:8000/docs](http://localhost:8000/docs) | **Swagger UI** — try endpoints in the browser |
| [http://localhost:8000/redoc](http://localhost:8000/redoc) | **ReDoc** — alternate readable docs |
| [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json) | Raw OpenAPI 3 JSON (import into Postman, Insomnia, etc.) |

### Using Swagger UI

1. Start the API (see [Setup guide](#setup-guide)).
2. Open **http://localhost:8000/docs**.
3. Expand a tag (`repair-orders`, `estimates`, …).
4. Click **Try it out** on an endpoint, fill parameters/body, then **Execute**.
5. Recommended first calls:
   - `GET /health`
   - `POST /repair-orders/sync`
   - `GET /repair-orders`
   - `POST /estimates/generate/{ro_id}` (use an `ro_id` from sync)

OpenAPI metadata lives in `app/openapi.py`; per-route summaries are on handlers under `app/api/`.

### Export for other tools

```bash
curl -s http://localhost:8000/openapi.json -o carl-openapi.json
```

Import `carl-openapi.json` into Postman (**Import → File**) or any OpenAPI-compatible client.

---

## Prerequisites

- **Python 3.12+**
- **Docker** and **Docker Compose** (for PostgreSQL)
- Optional: Shop-Ware API key, OpenAI API key (mock mode works without them)

---

## Setup guide

### Option A — Local Python + Docker database (recommended for development)

```bash
cd carl-backend

# 1. Environment
cp .env.example .env
# Edit .env if you have real API keys

# 2. Start PostgreSQL
docker compose up -d db

# 3. Python virtual environment (optional but recommended)
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 4. Dependencies
pip install -r requirements.txt

# 5. Database migrations
alembic upgrade head

# 6. Seed historical / canned jobs (improves matcher + confidence)
python scripts/seed_historical_jobs.py

# 7. Run API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify:

- Health: http://localhost:8000/health
- Swagger: http://localhost:8000/docs

### Option B — Full stack with Docker Compose

```bash
cd carl-backend
cp .env.example .env
docker compose up --build
```

In another terminal, run migrations inside the API container:

```bash
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_historical_jobs.py
```

### Disable background polling (tests / debugging)

Set in `.env`:

```env
DISABLE_POLL_LOOP=true
```

Or export before starting:

```bash
export DISABLE_POLL_LOOP=true
uvicorn app.main:app --reload
```

---

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | `postgresql://carl:carl@localhost:5432/carl` | PostgreSQL connection string |
| `SHOPWARE_API_URL` | No | `https://api.shop-ware.com` | Shop-Ware base URL |
| `SHOPWARE_API_KEY` | No | *(empty)* | Empty = mock repair orders |
| `OPENAI_API_KEY` | No | *(empty)* | Empty = mock AI estimates |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | OpenAI chat model |
| `POLL_INTERVAL_SECONDS` | No | `300` | Shop-Ware background poll interval |
| `DISABLE_POLL_LOOP` | No | `false` | Set `true` to disable background poller |
| `GMAIL_ENABLED` | No | `false` | Enable advisor email routing |
| `GMAIL_SERVICE_ACCOUNT_JSON` | No | *(empty)* | Google service account JSON path/content |
| `ADVISOR_NOTIFICATION_EMAIL` | No | *(empty)* | Advisor inbox for notifications |

---

## API reference

| Method | Path | Tag | Description |
|--------|------|-----|-------------|
| `GET` | `/health` | health | API + DB health |
| `POST` | `/repair-orders/sync` | repair-orders | Pull from Shop-Ware |
| `GET` | `/repair-orders` | repair-orders | List ROs (paginated) |
| `GET` | `/repair-orders/{ro_id}` | repair-orders | Get single RO |
| `POST` | `/estimates/generate/{ro_id}` | estimates | AI draft estimate |
| `GET` | `/estimates/{estimate_id}` | estimates | Get estimate + line items |
| `POST` | `/estimates/{estimate_id}/approve` | estimates | Advisor approve |
| `POST` | `/estimates/{estimate_id}/reject` | estimates | Advisor reject |
| `POST` | `/estimates/{estimate_id}/edit` | estimates | Advisor edit line items |
| `GET` | `/audit-logs/{ro_id}` | audit-logs | Audit trail for RO |

Full schemas and **Try it out** examples: **http://localhost:8000/docs**

---

## Example session (curl)

```bash
# Health
curl -s http://localhost:8000/health | jq

# Sync mock Shop-Ware data
curl -s -X POST http://localhost:8000/repair-orders/sync | jq

# List repair orders
curl -s http://localhost:8000/repair-orders | jq

# Generate estimate for RO id 1
curl -s -X POST http://localhost:8000/estimates/generate/1 | jq

# Get estimate
curl -s http://localhost:8000/estimates/1 | jq

# Approve
curl -s -X POST "http://localhost:8000/estimates/1/approve?reviewer_id=1" | jq

# Audit trail
curl -s http://localhost:8000/audit-logs/1 | jq
```

---

## Database

### Tables

| Table | Purpose |
|-------|---------|
| `repair_orders` | Shop RO header + status |
| `vehicles` | VIN, year, make, model, mileage |
| `technician_findings` | Per-RO technician notes |
| `historical_jobs` | Prior ROs + canned jobs for matching |
| `draft_estimates` | AI-generated estimates |
| `estimate_line_items` | Labor / parts / fee lines |
| `advisor_reviews` | Approve / reject / edit records |
| `audit_logs` | AI + human change history |
| `users` | Advisor accounts (future auth) |

### Migrations

```bash
alembic upgrade head          # apply
alembic revision --autogenerate -m "description"   # new migration (dev)
```

---

## Background jobs

| Job | Location | Behavior |
|-----|----------|----------|
| Shop-Ware poll | `app/jobs/poll_shopware.py` | Runs on app startup every `POLL_INTERVAL_SECONDS` |

Same ingestion logic as `POST /repair-orders/sync`. Disable with `DISABLE_POLL_LOOP=true`.

---

## Project layout

```txt
carl-backend/
├── app/
│   ├── main.py              # FastAPI app + Swagger config
│   ├── openapi.py           # OpenAPI tags, description, Swagger UI settings
│   ├── config.py
│   ├── database.py
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic request/response + Swagger examples
│   ├── services/            # Business logic
│   ├── api/                 # HTTP routes (documented for OpenAPI)
│   └── jobs/                # Background poller
├── alembic/                 # DB migrations
├── scripts/                 # seed_historical_jobs.py
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Tests

```bash
cd carl-backend
pip install -r requirements.txt
DISABLE_POLL_LOOP=true python -m pytest -v
```

Includes health, full workflow, and OpenAPI/Swagger endpoint checks.

---

## Production notes

- Add authentication (API keys or OAuth) before exposing publicly.
- Restrict CORS in `app/main.py` (currently `allow_origins=["*"]` for local Swagger).
- Set real `SHOPWARE_API_KEY` and `OPENAI_API_KEY`.
- Run migrations on deploy: `alembic upgrade head`.
- Disable mock mode and verify advisor email integration when enabling `GMAIL_ENABLED`.

---

## Tech stack

Python 3.12 · FastAPI · PostgreSQL · SQLAlchemy · Alembic · Pydantic · OpenAI · httpx · Docker

**Out of scope (v1):** frontend, chatbot UI, vector search, multi-agent orchestration.
