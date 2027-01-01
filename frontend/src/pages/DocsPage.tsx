import React from "react";
import { BookOpen, ExternalLink, Lock, Terminal } from "lucide-react";

const CODE_SDK = `from budgetflow import BudgetFlow

client = BudgetFlow(base_url="http://localhost:8000")

response = client.generate(
    prompt="Explain database normalization.",
    routing="local_first",
    max_output_tokens=300,
)

print(response.text)
print(response.usage)
print(response.routing_reason)`;

const CODE_CURL = `curl -X POST http://localhost:8000/api/v1/generate \\
  -H "Content-Type: application/json" \\
  -d '{
    "prompt": "Explain binary search.",
    "routing": "local_first",
    "max_output_tokens": 200
  }'`;

export const DocsPage: React.FC = () => (
  <div className="space-y-6">
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-bf-text">Documentation</h1>
      <p className="mt-1 text-sm text-bf-muted">
        Quick-start snippets, routing policies, architecture overview, and safety checklist.
      </p>
    </div>

    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      <div className="bf-card p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-bf-text">
          <BookOpen className="h-4 w-4 text-bf-accent" /> Interactive OpenAPI Specs
        </div>
        <p className="mt-2 text-xs text-bf-muted">
          The FastAPI gateway serves versioned REST routes under <code className="font-mono">/api/v1</code>{" "}
          with full Pydantic validation and interactive Swagger / ReDoc schemas.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <a
            href={
              import.meta.env.VITE_STATIC_DEMO === "true"
                ? "https://github.com/aaditya125/budgetflow-ai/blob/main/docs/api.md"
                : "http://127.0.0.1:8000/docs"
            }
            target="_blank"
            rel="noreferrer"
            className="bf-btn-secondary text-xs"
          >
            {import.meta.env.VITE_STATIC_DEMO === "true" ? "API Reference" : "Swagger UI"}{" "}
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
          <a
            href={
              import.meta.env.VITE_STATIC_DEMO === "true"
                ? "https://github.com/aaditya125/budgetflow-ai"
                : "http://127.0.0.1:8000/redoc"
            }
            target="_blank"
            rel="noreferrer"
            className="bf-btn-secondary text-xs"
          >
            {import.meta.env.VITE_STATIC_DEMO === "true" ? "GitHub Repo" : "ReDoc"}{" "}
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      <div className="bf-card p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-bf-text">
          <Lock className="h-4 w-4 text-amber-400" /> Safety & Deployment Notes
        </div>
        <ul className="mt-2 space-y-1.5 text-xs text-bf-muted">
          <li>• Binds to <code className="font-mono">127.0.0.1</code> by default.</li>
          <li>• Reads <code className="font-mono">OPENAI_API_KEY</code> strictly from environment variables.</li>
          <li>• Never stores prompt or response text unless opted in via Settings.</li>
          <li>• Do not expose an unauthenticated gateway publicly if paid keys are configured.</li>
        </ul>
      </div>
    </div>

    <div className="bf-card p-5">
      <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-bf-text">
        <Terminal className="h-4 w-4 text-bf-accent" /> Python SDK Quick Start
      </div>
      <pre className="overflow-x-auto rounded-xl border border-bf-border bg-bf-bg p-4 font-mono text-xs leading-relaxed text-bf-text">
        {CODE_SDK}
      </pre>
    </div>

    <div className="bf-card p-5">
      <h2 className="mb-3 text-sm font-semibold text-bf-text">REST API Example (cURL)</h2>
      <pre className="overflow-x-auto rounded-xl border border-bf-border bg-bf-bg p-4 font-mono text-xs leading-relaxed text-bf-text">
        {CODE_CURL}
      </pre>
    </div>

    <div className="bf-card p-5">
      <h2 className="mb-3 text-sm font-semibold text-bf-text">Routing Policies Explained</h2>
      <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
        {[
          ["local_first", "Prefers configured local models first to keep hosted API spend at zero; falls back to lowest-cost cloud model if no local model is available."],
          ["local_only", "Strictly executes on local models only. Never sends prompts to a hosted provider."],
          ["cloud_only", "Routes strictly to configured hosted cloud models subject to active budget reservation checks."],
          ["budget_aware_fallback", "Uses cloud model when budget allows; automatically reroutes to local model if budget is exhausted."],
          ["lowest_cost", "Selects the eligible model with the lowest conservative estimated max cost for the prompt."],
        ].map(([policy, desc]) => (
          <div key={policy} className="rounded-xl border border-bf-border bg-bf-sidebar/70 p-3.5">
            <p className="font-mono font-semibold text-bf-accent">{policy}</p>
            <p className="mt-1.5 text-bf-muted">{desc}</p>
          </div>
        ))}
      </div>
    </div>
  </div>
);
