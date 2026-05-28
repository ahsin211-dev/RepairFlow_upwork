"""OpenAPI / Swagger metadata for CARL API documentation."""

OPENAPI_TITLE = "CARL Backend API"
OPENAPI_VERSION = "1.0.0"
OPENAPI_DESCRIPTION = """
**CARL** (Computer-Assisted Repair Logic) v1 — backend API for AI-assisted automotive repair estimates.

## Workflow

1. **Sync** repair orders from Shop-Ware (`POST /repair-orders/sync`)
2. **Generate** a draft estimate with OpenAI (`POST /estimates/generate/{ro_id}`)
3. **Review** confidence score and escalation reason on the estimate
4. **Advisor action** — approve, reject, or edit (`POST /estimates/{id}/approve|reject|edit`)
5. **Audit** — inspect full AI + human history (`GET /audit-logs/{ro_id}`)

## Mock mode

Leave `SHOPWARE_API_KEY` and `OPENAI_API_KEY` empty to use built-in mock data for local development.

## Authentication

MVP has no auth. Add API keys or OAuth before production deployment.
"""

OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Service and database connectivity checks.",
    },
    {
        "name": "repair-orders",
        "description": "Shop-Ware sync, list, and retrieve repair orders with vehicle and technician data.",
    },
    {
        "name": "estimates",
        "description": "AI draft estimate generation, confidence scoring, and advisor review actions.",
    },
    {
        "name": "audit-logs",
        "description": "Immutable audit trail of AI outputs and human corrections per repair order.",
    },
]

OPENAPI_SERVERS = [
    {"url": "http://localhost:8000", "description": "Local development"},
    {"url": "http://localhost:8000", "description": "Docker Compose (api service)"},
]

SWAGGER_UI_PARAMETERS = {
    "persistAuthorization": True,
    "displayRequestDuration": True,
    "filter": True,
    "tryItOutEnabled": True,
    "docExpansion": "list",
    "defaultModelsExpandDepth": 2,
}
