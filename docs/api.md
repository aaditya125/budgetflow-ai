# REST API Reference

Base URL (local default): `http://127.0.0.1:8000`
Interactive OpenAPI docs: `/docs` (Swagger UI) and `/redoc`.

If `BUDGETFLOW_API_KEY` is configured, include `Authorization: Bearer <token>` or
`X-API-Key: <token>` on all `/api/v1/*` requests.

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Gateway and SQLite health check |
| `POST` | `/api/v1/generate` | Route prompt, enforce budget reservation, invoke provider |
| `GET` | `/api/v1/usage/summary` | Dashboard KPIs, warnings, recent requests (`?mode=demo\|real`) |
| `GET` | `/api/v1/usage/daily` | Daily hosted spend & request counts (`?days=7&mode=demo\|real`) |
| `GET` | `/api/v1/usage/distribution` | Request & cost breakdown by model tier |
| `GET` | `/api/v1/requests` | Paginated, filterable request metadata log |
| `GET` | `/api/v1/requests/{id}` | Request metadata and budget reservation details |
| `GET` | `/api/v1/budgets` | List daily/monthly budgets with live utilization |
| `POST` | `/api/v1/budgets` | Create a budget |
| `PATCH` | `/api/v1/budgets/{id}` | Update budget limit, threshold, or exceeded action |
| `DELETE` | `/api/v1/budgets/{id}` | Delete a budget |
| `GET` | `/api/v1/providers` | List configured providers (never exposes API keys) |
| `PATCH` | `/api/v1/providers/{id}` | Update provider endpoint, enabled flag, or timeout |
| `POST` | `/api/v1/providers/{id}/test` | Run live connection test |
| `GET` | `/api/v1/models` | List model configs and pricing |
| `POST` | `/api/v1/models` | Add a new model config |
| `PATCH` | `/api/v1/models/{id}` | Update model pricing, limits, or enabled state |
| `GET` | `/api/v1/routing` | Get global routing defaults |
| `PUT` | `/api/v1/routing` | Update routing policy, local-only guard, strict mode |
| `GET` | `/api/v1/settings` | Get currency, exchange rate, timezone, privacy settings |
| `PUT` | `/api/v1/settings` | Update app settings |
| `POST` | `/api/v1/demo/seed` | Seed synthetic demo data (`?reset_first=true\|false`) |
| `POST` | `/api/v1/demo/reset` | Delete synthetic demo data without affecting real data |

## Error Envelope

All errors return consistent JSON:

```json
{
  "error_code": "budget_exceeded",
  "message": "Monthly budget 'Real Cap' exceeded...",
  "details": {}
}
```
