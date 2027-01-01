# Contributing to BudgetFlow AI

Thank you for contributing to **BudgetFlow AI**! Contributions, bug reports, documentation
improvements, and feature suggestions from students and developers are welcome.

## Development Workflow

1. Fork the repository and create a feature branch:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. Set up the backend & SDK in a virtual environment:
   ```bash
   cd backend
   uv venv --python 3.12
   uv pip install -e ".[dev]" -e "../sdk[dev]"
   ```
3. Set up the frontend:
   ```bash
   cd frontend
   npm install
   ```
4. Never commit `.env` files, real API keys, SQLite databases, or private prompts.

## Quality Checks Before Opening a PR

- Backend & SDK:
  ```bash
  cd backend
  pytest -v tests ../sdk/tests
  ruff check app tests ../sdk/budgetflow ../sdk/tests
  ```
- Frontend:
  ```bash
  cd frontend
  npm run typecheck
  npm test
  npm run build
  ```

## Monetary Accounting Rules

- Never use binary floating-point numbers (`float`) for USD/INR monetary math.
- Use integer `nano_usd` (`1 USD = 1_000_000_000 nano_usd`) or `decimal.Decimal` helpers in
  `backend/app/core/money.py`.
- Preserve atomic `BEGIN IMMEDIATE` reservation behavior and conservative uncertain-failure holds.

## Security & Privacy

- Do not log API keys or prompt/response bodies.
- Report security issues privately by contacting the repository maintainer before public disclosure.
