<div align="center">

  <img src="docs/images/logo.svg" alt="BudgetFlow AI Logo" width="320" />

  <h3>Local-first AI cost management for developers.</h3>

  <p>
    Control AI spending <strong>before</strong> a request is sent, track actual usage
    <strong>afterward</strong>, and route prompts between local <strong>Ollama</strong> models
    and hosted AI providers with atomic budget enforcement.
  </p>

  <p>
    <strong>Live Demo (Isolated Mock Mode):</strong>
    <a href="https://budgetflow-ai.vercel.app"><strong>https://budgetflow-ai.vercel.app</strong></a>
  </p>

  <p>
    <a href="https://budgetflow-ai.vercel.app"><img src="https://img.shields.io/badge/Live%20Demo-budgetflow--ai.vercel.app-00DFA2?style=flat-square&logo=vercel&logoColor=041310" alt="Live Demo" /></a>
    <a href="https://github.com/aaditya125/budgetflow-ai/actions"><img src="https://img.shields.io/badge/CI-GitHub%20Actions-00DFA2?style=flat-square&logo=githubactions&logoColor=041310" alt="CI" /></a>
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
    <img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/React-18%20%2B%20TypeScript-61DAFB?style=flat-square&logo=react&logoColor=060B14" alt="React + TypeScript" />
    <img src="https://img.shields.io/badge/License-MIT-22D3EE?style=flat-square" alt="MIT License" />
    <img src="https://img.shields.io/badge/Demo-No%20API%20Key%20Needed-F59E0B?style=flat-square" alt="Credential-free Demo" />
  </p>

</div>

---

## Overview

