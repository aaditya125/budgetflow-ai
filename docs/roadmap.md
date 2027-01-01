# Roadmap

- [x] Core FastAPI gateway with versioned REST API & OpenAPI docs
- [x] SQLite schema with Alembic migrations & WAL mode
- [x] Exact integer `nano_usd` monetary accounting & INR estimate display
- [x] Atomic pre-flight budget reservations (`BEGIN IMMEDIATE`) & conservative holds
- [x] Routing policies (`local_first`, `local_only`, `cloud_only`, `budget_aware_fallback`, `lowest_cost`)
- [x] Ollama, OpenAI, and deterministic Mock provider adapters
- [x] React + TypeScript + Tailwind dashboard (8 pages, responsive)
- [x] Installable Python SDK & runnable examples
- [x] Docker Compose & GitHub Actions CI
- [ ] Additional hosted provider adapters (Anthropic, Gemini)
- [ ] PostgreSQL support for multi-node deployments
- [ ] OpenTelemetry metrics & trace export
- [ ] Streaming SSE completions with incremental token tracking
- [ ] Per-project / per-API-key budgets and multi-user auth
