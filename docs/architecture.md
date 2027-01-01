# BudgetFlow AI Architecture

BudgetFlow AI sits between your AI applications (Python SDK, REST API, or built-in Playground)
and your inference backends (local Ollama models or hosted APIs such as OpenAI).

```mermaid
flowchart TD
    A[AI App / Python SDK / Playground] --> B[FastAPI Gateway /api/v1]
    B --> C[Model Router]
    C --> D[Budget Engine]
    D -->|BEGIN IMMEDIATE| E[(SQLite WAL DB)]
    D -->|Allowed / Local| F{Provider Adapter}
    F -->|Local| G[Ollama Daemon]
    F -->|Hosted| H[OpenAI API]
    F -->|Demo| I[Deterministic Mock]
    G --> J[Settle / Release / Hold]
    H --> J
    I --> J
    J --> E
    E --> K[React Analytics Dashboard]
```

## Key Engineering Decisions

### 1. Exact Monetary Accounting (`nano_usd`)
- Internal billing currency is **USD**, stored as signed 64-bit integer **nano-dollars**
  (`1 USD = 1_000_000_000 nano_usd`).
- All arithmetic uses Python `decimal.Decimal` and integer math; binary floats are rejected.
- Display conversion to **INR (₹)** uses a configurable, timestamped manual exchange rate and
  is explicitly labelled as an estimate.

### 2. Atomic Pre-Flight Reservations
- Before sending a hosted request, the gateway computes a conservative maximum cost using
  byte-aware input token estimation (with framing overhead buffer) + `max_output_tokens`.
- SQLite `BEGIN IMMEDIATE` serializes reservation writes so concurrent requests cannot read
  stale remaining balance and overspend.
- In **strict mode**, hosted models with unknown pricing or unbounded output limits are
  rejected before dispatch (`HTTP 422`).

### 3. Conservative Failure Handling
- **Success with reported usage**: reservation is reconciled (`state = 'settled'`) to the
  exact calculated cost.
- **Confirmed non-billable failure** (e.g., connect error, HTTP 400/401/404/429): reservation
  is released (`state = 'released'`).
- **Uncertain outcome** (e.g., read timeout after dispatch, HTTP 5xx, malformed JSON):
  reservation stays held (`state = 'uncertain_held'`) conservatively.

### 4. Local-Only Guarantee & Demo Isolation
- `local_only` policy and the global `local_only_global` toggle strictly prevent prompts from
  being dispatched to hosted providers.
- Demo records (`is_demo = true`) and mock models (`provider_type = 'mock'`) are isolated from
  real-mode records so resetting demo data never deletes real usage or budgets.

### 5. Privacy-by-Default Logging
- Prompt and response text are **not stored** in SQLite by default (`store_prompt_content = false`).
- Structured JSON logs scrub API keys (`sk-...`), bearer tokens, and prompt fields.