AI applications can generate unpredictable hosted API bills. **BudgetFlow AI** is an
open-source, local-first AI gateway built by [**aaditya125**](https://github.com/aaditya125)
that gives developers, students, and small teams transparent token tracking, exact USD
monetary accounting (with estimated INR display), atomic pre-flight budget reservations,
and policy-based model routing.

## Key Features

- **Exact Monetary Accounting** — Internal USD billing stored as integer `nano_usd`
  (`1 USD = 1_000_000_000 nano_usd`) using `Decimal` math (zero binary float drift).
- **Atomic Budget Engine** — Daily and monthly limits enforced via SQLite `BEGIN IMMEDIATE`
  reservations so concurrent requests cannot overspend.
- **Conservative Failure Handling** — Releases reservations on confirmed non-billable errors;
  holds reservations conservatively on timeouts or uncertain 5xx outcomes.
- **Strict Budget Mode** — Rejects hosted requests when model pricing or `max_output_tokens`
  cannot be reliably bounded.
- **Policy-Based Model Routing** — `local_first`, `local_only`, `cloud_only`,
  `budget_aware_fallback`, and `lowest_cost`, each with a clear routing explanation.
- **Real & Mock Providers** — Local **Ollama**, hosted **OpenAI** (keys read strictly from
  env vars), and a deterministic **Mock** provider for zero-key demos.
- **INR & USD Display** — Configurable, timestamped USD → INR exchange rate clearly labelled
  as an estimate.
- **Privacy by Default** — Prompt and response content are **not** stored in SQLite unless
  explicitly enabled; logs scrub API keys and bearer tokens.
- **Interactive Dashboard (8 Pages)** — Dashboard, Playground, Analytics, Request History,
  Budgets, Models & Providers, Settings, and Documentation with bespoke aurora-glass UI,
  Space Grotesk typography, smooth transitions, and mobile responsiveness.
- **Python SDK + REST API** — Installable `budgetflow-ai` package, typed responses, error
  hierarchy, runnable examples, and OpenAPI docs.
- **Isolated Demo Mode** — Synthetic data strictly separated (`is_demo = true`) from real
  provider traffic, with one-command seed and reset scripts.

## Screenshots

### Dashboard
![BudgetFlow AI Dashboard](docs/images/dashboard.png)

### Model Playground (with Local-Only Guardrail)
![BudgetFlow AI Playground](docs/images/playground.png)

### Budgets & Atomic Reservations
![BudgetFlow AI Budgets](docs/images/budgets.png)

## Architecture

```mermaid
flowchart TD
    A["AI App / Python SDK / Playground"] --> B["FastAPI Gateway (/api/v1)"]
    B --> C["Model Router"]
    C --> D["Budget Engine"]
    D -->|"BEGIN IMMEDIATE"| E[("SQLite WAL DB")]
    D -->|"Allowed / Local"| F{"Provider Adapter"}
    F -->|"Local"| G["Ollama Daemon"]
    F -->|"Hosted"| H["OpenAI API"]
    F -->|"Demo"| I["Deterministic Mock"]
    G --> J["Settle / Release / Hold"]
    H --> J
    I --> J
    J --> E
    E --> K["React Analytics Dashboard"]
```

## Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, HTTPX |
| **Database** | SQLite (WAL mode, `BEGIN IMMEDIATE` reservation locking) |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons |
| **AI Providers** | Ollama (local), OpenAI (hosted), Deterministic Mock (demo) |
| **Python SDK** | Installable `budgetflow-ai` package with typed dataclasses |
| **Testing** | Pytest (backend + SDK), Vitest + React Testing Library (frontend) |
| **DevOps & CI** | Docker Compose, Nginx, GitHub Actions, Ruff |

## Quick Start

### Option 1: Docker Compose

```bash
git clone https://github.com/aaditya125/budgetflow-ai.git
cd budgetflow-ai
cp .env.example .env
docker compose up --build
```

- Dashboard: `http://localhost:3000`
- Backend API & Swagger UI: `http://localhost:8000/docs`

### Option 2: Local Development (uv + Node.js)

#### 1. Backend & SDK

```bash
cd backend
uv venv --python 3.12
uv pip install -e ".[dev]" -e "../sdk[dev]"

# Apply database migrations (Windows PowerShell)
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload

# macOS / Linux:
# .venv/bin/alembic upgrade head
# .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. Frontend

```bash
cd frontend
npm install          # On Windows PowerShell if scripts are blocked: npm.cmd install
npm run dev          # On Windows PowerShell: npm.cmd run dev
```

Open `http://127.0.0.1:5173`. Demo mode is enabled by default with zero paid API keys.

### Demo Data Commands

```bash
# Re-seed synthetic demo data (real-mode data is untouched)
python scripts/seed_demo.py --reset

# Remove only synthetic demo data
python scripts/reset_demo.py
```

## Python SDK Usage

```python
from budgetflow import BudgetFlow

with BudgetFlow(base_url="http://localhost:8000") as client:
    response = client.generate(
        prompt="Explain database normalization.",
        routing="local_first",
        max_output_tokens=300,
    )
    print(response.text)
    print(response.usage)
    print(response.routing_reason)
    print(f"Hosted cost: ${response.hosted_cost_usd} (~₹{response.hosted_cost_inr} est.)")
```

Run the included examples while the backend is running:

```bash
python examples/basic_request.py
python examples/local_routing.py
```

## Local & Hosted Providers

- **Ollama (local)**: Install [Ollama](https://ollama.com), pull a local model such as
  `ollama pull llama3.2`, then click **Test Connection** inside **Models & Providers**.
  *(Note: tags ending in `-cloud` in `ollama list` execute remotely via Ollama Cloud.)*
- **OpenAI (hosted)**: Set `OPENAI_API_KEY` in `.env` or your shell environment and restart
  the backend. Credentials are never stored in SQLite or exposed to the frontend.

## Testing & Verification

```bash
# Backend + SDK tests & lint
cd backend
.venv\Scripts\pytest.exe -v tests ../sdk/tests
.venv\Scripts\ruff.exe check app tests ../sdk/budgetflow ../sdk/tests

# Frontend typecheck, tests & production build
cd frontend
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

## Project Structure

```text
budgetflow-ai/
├── backend/       FastAPI gateway, budget engine, router, providers, Alembic migrations, tests
├── frontend/      React + TypeScript + Tailwind animated dashboard (8 pages) & Vitest tests
├── sdk/           Installable Python client package (`budgetflow-ai`) & tests
├── examples/      Runnable SDK integration examples
├── scripts/       Demo seed & reset helpers
├── docs/          Architecture, setup, API, Ollama, troubleshooting, roadmap & images
├── .github/       CI workflow & issue templates
├── docker-compose.yml
└── .env.example
```

## Security & Privacy

- Binds to `127.0.0.1` by default — **do not** expose an unauthenticated gateway publicly
  when paid API keys are configured.
- Optional bearer token auth via `BUDGETFLOW_API_KEY` env var.
- Prompt and response text are **not** stored by default.
- Structured JSON logs scrub API keys, bearer tokens, and prompt fields.

## Documentation

- [Architecture Guide](docs/architecture.md)
- [Setup Guide](docs/setup.md)
- [REST API Reference](docs/api.md)
- [Ollama Local Setup](docs/ollama-setup.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Roadmap](docs/roadmap.md)

## Contributing & License

Contributions, bug reports, and feature requests are welcome — see
[CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

Licensed under the [MIT License](LICENSE) © 2027 [**aaditya125**](https://github.com/aaditya125).
