# Troubleshooting Guide

## Windows PowerShell: `npm.ps1 cannot be loaded`
PowerShell's default ExecutionPolicy may block `npm.ps1`. Use `npm.cmd` instead:
```powershell
npm.cmd install
npm.cmd run dev
```

## Ollama shows "Connected, no models pulled" or "model not found"
Run `ollama list` to inspect installed tags. Ensure `OLLAMA_DEFAULT_MODEL` matches an
installed local model name, or run `ollama pull llama3.2`.

## OpenAI shows "Key Missing"
Set `OPENAI_API_KEY` in `.env` or your terminal environment and restart the backend server.
Keys are never read from the database or frontend UI.

## Strict mode rejects a request with `strict_budget_unbounded`
Ensure the target hosted model has `pricing_known=true` (configured USD per-1M token rates)
and a positive `max_output_tokens` within the model's configured ceiling.

## Real Mode shows 0 requests
Real mode and Demo mode are intentionally separated. Switch back to **Demo** to inspect
synthetic sample data, or send a live request via Ollama/OpenAI in **Real** mode.
