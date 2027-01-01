import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2, Wallet, X } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "../components/LoadingState";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../context/AppContext";
import { api } from "../services/api";
import type { BudgetItem } from "../types/api";
import { formatMoney } from "../utils/format";

export const BudgetsPage: React.FC = () => {
  const { mode, currency, settings, dataVersion, bumpVersion } = useAppContext();
  const [budgets, setBudgets] = useState<BudgetItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [period, setPeriod] = useState<"daily" | "monthly">("monthly");
  const [limitUsd, setLimitUsd] = useState("10.00");
  const [warningPct, setWarningPct] = useState(80);
  const [timezone, setTimezone] = useState(settings?.timezone || "Asia/Kolkata");
  const [exceededAction, setExceededAction] = useState<"reject" | "fallback_local">("fallback_local");
  const [strictMode, setStrictMode] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listBudgets(mode);
      setBudgets(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load budgets.");
    } finally {
      setLoading(false);
    }
  }, [mode]);

  useEffect(() => {
    void load();
  }, [load, dataVersion]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await api.createBudget({
        name: name.trim(),
        period,
        limit_usd: limitUsd,
        warning_threshold_pct: warningPct,
        timezone,
        exceeded_action: exceededAction,
        strict_mode: strictMode,
        enabled: true,
        is_demo: mode === "demo",
      });
      setShowModal(false);
      setName("");
      bumpVersion();
      await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to create budget.");
    } finally {
      setSaving(false);
    }
  };

  const toggleEnabled = async (b: BudgetItem) => {
    await api.updateBudget(b.id, { enabled: !b.enabled });
    bumpVersion();
    await load();
  };

  const toggleAction = async (b: BudgetItem) => {
    await api.updateBudget(b.id, {
      exceeded_action: b.exceeded_action === "reject" ? "fallback_local" : "reject",
    });
    bumpVersion();
    await load();
  };

  const handleDelete = async (id: string) => {
    await api.deleteBudget(id);
    bumpVersion();
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-bf-text">Budgets</h1>
          <p className="mt-1 text-sm text-bf-muted">
            Configure daily and monthly limits with atomic pre-flight reservations in{" "}
            <strong className="text-bf-text">{mode === "demo" ? "Demo" : "Real"}</strong> mode.
          </p>
        </div>
        <button type="button" onClick={() => setShowModal(true)} className="bf-btn-primary">
          <Plus className="h-4 w-4" /> New Budget
        </button>
      </div>

      {loading ? (
        <LoadingState label="Loading budgets..." />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : budgets.length === 0 ? (
        <EmptyState
          title="No budgets configured for this mode"
          description="Create a daily or monthly budget guardrail to protect hosted AI API spend."
          action={
            <button type="button" onClick={() => setShowModal(true)} className="bf-btn-primary">
              <Plus className="h-4 w-4" /> Create First Budget
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {budgets.map((b) => {
            const pct = Math.min(100, b.utilization_pct);
            const barColor =
              b.status === "exceeded" ? "#EF4444" : b.status === "warning" ? "#F59E0B" : "#00DFA2";
            return (
              <div key={b.id} className="bf-card flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Wallet className="h-4 w-4 text-bf-accent" />
                        <h2 className="text-base font-semibold text-bf-text">{b.name}</h2>
                        <StatusBadge value={b.status} />
                      </div>
                      <p className="mt-1 text-xs text-bf-muted">
                        {b.period.toUpperCase()} · Period {b.period_key} · TZ {b.timezone}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => void handleDelete(b.id)}
                      className="rounded-lg p-1.5 text-bf-muted transition hover:bg-red-500/15 hover:text-red-300"
                      aria-label={`Delete ${b.name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>

                  <div className="mt-4 flex items-baseline justify-between">
                    <span className="text-2xl font-bold text-bf-text">
                      {formatMoney(b.limit_usd, b.limit_inr_estimate, currency)}
                    </span>
                    <span className="text-sm font-semibold" style={{ color: barColor }}>
                      {b.utilization_pct.toFixed(1)}% used
                    </span>
                  </div>

                  <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-[#060C16] ring-1 ring-white/[0.06]">
                    <div
                      className="bf-progress-shimmer h-full rounded-full transition-all duration-700"
                      style={{
                        width: `${pct}%`,
                        backgroundImage:
                          b.status === "exceeded"
                            ? "linear-gradient(90deg, #EF4444, #F97316)"
                            : b.status === "warning"
                            ? "linear-gradient(90deg, #F59E0B, #FBBF24)"
                            : "linear-gradient(90deg, #00DFA2, #22D3EE)",
                      }}
                    />
                  </div>

                  <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                    <div className="rounded-xl bg-bf-bg/70 p-2.5">
                      <p className="text-bf-muted">Settled (USD)</p>
                      <p className="mt-0.5 font-mono font-semibold text-bf-text">${b.settled_usd}</p>
                    </div>
                    <div className="rounded-xl bg-bf-bg/70 p-2.5">
                      <p className="text-bf-muted">In-Flight / Held</p>
                      <p className="mt-0.5 font-mono font-semibold text-amber-300">
                        ${(Number(b.reserved_usd) + Number(b.uncertain_held_usd)).toFixed(6)}
                      </p>
                    </div>
                    <div className="rounded-xl bg-bf-bg/70 p-2.5">
                      <p className="text-bf-muted">Remaining</p>
                      <p className="mt-0.5 font-mono font-semibold text-bf-accent">
                        {formatMoney(b.remaining_usd, b.remaining_inr_estimate, currency, {
                          precise: true,
                        })}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-bf-border pt-3 text-xs">
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => void toggleAction(b)}
                      className="rounded-lg border border-bf-border bg-bf-sidebar px-2.5 py-1 text-bf-text transition hover:border-bf-accent/40"
                    >
                      On exceed:{" "}
                      <strong className="text-bf-accent">
                        {b.exceeded_action === "fallback_local" ? "Local Fallback" : "Reject"}
                      </strong>
                    </button>
                    <span className="rounded-lg border border-bf-border bg-bf-bg/60 px-2.5 py-1 text-bf-muted">
                      Warn ≥ {b.warning_threshold_pct}%
                    </span>
                    {b.strict_mode && (
                      <span className="rounded-lg border border-sky-400/25 bg-sky-400/10 px-2.5 py-1 text-sky-300">
                        Strict Mode
                      </span>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => void toggleEnabled(b)}
                    className={`rounded-lg px-2.5 py-1 font-medium transition ${
                      b.enabled
                        ? "bg-bf-accent/15 text-bf-accent"
                        : "bg-slate-600/25 text-slate-400"
                    }`}
                  >
                    {b.enabled ? "Enabled" : "Paused"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Budget Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <form onSubmit={(e) => void handleCreate(e)} className="bf-card w-full max-w-lg space-y-4 p-6">
            <div className="flex items-center justify-between border-b border-bf-border pb-3">
              <h2 className="text-base font-semibold text-bf-text">Create {mode === "demo" ? "Demo" : "Real"} Budget</h2>
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="rounded-lg p-1 text-bf-muted hover:text-bf-text"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {formError && (
              <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
                {formError}
              </div>
            )}

            <div>
              <label className="mb-1 block text-xs font-medium text-bf-muted">Budget Name</label>
              <input
                type="text"
                required
                className="bf-input"
                placeholder="e.g. Monthly OpenAI Cap"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-bf-muted">Period</label>
                <select
                  className="bf-input"
                  value={period}
                  onChange={(e) => setPeriod(e.target.value as "daily" | "monthly")}
                >
                  <option value="daily">Daily</option>
                  <option value="monthly">Monthly</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-bf-muted">Limit (USD)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  className="bf-input font-mono"
                  value={limitUsd}
                  onChange={(e) => setLimitUsd(e.target.value)}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-bf-muted">
                  Warning Threshold (%)
                </label>
                <input
                  type="number"
                  min={1}
                  max={100}
                  className="bf-input font-mono"
                  value={warningPct}
                  onChange={(e) => setWarningPct(Number(e.target.value))}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-bf-muted">Timezone (IANA)</label>
                <input
                  type="text"
                  required
                  className="bf-input"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-bf-muted">
                When Budget Exhausted
              </label>
              <select
                className="bf-input"
                value={exceededAction}
                onChange={(e) => setExceededAction(e.target.value as "reject" | "fallback_local")}
              >
                <option value="fallback_local">Fall back to local model (if allowed)</option>
                <option value="reject">Reject hosted request (HTTP 429)</option>
              </select>
            </div>

            <label className="flex items-center gap-2.5 text-xs text-bf-text">
              <input
                type="checkbox"
                checked={strictMode}
                onChange={(e) => setStrictMode(e.target.checked)}
                className="h-4 w-4 accent-[#00DFA2]"
              />
              Strict mode: reject hosted requests when pricing or max tokens cannot be bounded
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="bf-btn-secondary">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="bf-btn-primary">
                {saving ? "Saving..." : "Create Budget"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
