import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Cpu, Loader2, Send, Sparkles } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../context/AppContext";
import { ApiError, api } from "../services/api";
import type { GenerateResponse, ModelItem, RoutingPolicy } from "../types/api";
import { formatMoney, ROUTING_POLICY_LABELS } from "../utils/format";

const SAMPLE_PROMPTS = [
  "Explain database normalization (1NF, 2NF, 3NF) concisely.",
  "How does binary search achieve O(log n) time complexity?",
  "How does BudgetFlow AI prevent runaway API spending?",
];

export const PlaygroundPage: React.FC = () => {
  const { mode, currency, bumpVersion } = useAppContext();
  const [models, setModels] = useState<ModelItem[]>([]);
  const [prompt, setPrompt] = useState(SAMPLE_PROMPTS[0]);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [routing, setRouting] = useState<RoutingPolicy>("local_first");
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [maxOutputTokens, setMaxOutputTokens] = useState(300);
  const [temperature, setTemperature] = useState(0.7);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);

  useEffect(() => {
    void api
      .listModels(true)
      .then((list) => {
        setModels(list.filter((m) => (mode === "demo" ? m.is_demo_model : !m.is_demo_model)));
      })
      .catch(() => setModels([]));
    setSelectedModel("");
  }, [mode]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const resp = await api.generate({
        prompt: prompt.trim(),
        system_prompt: systemPrompt.trim() || undefined,
        routing,
        model: selectedModel || undefined,
        max_output_tokens: maxOutputTokens,
        temperature,
        demo: mode === "demo",
      });
      setResult(resp);
      bumpVersion();
    } catch (err) {
      if (err instanceof ApiError) {
        setError({ code: err.errorCode, message: err.message });
      } else {
        setError({
          code: "network_error",
          message: err instanceof Error ? err.message : "Request failed.",
        });
      }
      setResult(null);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-bf-text">Model Playground</h1>
        <p className="mt-1 text-sm text-bf-muted">
          Test routing policies, pre-flight budget reservations, and cost reporting in{" "}
          <strong className="text-bf-text">{mode === "demo" ? "Demo (mock)" : "Live"}</strong> mode.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Configuration sidebar */}
        <form onSubmit={(e) => void handleSubmit(e)} className="bf-card space-y-4 p-5 lg:col-span-1">
          <div className="flex items-center gap-2 text-sm font-semibold text-bf-text">
            <Cpu className="h-4 w-4 text-bf-accent" /> Routing Configuration
          </div>

          <div>
            <label htmlFor="routing-policy" className="mb-1.5 block text-xs font-medium text-bf-muted">
              Routing Policy
            </label>
            <select
              id="routing-policy"
              className="bf-input"
              value={routing}
              onChange={(e) => setRouting(e.target.value as RoutingPolicy)}
            >
              {Object.entries(ROUTING_POLICY_LABELS).map(([val, label]) => (
                <option key={val} value={val}>
                  {label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="model-select" className="mb-1.5 block text-xs font-medium text-bf-muted">
              Model (optional override)
            </label>
            <select
              id="model-select"
              className="bf-input"
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
            >
              <option value="">Automatic (follow routing policy)</option>
              {models.map((m) => (
                <option key={m.id} value={m.model_name}>
                  {m.display_name} ({m.is_local ? "local" : `$${m.input_cost_per_1m_usd}/1M in`})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="max-tokens" className="mb-1.5 flex justify-between text-xs font-medium text-bf-muted">
              <span>Max Output Tokens</span>
              <span className="font-mono text-bf-text">{maxOutputTokens}</span>
            </label>
            <input
              id="max-tokens"
              type="range"
              min={50}
              max={2000}
              step={50}
              value={maxOutputTokens}
              onChange={(e) => setMaxOutputTokens(Number(e.target.value))}
              className="w-full accent-[#00DFA2]"
            />
            <p className="mt-1 text-[11px] text-bf-muted">
              Strict budget mode bounds hosted reservation cost using this ceiling.
            </p>
          </div>

          <div>
            <label htmlFor="temperature" className="mb-1.5 flex justify-between text-xs font-medium text-bf-muted">
              <span>Temperature</span>
              <span className="font-mono text-bf-text">{temperature.toFixed(1)}</span>
            </label>
            <input
              id="temperature"
              type="range"
              min={0}
              max={1.5}
              step={0.1}
              value={temperature}
              onChange={(e) => setTemperature(Number(e.target.value))}
              className="w-full accent-[#00DFA2]"
            />
          </div>

          <div>
            <label htmlFor="system-prompt" className="mb-1.5 block text-xs font-medium text-bf-muted">
              System Prompt (optional)
            </label>
            <textarea
              id="system-prompt"
              rows={2}
              className="bf-input resize-none"
              placeholder="You are a concise computer science tutor."
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
            />
          </div>

          <button type="submit" disabled={submitting || !prompt.trim()} className="bf-btn-primary w-full">
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            {submitting ? "Sending request..." : "Send Request"}
          </button>
        </form>

        {/* Prompt & output panel */}
        <div className="space-y-4 lg:col-span-2">
          <div className="bf-card p-5">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="playground-prompt" className="text-sm font-semibold text-bf-text">
                Prompt
              </label>
              <div className="flex flex-wrap gap-1.5">
                {SAMPLE_PROMPTS.map((sample, idx) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => setPrompt(sample)}
                    className="rounded-lg border border-bf-border bg-bf-bg px-2 py-1 text-[11px] text-bf-muted transition hover:border-bf-accent/40 hover:text-bf-text"
                  >
                    Sample {idx + 1}
                  </button>
                ))}
              </div>
            </div>
            <textarea
              id="playground-prompt"
              rows={5}
              className="bf-input resize-y font-sans"
              placeholder="Ask anything to test BudgetFlow AI routing and cost enforcement..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />
            <p className="mt-2 text-[11px] text-bf-muted">
              Privacy default: prompts and responses are NOT saved to SQLite unless enabled in Settings.
            </p>
          </div>

          {error && (
            <div className="bf-card border-red-500/40 bg-red-500/10 p-5">
              <div className="flex items-start gap-3">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-400" />
                <div>
                  <h3 className="text-sm font-semibold text-red-200">
                    Request Blocked / Error ({error.code})
                  </h3>
                  <p className="mt-1 text-sm text-red-100/90">{error.message}</p>
                </div>
              </div>
            </div>
          )}

          {result && (
            <div className="bf-card bf-page-enter space-y-4 p-5">
              {/* Animated 3-node routing pipeline */}
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/[0.06] bg-[#060C16]/80 px-4 py-3 text-[11px]">
                <span className="rounded-lg border border-white/[0.1] bg-bf-card px-2.5 py-1 font-medium text-bf-text">
                  Prompt
                </span>
                <svg viewBox="0 0 60 12" className="h-3 w-12 shrink-0" aria-hidden="true">
                  <line
                    x1="2"
                    y1="6"
                    x2="58"
                    y2="6"
                    stroke="#00DFA2"
                    strokeWidth="2"
                    strokeDasharray="4 4"
                    className="bf-flow-dash"
                  />
                </svg>
                <span className="rounded-lg border border-bf-accent/35 bg-bf-accent/10 px-2.5 py-1 font-semibold text-bf-accent">
                  Budget Engine
                </span>
                <svg viewBox="0 0 60 12" className="h-3 w-12 shrink-0" aria-hidden="true">
                  <line
                    x1="2"
                    y1="6"
                    x2="58"
                    y2="6"
                    stroke={result.is_local ? "#00DFA2" : "#22D3EE"}
                    strokeWidth="2"
                    strokeDasharray="4 4"
                    className="bf-flow-dash"
                  />
                </svg>
                <span
                  className={`rounded-lg border px-2.5 py-1 font-mono font-semibold ${
                    result.is_local
                      ? "border-bf-accent/40 bg-bf-accent/15 text-bf-accent"
                      : "border-cyan-400/40 bg-cyan-400/15 text-cyan-200"
                  }`}
                >
                  {result.model}
                </span>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-bf-border pb-3">
                <div className="flex flex-wrap items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-bf-accent" />
                  <span className="text-sm font-semibold text-bf-text">Response</span>
                  {result.demo && (
                    <span className="rounded-full border border-amber-400/35 bg-amber-400/10 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                      Simulated
                    </span>
                  )}
                  <StatusBadge value={result.status} />
                </div>
                <span className="font-mono text-xs text-bf-muted">{result.request_id}</span>
              </div>

              <div className="whitespace-pre-wrap rounded-xl border border-bf-border bg-bf-bg/70 p-4 text-sm leading-relaxed text-bf-text">
                {result.text}
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-bf-border bg-bf-sidebar/70 p-3">
                  <p className="text-[11px] text-bf-muted">Provider / Model</p>
                  <p className="mt-1 font-mono text-xs font-semibold text-bf-text">{result.model}</p>
                  <p className="text-[10px] text-bf-muted">{result.provider}</p>
                </div>
                <div className="rounded-xl border border-bf-border bg-bf-sidebar/70 p-3">
                  <p className="text-[11px] text-bf-muted">Token Usage</p>
                  <p className="mt-1 font-mono text-xs font-semibold text-bf-text">
                    {result.usage.total_tokens} total
                  </p>
                  <p className="text-[10px] text-bf-muted">
                    {result.usage.input_tokens} in / {result.usage.output_tokens} out
                  </p>
                </div>
                <div className="rounded-xl border border-bf-border bg-bf-sidebar/70 p-3">
                  <p className="text-[11px] text-bf-muted">Reported Cost</p>
                  <p className="mt-1 font-mono text-xs font-semibold text-bf-accent">
                    {result.is_local
                      ? "Local ($0 API)"
                      : formatMoney(result.hosted_cost_usd, result.hosted_cost_inr, currency, {
                          precise: true,
                        })}
                  </p>
                  <p className="text-[10px] text-bf-muted">
                    Reserved:{" "}
                    {formatMoney(result.estimated_cost_usd, result.estimated_cost_inr, currency, {
                      precise: true,
                    })}
                  </p>
                </div>
                <div className="rounded-xl border border-bf-border bg-bf-sidebar/70 p-3">
                  <p className="text-[11px] text-bf-muted">Latency</p>
                  <p className="mt-1 font-mono text-xs font-semibold text-bf-text">
                    {result.latency_ms} ms
                  </p>
                  <p className="text-[10px] text-bf-muted">{result.cost_status}</p>
                </div>
              </div>

              <div className="flex items-start gap-2 rounded-xl border border-bf-accent/20 bg-bf-accent/5 p-3 text-xs text-bf-text">
                <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-bf-accent" />
                <div>
                  <span className="font-semibold text-bf-accent">Routing decision: </span>
                  {result.routing_reason}
                  <div className="mt-1 text-[11px] text-bf-muted">{result.currency_note}</div>
                </div>
              </div>
            </div>
          )}

          {!result && !error && (
            <div className="bf-card flex min-h-[180px] flex-col items-center justify-center p-8 text-center text-sm text-bf-muted">
              <Sparkles className="mb-2 h-6 w-6 text-bf-accent/70" />
              Choose a routing policy and click <strong className="text-bf-text">Send Request</strong>{" "}
              to inspect live token counts, cost reservation, and routing rationale.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
