# CARL v1 Backend

Backend-only FastAPI MVP for an AI-assisted automotive repair estimate workflow (RepairFlow / CARL).

## Architecture

```txt
Shop-Ware poller → RO ingestion → Historical matcher → OpenAI estimate generator
       → Confidence engine → Advisor review API → Audit log
```

## Stack

- Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Pydantic, OpenAI, httpx

## Quick start

```bash
cd carl-backend
cp .env.example .env
docker compose up -d db
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Docker (API + Postgres)

```bash
cp .env.example .env
docker compose up --build
```

Optional background poller:

```bash
docker compose --profile poller up --build
```

## Core endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health + DB check |
| POST | `/repair-orders/sync` | Pull ROs from Shop-Ware (mock if no API key) |
| GET | `/repair-orders` | List repair orders |
| GET | `/repair-orders/{ro_id}` | Get repair order |
| POST | `/estimates/generate/{ro_id}` | Generate draft estimate |
| GET | `/estimates/{estimate_id}` | Get estimate |
| POST | `/estimates/{estimate_id}/approve` | Advisor approve |
| POST | `/estimates/{estimate_id}/reject` | Advisor reject |
| POST | `/estimates/{estimate_id}/edit` | Advisor edit line items |
| GET | `/audit-logs/{ro_id}` | Audit trail for RO |

## Background job

```bash
python -m app.jobs.poll_shopware          # once
python -m app.jobs.poll_shopware --loop  # continuous
```

## Configuration

See `.env.example`. Without `OPENAI_API_KEY`, estimate generation uses deterministic mock line items. Without `SHOPWARE_API_KEY`, sync returns sample Shop-Ware payloads.

## Tests

```bash
pytest
```

## Database tables

`repair_orders`, `vehicles`, `technician_findings`, `historical_jobs`, `draft_estimates`, `estimate_line_items`, `advisor_reviews`, `audit_logs`, `users`
