# API

Key endpoints:

- `GET /health`
- `GET /metrics`
- `GET /assets`
- `POST /assets/ingest`
- `GET /jobs`
- `GET /jobs/{job_id}`
- `POST /jobs/{job_id}/cancel`
- `POST /search`
- `GET /providers`
- `POST /providers/chat`
- `WS /jobs/stream`

Authentication:

- Pass `x-api-key` with one of the configured API keys.
- Optional JWT bearer auth is enabled when `security.jwt_secret` is configured.

Swagger UI is available at `/docs`.

