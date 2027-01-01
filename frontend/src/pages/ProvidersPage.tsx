import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Cpu, Loader2, PlugZap, ShieldCheck } from "lucide-react";
import { ErrorState, LoadingState } from "../components/LoadingState";
import { StatusBadge } from "../components/StatusBadge";
import { api } from "../services/api";
import type { ModelItem, ProviderItem, ProviderTestResult } from "../types/api";

export const ProvidersPage: React.FC = () => {
  const [providers, setProviders] = useState<ProviderItem[]>([]);
  const [models, setModels] = useState<ModelItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, ProviderTestResult>>({});
  const [editingPricing, setEditingPricing] = useState<string | null>(null);
  const [inRate, setInRate] = useState("");
  const [outRate, setOutRate] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, m] = await Promise.all([api.listProviders(), api.listModels(true)]);
      setProviders(p);
      setModels(m);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load providers and models.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleTest = async (id: string) => {
    setTestingId(id);
    try {
      const res = await api.testProvider(id);
      setTestResults((prev) => ({ ...prev, [id]: res }));
      await load();
    } finally {
      setTestingId(null);
    }
  };

  const toggleProvider = async (p: ProviderItem) => {
    await api.updateProvider(p.id, { enabled: !p.enabled });
    await load();
  };

  const toggleModel = async (m: ModelItem) => {
    await api.updateModel(m.id, { enabled: !m.enabled });
    await load();
  };

  const startPricingEdit = (m: ModelItem) => {
    setEditingPricing(m.id);
    setInRate(m.input_cost_per_1m_usd);
    setOutRate(m.output_cost_per_1m_usd);
  };

  const savePricing = async (m: ModelItem) => {
    await api.updateModel(m.id, {
      input_cost_per_1m_usd: inRate,
      output_cost_per_1m_usd: outRate,
      pricing_known: true,
    });
    setEditingPricing(null);
    await load();
  };

  if (loading) return <LoadingState label="Loading providers and model catalog..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-bf-text">Models & Providers</h1>
        <p className="mt-1 text-sm text-bf-muted">
          Test provider reachability, toggle model availability, and edit USD per-1M token pricing.
          API keys are read strictly from environment variables and never exposed here.
        </p>
      </div>

      {/* Providers grid */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {providers.map((p) => {
          const testRes = testResults[p.id];
          return (
            <div key={p.id} className="bf-card flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold text-bf-text">{p.name}</h2>
                    <p className="text-xs uppercase tracking-wider text-bf-muted">
                      {p.provider_type} · {p.model_count} model(s)
                    </p>
                  </div>
                  <StatusBadge value={p.connection_status} />
                </div>

                <div className="mt-4 space-y-2 text-xs">
                  <div className="flex justify-between gap-2">
                    <span className="text-bf-muted">Endpoint</span>
                    <span className="truncate font-mono text-bf-text">
                      {p.base_url || "In-process"}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-bf-muted">Credentials</span>
                    <span className="inline-flex items-center gap-1 font-mono text-bf-text">
                      <ShieldCheck className="h-3.5 w-3.5 text-bf-accent" />
                      {p.credentials_source}
                    </span>
                  </div>
                  <div className="flex justify-between gap-2">
                    <span className="text-bf-muted">Timeout</span>
                    <span className="font-mono text-bf-text">{p.timeout_seconds}s</span>
                  </div>
                </div>

                {(testRes || p.last_error) && (
                  <div
                    className={`mt-3 rounded-xl border p-2.5 text-xs ${
                      testRes?.connected
                        ? "border-bf-accent/30 bg-bf-accent/10 text-bf-accent"
                        : "border-bf-border bg-bf-bg/70 text-bf-muted"
                    }`}
                  >
                    <p>{testRes ? testRes.message : p.last_error}</p>
                    {testRes && testRes.latency_ms > 0 && (
                      <p className="mt-1 font-mono text-[10px] opacity-80">
                        Latency: {testRes.latency_ms} ms
                      </p>
                    )}
                    {testRes && testRes.available_models.length > 0 && (
                      <p className="mt-1 font-mono text-[10px] opacity-80">
                        Detected: {testRes.available_models.slice(0, 4).join(", ")}
                      </p>
                    )}
                  </div>
                )}
              </div>

              <div className="mt-4 flex items-center gap-2 border-t border-bf-border pt-3">
                <button
                  type="button"
                  disabled={testingId === p.id}
                  onClick={() => void handleTest(p.id)}
                  className="bf-btn-secondary flex-1 py-2 text-xs"
                >
                  {testingId === p.id ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <PlugZap className="h-3.5 w-3.5 text-bf-accent" />
                  )}
                  Test Connection
                </button>
                <button
                  type="button"
                  onClick={() => void toggleProvider(p)}
                  className={`rounded-xl border px-3 py-2 text-xs font-medium transition ${
                    p.enabled
                      ? "border-bf-accent/35 bg-bf-accent/10 text-bf-accent"
                      : "border-bf-border bg-bf-bg text-bf-muted"
                  }`}
                >
                  {p.enabled ? "On" : "Off"}
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Model Pricing Table */}
      <div className="bf-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-bf-border px-5 py-4">
          <Cpu className="h-4 w-4 text-bf-accent" />
          <h2 className="text-base font-semibold text-bf-text">Configured Models & Pricing</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] text-left text-sm">
            <thead className="bg-bf-sidebar/70 text-[11px] uppercase tracking-wider text-bf-muted">
              <tr>
                <th className="px-5 py-3">Model</th>
                <th className="px-4 py-3">Provider</th>
                <th className="px-4 py-3">Tier</th>
                <th className="px-4 py-3">Input ($ / 1M)</th>
                <th className="px-4 py-3">Output ($ / 1M)</th>
                <th className="px-4 py-3">Scope</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-bf-border/70">
              {models.map((m) => (
                <tr key={m.id} className="hover:bg-bf-card-hover/40">
                  <td className="px-5 py-3">
                    <p className="font-mono text-xs font-semibold text-bf-text">{m.model_name}</p>
                    <p className="text-[11px] text-bf-muted">{m.display_name}</p>
                  </td>
                  <td className="px-4 py-3 text-xs capitalize text-bf-muted">{m.provider_type}</td>
                  <td className="px-4 py-3">
                    <StatusBadge value={m.tier} />
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-bf-text">
                    {editingPricing === m.id ? (
                      <input
                        type="number"
                        step="0.0001"
                        className="bf-input w-24 py-1 text-xs"
                        value={inRate}
                        onChange={(e) => setInRate(e.target.value)}
                      />
                    ) : m.is_local ? (
                      "$0.0000"
                    ) : (
                      `$${m.input_cost_per_1m_usd}`
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-bf-text">
                    {editingPricing === m.id ? (
                      <input
                        type="number"
                        step="0.0001"
                        className="bf-input w-24 py-1 text-xs"
                        value={outRate}
                        onChange={(e) => setOutRate(e.target.value)}
                      />
                    ) : m.is_local ? (
                      "$0.0000"
                    ) : (
                      `$${m.output_cost_per_1m_usd}`
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-bf-muted">
                    {m.is_demo_model ? "Demo only" : "Live"}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      {!m.is_local &&
                        (editingPricing === m.id ? (
                          <button
                            type="button"
                            onClick={() => void savePricing(m)}
                            className="inline-flex items-center gap-1 rounded-lg bg-bf-accent/20 px-2.5 py-1 text-xs font-medium text-bf-accent"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" /> Save
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => startPricingEdit(m)}
                            className="rounded-lg border border-bf-border px-2.5 py-1 text-xs text-bf-muted hover:border-bf-accent/40 hover:text-bf-text"
                          >
                            Edit Price
                          </button>
                        ))}
                      <button
                        type="button"
                        onClick={() => void toggleModel(m)}
                        className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                          m.enabled
                            ? "bg-bf-accent/15 text-bf-accent"
                            : "bg-slate-600/25 text-slate-400"
                        }`}
                      >
                        {m.enabled ? "Enabled" : "Disabled"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
