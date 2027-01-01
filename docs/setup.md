# Setup Guide

## Option 1: Docker Compose (Recommended for Quick Demo)

Prerequisites: Docker & Docker Compose.

```bash
git clone https://github.com/aaditya125/budgetflow-ai.git
cd budgetflow-ai
cp .env.example .env
docker compose up --build
```

- Dashboard: http://localhost:3000
- Backend API & Swagger docs: http://localhost:8000/docs

## Option 2: Local Development (uv + Node.js)

Prerequisites: Python 3.11+ (or `uv`) and Node.js 20+.

### Backend

```bash
cd backend
uv venv --python 3.12
uv pip install -e ".[dev]" -e "../sdk[dev]"
.venv/Scripts/alembic upgrade head   # On macOS/Linux: .venv/bin/alembic upgrade head
.venv/Scripts/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (proxies `/api` and `/health` to `http://127.0.0.1:8000`).

### Demo Data Commands

```bash
# Seed or reset synthetic demo data (real-mode data is untouched)
cd backend
.venv/Scripts/python -m app.scripts.seed_demo --reset
.venv/Scripts/python -m app.scripts.reset_demo
```

## Enabling OpenAI Hosted Provider

Set `OPENAI_API_KEY` in your `.env` (or shell environment) and restart the backend. Never
commit `.env` or paste API keys into the frontend UI or database.

## Optional Gateway Auth

Before exposing BudgetFlow AI beyond `127.0.0.1`, set `BUDGETFLOW_API_KEY` in the
environment and pass `Authorization: Bearer <token>` (or `api_key=...` in the Python SDK).
