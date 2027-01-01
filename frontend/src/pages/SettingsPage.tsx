import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Database, RotateCcw, Save, Shield } from "lucide-react";
import { ErrorState, LoadingState } from "../components/LoadingState";
import { useAppContext } from "../context/AppContext";
import { api } from "../services/api";
import type { RoutingPolicy } from "../types/api";
import { formatDateShort, ROUTING_POLICY_LABELS } from "../utils/format";

export const SettingsPage: React.FC = () => {
  const { refreshSettings, bumpVersion } = useAppContext();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // App settings state
  const [currency, setCurrency] = useState<"USD" | "INR">("INR");
  const [rate, setRate] = useState("84.50");
  const [rateUpdated, setRateUpdated] = useState("");
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [demoMode, setDemoMode] = useState(true);
  const [storePrompts, setStorePrompts] = useState(false);
  const [retentionDays, setRetentionDays] = useState(90);

  // Routing settings state
  const [defaultPolicy, setDefaultPolicy] = useState<RoutingPolicy>("local_first");
  const [localOnlyGlobal, setLocalOnlyGlobal] = useState(false);
  const [fallbackToLocal, setFallbackToLocal] = useState(true);
  const [strictBudgetMode, setStrictBudgetMode] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, r] = await Promise.all([api.getSettings(), api.getRouting()]);
      setCurrency(s.display_currency);
      setRate(s.usd_to_inr_rate);
      setRateUpdated(s.exchange_rate_updated_at);
      setTimezone(s.timezone);
      setDemoMode(s.demo_mode);
      setStorePrompts(s.store_prompt_content);
      setRetentionDays(s.retention_days);

      setDefaultPolicy(r.default_policy);
      setLocalOnlyGlobal(r.local_only_global);
      setFallbackToLocal(r.fallback_to_local);
      setStrictBudgetMode(r.strict_budget_mode);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const showNotice = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 4000);
  };

  const handleSaveAll = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await Promise.all([
        api.updateSettings({
          display_currency: currency,
          usd_to_inr_rate: rate,
          timezone,
          demo_mode: demoMode,
          store_prompt_content: storePrompts,
          retention_days: retentionDays,
        }),
        api.updateRouting({
          default_policy: defaultPolicy,
          local_only_global: localOnlyGlobal,
          fallback_to_local: fallbackToLocal,
          strict_budget_mode: strictBudgetMode,
        }),
      ]);
      await refreshSettings();
      bumpVersion();
      await load();
      showNotice("Settings and routing defaults saved successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings.");
    }
  };

  const handleSeedDemo = async () => {
    const res = await api.seedDemo(true);
    bumpVersion();
    showNotice(res.message);
  };

  const handleResetDemo = async () => {
    const res = await api.resetDemo();
    bumpVersion();
    showNotice(res.message);
  };

  if (loading) return <LoadingState label="Loading settings..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;

  return (
    <form onSubmit={(e) => void handleSaveAll(e)} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-bf-text">Settings</h1>
          <p className="mt-1 text-sm text-bf-muted">
            Currency conversion, timezone, routing defaults, privacy, and isolated demo controls.
          </p>
        </div>
        <button type="submit" className="bf-btn-primary">
          <Save className="h-4 w-4" /> Save Changes
        </button>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-2xl border border-bf-accent/35 bg-bf-accent/10 px-4 py-3 text-sm text-bf-accent">
          <CheckCircle2 className="h-4 w-4" /> {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Currency & Display */}
        <div className="bf-card space-y-4 p-5">
          <h2 className="text-base font-semibold text-bf-text">Currency & Localization</h2>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-bf-muted">Display Currency</label>
              <select
                className="bf-input"
                value={currency}
                onChange={(e) => setCurrency(e.target.value as "USD" | "INR")}
              >
                <option value="INR">INR (₹ — estimated)</option>
                <option value="USD">USD ($ — internal billing)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-bf-muted">
                USD → INR Rate (Manual Est.)
              </label>
              <input
                type="number"
                step="0.01"
                min="1"
                className="bf-input font-mono"
                value={rate}
                onChange={(e) => setRate(e.target.value)}
              />
            </div>
          </div>
          <p className="text-xs text-bf-muted">
            Internal accounting is strictly stored in USD using integer nano-dollars. Converted INR
            amounts are labelled as estimates (last updated {rateUpdated ? formatDateShort(rateUpdated) : "—"}).
          </p>
          <div>
            <label className="mb-1 block text-xs font-medium text-bf-muted">
              Display & Budget Period Timezone
            </label>
            <input
              type="text"
              className="bf-input font-mono"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            />
          </div>
        </div>

        {/* Routing Defaults */}
        <div className="bf-card space-y-4 p-5">
          <h2 className="text-base font-semibold text-bf-text">Routing & Budget Defaults</h2>
          <div>
            <label className="mb-1 block text-xs font-medium text-bf-muted">
              Default Routing Policy
            </label>
            <select
              className="bf-input"
              value={defaultPolicy}
              onChange={(e) => setDefaultPolicy(e.target.value as RoutingPolicy)}
            >
              {Object.entries(ROUTING_POLICY_LABELS).map(([v, label]) => (
                <option key={v} value={v}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-3 text-sm">
            <label className="flex items-start gap-2.5">
              <input
                type="checkbox"
                checked={localOnlyGlobal}
                onChange={(e) => setLocalOnlyGlobal(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-[#00DFA2]"
              />
              <span>
                <strong className="text-bf-text">Global local-only guard</strong>
                <span className="block text-xs text-bf-muted">
                  Refuse all hosted cloud API calls regardless of per-request policy.
                </span>
              </span>
            </label>
            <label className="flex items-start gap-2.5">
              <input
                type="checkbox"
                checked={fallbackToLocal}
                onChange={(e) => setFallbackToLocal(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-[#00DFA2]"
              />
              <span>
                <strong className="text-bf-text">Fallback to local model</strong>
                <span className="block text-xs text-bf-muted">
                  When hosted budgets are exhausted, reroute eligible requests locally.
                </span>
              </span>
            </label>
            <label className="flex items-start gap-2.5">
              <input
                type="checkbox"
                checked={strictBudgetMode}
                onChange={(e) => setStrictBudgetMode(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-[#00DFA2]"
              />
              <span>
                <strong className="text-bf-text">Strict budget mode</strong>
                <span className="block text-xs text-bf-muted">
                  Reject hosted requests whose pricing or output token ceiling is unbounded.
                </span>
              </span>
            </label>
          </div>
        </div>

        {/* Privacy & Retention */}
        <div className="bf-card space-y-4 p-5">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-bf-accent" />
            <h2 className="text-base font-semibold text-bf-text">Privacy & Retention</h2>
          </div>
          <label className="flex items-start gap-2.5 text-sm">
            <input
              type="checkbox"
              checked={storePrompts}
              onChange={(e) => setStorePrompts(e.target.checked)}
              className="mt-0.5 h-4 w-4 accent-[#00DFA2]"
            />
            <span>
              <strong className="text-bf-text">Store prompt & response text in SQLite</strong>
              <span className="block text-xs text-bf-muted">
                Disabled by default for privacy. Only metadata (tokens, cost, latency, routing reason)
                is saved when off.
              </span>
            </span>
          </label>
          <div>
            <label className="mb-1 block text-xs font-medium text-bf-muted">
              Metadata Retention (days)
            </label>
            <input
              type="number"
              min={1}
              max={3650}
              className="bf-input w-36 font-mono"
              value={retentionDays}
              onChange={(e) => setRetentionDays(Number(e.target.value))}
            />
          </div>
        </div>

        {/* Demo Mode Isolation */}
        <div className="bf-card space-y-4 p-5">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-amber-400" />
            <h2 className="text-base font-semibold text-bf-text">Demo Mode & Synthetic Data</h2>
          </div>
          <label className="flex items-start gap-2.5 text-sm">
            <input
              type="checkbox"
              checked={demoMode}
              onChange={(e) => setDemoMode(e.target.checked)}
              className="mt-0.5 h-4 w-4 accent-[#00DFA2]"
            />
            <span>
              <strong className="text-bf-text">Default to isolated Demo mode</strong>
              <span className="block text-xs text-bf-muted">
                Runs completely without paid API keys using synthetic history and deterministic mocks.
              </span>
            </span>
          </label>
          <div className="flex flex-wrap gap-2.5 pt-2">
            <button type="button" onClick={() => void handleSeedDemo()} className="bf-btn-secondary">
              <Database className="h-4 w-4 text-bf-accent" /> Re-seed Demo Data
            </button>
            <button type="button" onClick={() => void handleResetDemo()} className="bf-btn-danger">
              <RotateCcw className="h-4 w-4" /> Reset Demo Data
            </button>
          </div>
          <p className="text-[11px] text-bf-muted">
            Resetting demo data only removes records flagged <code className="font-mono">is_demo=true</code>.
            Real-mode requests and budgets are never affected.
          </p>
        </div>
      </div>
    </form>
  );
};
