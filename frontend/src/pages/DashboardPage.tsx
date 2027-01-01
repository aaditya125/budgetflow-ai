import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Cpu,
  Database,
  Play,
  RefreshCw,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { KpiCard } from "../components/KpiCard";
import { EmptyState, ErrorState, LoadingState } from "../components/LoadingState";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../context/AppContext";
import { api } from "../services/api";
import type { DailySpendPoint, DistributionSlice, UsageSummary } from "../types/api";
import { formatCompactNumber, formatMoney, formatTimestamp } from "../utils/format";

const TIER_COLORS: Record<string, string> = {
  local: "#00DFA2",
  budget_cloud: "#3B82F6",
  premium_cloud: "#8B5CF6",
};

export const DashboardPage: React.FC = () => {
  const { mode, currency, dataVersion } = useAppContext();
  const [summary, setSummary] = useState<UsageSummary | null>(null);
  const [daily, setDaily] = useState<DailySpendPoint[]>([]);
  const [distribution, setDistribution] = useState<DistributionSlice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, d, dist] = await Promise.all([
        api.getSummary(mode),
        api.getDailyUsage(mode, 7),
        api.getDistribution(mode),
      ]);
      setSummary(s);
      setDaily(d);
      setDistribution(dist);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  }, [mode]);

  useEffect(() => {
    void load();
  }, [load, dataVersion]);

  if (loading) return <LoadingState label="Loading dashboard metrics..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!summary) return null;

  const utilClamped = Math.min(100, summary.budget_utilization_pct);
  const barColor =
    utilClamped >= 100 ? "#EF4444" : utilClamped >= 75 ? "#F59E0B" : "#00DFA2";

  const chartData = daily.map((pt) => ({
    label: pt.label,
    spend: Number(currency === "INR" ? pt.hosted_cost_inr_estimate : pt.hosted_cost_usd),
    requests: pt.requests,
    local: pt.local_requests,
  }));

  const currencySymbol = currency === "INR" ? "₹" : "$";
  const hasRequests = summary.total_requests > 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-bf-text">Dashboard</h1>
          <p className="mt-1 text-sm text-bf-muted">
            {summary.period} · Timezone {summary.timezone}
            {currency === "INR" && (
              <span className="ml-2 text-xs text-bf-muted/80">
                (INR estimated @ ₹{summary.usd_to_inr_rate}/USD)
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button type="button" onClick={() => void load()} className="bf-btn-secondary">
            <RefreshCw className="h-4 w-4" /> Refresh
          </button>
          <Link to="/playground" className="bf-btn-primary">
            <Play className="h-4 w-4" /> Open Playground
          </Link>
        </div>
      </div>

      {/* Budget warnings */}
      {summary.warnings.length > 0 && (
        <div className="space-y-2">
          {summary.warnings.map((w) => (
            <div
              key={w.budget_id}
              className={`flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm ${
                w.status === "exceeded"
                  ? "border-red-500/40 bg-red-500/10 text-red-200"
                  : "border-amber-500/35 bg-amber-500/10 text-amber-200"
              }`}
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <div className="flex-1">
                <span className="font-semibold">{w.name}:</span> {w.message}
              </div>
              <Link to="/budgets" className="whitespace-nowrap text-xs font-semibold underline">
                Manage
              </Link>
            </div>
          ))}
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          title="Monthly Spend"
          value={formatMoney(summary.monthly_spend_usd, summary.monthly_spend_inr_estimate, currency)}
          subtitle={`Today: ${formatMoney(summary.daily_spend_usd, summary.daily_spend_inr_estimate, currency, { precise: true })}`}
          icon={Wallet}
          accent="emerald"
          badge={currency === "INR" ? "est." : "USD"}
          className="bf-stagger-1"
        />
        <KpiCard
          title="Budget Remaining"
          value={formatMoney(summary.remaining_budget_usd, summary.remaining_budget_inr_estimate, currency)}
          subtitle={`Limit: ${formatMoney(summary.monthly_budget_usd, summary.monthly_budget_inr_estimate, currency)}`}
          icon={Database}
          accent="blue"
          badge={`${summary.budget_utilization_pct.toFixed(1)}% used`}
          className="bf-stagger-2"
        />
        <KpiCard
          title="Total Requests"
          value={formatCompactNumber(summary.total_requests)}
          subtitle={`${formatCompactNumber(summary.total_input_tokens + summary.total_output_tokens)} tokens · ${summary.avg_latency_ms}ms avg`}
          icon={Activity}
          accent="purple"
          badge={summary.rejected_requests > 0 ? `${summary.rejected_requests} blocked` : undefined}
          className="bf-stagger-3"
        />
        <KpiCard
          title="Local Model Share"
          value={`${summary.local_request_pct.toFixed(1)}%`}
          subtitle={`${summary.local_requests} local · ${summary.hosted_requests} hosted`}
          icon={Cpu}
          accent="emerald"
          badge={`${summary.providers_online}/${summary.providers_total} online`}
          className="bf-stagger-4"
        />
      </div>

      {/* Budget utilization bar */}
      <div className="bf-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-bf-text">Monthly Budget Usage</h2>
            <p className="text-xs text-bf-muted">
              Includes settled hosted charges, active reservations, and uncertain holds.
              Local inference incurs zero hosted API charges (hardware/power costs are separate).
            </p>
          </div>
          <span className="font-display text-lg font-bold" style={{ color: barColor }}>
            {summary.budget_utilization_pct.toFixed(1)}%
          </span>
        </div>
        <div className="mt-4 h-3 w-full overflow-hidden rounded-full bg-[#060C16] ring-1 ring-white/[0.06]">
          <div
            className="bf-progress-shimmer h-full rounded-full transition-all duration-700"
            style={{
              width: `${utilClamped}%`,
              backgroundImage:
                utilClamped >= 100
                  ? "linear-gradient(90deg, #EF4444, #F97316)"
                  : utilClamped >= 75
                  ? "linear-gradient(90deg, #F59E0B, #FBBF24)"
                  : "linear-gradient(90deg, #00DFA2, #22D3EE)",
            }}
          />
        </div>
        <div className="mt-2.5 flex flex-wrap justify-between gap-2 text-xs text-bf-muted">
          <span>
            Spent:{" "}
            <strong className="text-bf-text">
              {formatMoney(summary.monthly_spend_usd, summary.monthly_spend_inr_estimate, currency)}
            </strong>
          </span>
          <span>
            Remaining:{" "}
            <strong className="text-bf-text">
              {formatMoney(summary.remaining_budget_usd, summary.remaining_budget_inr_estimate, currency)}
            </strong>
          </span>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="bf-card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-bf-text">Daily API Spending (7 Days)</h2>
              <p className="text-xs text-bf-muted">
                Hosted spend in {currency === "INR" ? "estimated INR" : "USD"}
              </p>
            </div>
            <Link to="/analytics" className="inline-flex items-center gap-1 text-xs font-medium text-bf-accent hover:underline">
              Full analytics <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E3046" vertical={false} />
                <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis
                  stroke="#94A3B8"
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(v: number) => `${currencySymbol}${v}`}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0D1724",
                    borderColor: "#1E3046",
                    borderRadius: 12,
                    color: "#F1F5F9",
                    fontSize: 12,
                  }}
                  formatter={(value: number) => [`${currencySymbol}${value.toFixed(currency === "INR" ? 2 : 4)}`, "Hosted Spend"]}
                />
                <Bar dataKey="spend" fill="#00DFA2" radius={[8, 8, 0, 0]} maxBarSize={44} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bf-card flex flex-col p-5">
          <h2 className="text-base font-semibold text-bf-text">Model Distribution</h2>
          <p className="text-xs text-bf-muted">Request share across routing tiers</p>
          {distribution.length === 0 ? (
            <div className="flex flex-1 items-center justify-center py-10 text-sm text-bf-muted">
              No requests recorded yet.
            </div>
          ) : (
            <>
              <div className="mt-2 h-48 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={distribution}
                      dataKey="requests"
                      nameKey="label"
                      innerRadius={52}
                      outerRadius={78}
                      paddingAngle={3}
                      stroke="none"
                    >
                      {distribution.map((slice) => (
                        <Cell key={slice.key} fill={TIER_COLORS[slice.key] ?? "#64748B"} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0D1724",
                        borderColor: "#1E3046",
                        borderRadius: 12,
                        color: "#F1F5F9",
                        fontSize: 12,
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-auto space-y-2 pt-2">
                {distribution.map((slice) => (
                  <div key={slice.key} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: TIER_COLORS[slice.key] ?? "#64748B" }}
                      />
                      <span className="text-bf-text">{slice.label}</span>
                    </div>
                    <span className="font-medium text-bf-muted">
                      {slice.percentage.toFixed(1)}% ({slice.requests})
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Recent requests table */}
      {!hasRequests ? (
        <EmptyState
          title={mode === "real" ? "No real-mode requests yet" : "No demo requests found"}
          description={
            mode === "real"
              ? "Configure Ollama or set OPENAI_API_KEY, then send a request from the Playground or Python SDK."
              : "Seed synthetic demo data from Settings or send a prompt in the Playground."
          }
          action={
            <Link to="/playground" className="bf-btn-primary">
              Go to Playground
            </Link>
          }
        />
      ) : (
        <div className="bf-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-bf-border px-5 py-4">
            <div>
              <h2 className="text-base font-semibold text-bf-text">Recent Requests</h2>
              <p className="text-xs text-bf-muted">
                Prompt and response text are not stored by default.
              </p>
            </div>
            <Link to="/requests" className="text-xs font-medium text-bf-accent hover:underline">
              View all →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-sm">
              <thead className="bg-bf-sidebar/70 text-[11px] uppercase tracking-wider text-bf-muted">
                <tr>
                  <th className="px-5 py-3">Time</th>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Tier</th>
                  <th className="px-4 py-3">Tokens</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">Latency</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-bf-border/70">
                {summary.recent_requests.map((r) => (
                  <tr key={r.id} className="transition hover:bg-bf-card-hover/50">
                    <td className="px-5 py-3 text-xs text-bf-muted">
                      {formatTimestamp(r.created_at, summary.timezone)}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-bf-text">{r.model_name}</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={r.model_tier} />
                    </td>
                    <td className="px-4 py-3 text-xs text-bf-muted">
                      {r.input_tokens + r.output_tokens}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-bf-text">
                      {r.is_local
                        ? "Local ($0 API)"
                        : formatMoney(r.actual_cost_usd, r.actual_cost_inr_estimate, currency, {
                            precise: true,
                          })}
                    </td>
                    <td className="px-4 py-3 text-xs text-bf-muted">{r.latency_ms} ms</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={r.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
