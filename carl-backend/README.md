# CARL Backend (v1 MVP)

Backend-only FastAPI service for an AI-assisted automotive repair estimate workflow.

## Architecture

```txt
CARL Backend
├── Shop-Ware API poller      → finds repair orders needing estimates
├── RO ingestion service      → stores RO, vehicle, customer, technician notes
├── Historical matcher        → searches prior ROs + canned jobs
├── Estimate generator        → OpenAI creates draft estimate
├── Confidence engine         → approve-ready vs advisor escalation
├── Advisor review API        → approve / reject / edit
└── Audit log                 → AI output + human corrections
```

## Tech stack

- Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic, OpenAI, httpx

## Quick start

```bash
cd carl-backend
cp .env.example .env
docker compose up -d db
pip install -r requirements.txt
alembic upgrade head
python scripts/seed_historical_jobs.py
uvicorn app.main:app --reload --app-dir .
```

Or run everything with Docker:

```bash
docker compose up --build
```

API docs: http://localhost:8000/docs

## Environment variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `SHOPWARE_API_URL` | Shop-Ware API base URL |
| `SHOPWARE_API_KEY` | API key (empty = mock RO data) |
| `OPENAI_API_KEY` | OpenAI key (empty = mock estimates) |
| `OPENAI_MODEL` | Model name (default `gpt-4o-mini`) |
| `POLL_INTERVAL_SECONDS` | Background poll interval (default 300) |
| `GMAIL_ENABLED` | Enable advisor email routing |
| `ADVISOR_NOTIFICATION_EMAIL` | Advisor inbox for notifications |

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/repair-orders/sync` | Pull ROs from Shop-Ware |
| GET | `/repair-orders` | List repair orders |
| GET | `/repair-orders/{ro_id}` | Get repair order |
| POST | `/estimates/generate/{ro_id}` | Generate draft estimate |
| GET | `/estimates/{estimate_id}` | Get estimate |
| POST | `/estimates/{estimate_id}/approve` | Advisor approve |
| POST | `/estimates/{estimate_id}/reject` | Advisor reject |
| POST | `/estimates/{estimate_id}/edit` | Advisor edit line items |
| GET | `/audit-logs/{ro_id}` | Audit trail for RO |

## Database tables

`repair_orders`, `vehicles`, `technician_findings`, `historical_jobs`, `draft_estimates`, `estimate_line_items`, `advisor_reviews`, `audit_logs`, `users`

## Tests

```bash
pytest
```

## Project layout

```txt
carl-backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   ├── schemas/
│   ├── services/
│   ├── api/
│   └── jobs/
├── alembic/
├── tests/
├── scripts/
├── docker-compose.yml
└── requirements.txt
```
