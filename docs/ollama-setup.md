# Ollama Local Setup Guide

BudgetFlow AI uses [Ollama](https://ollama.com) for zero-API-cost local model inference.

1. Install Ollama for your OS and start the daemon (`http://localhost:11434`).
2. Pull a small local model (for example `llama3.2` or `qwen2.5:3b`):
   ```bash
   ollama pull llama3.2
   ```
3. Note on `-cloud` models: models suffixed with `-cloud` in `ollama list` execute remotely via
   Ollama Cloud rather than purely on your local hardware. Use local weight tags (without
   `-cloud`) for true offline/local inference.
4. Set `OLLAMA_DEFAULT_MODEL=llama3.2` in `.env` (or add the model inside **Models & Providers**).
5. Open **Models & Providers** in BudgetFlow AI and click **Test Connection** on **Ollama (Local)**.
6. Switch the top-bar toggle from **Demo** to **Real** and send a `local_only` or `local_first`
   prompt in the **Playground**.

> Reminder: Local inference avoids hosted per-token API bills, though hardware, RAM, and
> electricity costs still apply.
