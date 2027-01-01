import React, { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorState, LoadingState } from "../components/LoadingState";
import { useAppContext } from "../context/AppContext";
import { api } from "../services/api";
import type { DailySpendPoint, DistributionSlice } from "../types/api";
import { formatMoney } from "../utils/format";

export const AnalyticsPage: React.FC = () => {
  const { mode, currency, dataVersion } = useAppContext();
  const [days, setDays] = useState(7);
  const [daily, setDaily] = useState<DailySpendPoint[]>([]);
  const [dist, setDist] = useState<DistributionSlice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, s] = await Promise.all([api.getDailyUsage(mode, days), api.getDistribution(mode)]);
      setDaily(d);
      setDist(s);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  }, [mode, days]);

  useEffect(() => {
    void load();
  }, [load, dataVersion]);

  if (loading) return <LoadingState label="Aggregating usage analytics..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;

  const symbol = currency === "INR" ? "₹" : "$";
  const series = daily.map((p) => ({
    label: p.label,
    spend: Number(currency === "INR" ? p.hosted_cost_inr_estimate : p.hosted_cost_usd),
    local: p.local_requests,
    hosted: p.hosted_requests,
    inputTokens: p.input_tokens,
    outputTokens: p.output_tokens,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-bf-text">Usage Analytics</h1>
          <p className="mt-1 text-sm text-bf-muted">
            Cost trends, local vs. hosted request split, and token consumption.
          </p>
        </div>
        <div className="flex rounded-xl border border-bf-border bg-bf-sidebar p-1 text-xs">
          {[7, 14, 30].map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => setDays(d)}
              className={`rounded-lg px-3 py-1.5 font-medium transition ${
                days === d
                  ? "bg-bf-accent/20 text-bf-accent"
                  : "text-bf-muted hover:text-bf-text"
              }`}
            >
              {d} days
            </button>
          ))}
        </div>
      </div>

      <div className="bf-card p-5">
        <h2 className="text-base font-semibold text-bf-text">Hosted Spend Trend</h2>
        <p className="mb-4 text-xs text-bf-muted">
          Daily spend in {currency === "INR" ? "estimated INR" : "USD"}
        </p>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={series}>
              <defs>
                <linearGradient id="spendFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00DFA2" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#00DFA2" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E3046" vertical={false} />
              <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
              <YAxis stroke="#94A3B8" fontSize={12} tickFormatter={(v: number) => `${symbol}${v}`} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0D1724",
                  borderColor: "#1E3046",
                  borderRadius: 12,
                  color: "#F1F5F9",
                  fontSize: 12,
                }}
              />
              <Area
                type="monotone"
                dataKey="spend"
                name={`Spend (${symbol})`}
                stroke="#00DFA2"
                strokeWidth={2}
                fill="url(#spendFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="bf-card p-5">
          <h2 className="mb-4 text-base font-semibold text-bf-text">Local vs Hosted Requests</h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E3046" vertical={false} />
                <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0D1724",
                    borderColor: "#1E3046",
                    borderRadius: 12,
                    color: "#F1F5F9",
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="local" name="Local" stackId="a" fill="#00DFA2" radius={[0, 0, 0, 0]} />
                <Bar dataKey="hosted" name="Hosted" stackId="a" fill="#3B82F6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bf-card p-5">
          <h2 className="mb-4 text-base font-semibold text-bf-text">Token Volume</h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E3046" vertical={false} />
                <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0D1724",
                    borderColor: "#1E3046",
                    borderRadius: 12,
                    color: "#F1F5F9",
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="inputTokens" name="Input Tokens" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="outputTokens" name="Output Tokens" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bf-card overflow-hidden">
        <div className="border-b border-bf-border px-5 py-4">
          <h2 className="text-base font-semibold text-bf-text">Cost Breakdown by Tier</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[480px] text-left text-sm">
            <thead className="bg-bf-sidebar/70 text-[11px] uppercase tracking-wider text-bf-muted">
              <tr>
                <th className="px-5 py-3">Tier</th>
                <th className="px-4 py-3">Requests</th>
                <th className="px-4 py-3">Share</th>
                <th className="px-4 py-3">Hosted API Spend</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-bf-border/70">
              {dist.map((row) => (
                <tr key={row.key}>
                  <td className="px-5 py-3 font-medium text-bf-text">{row.label}</td>
                  <td className="px-4 py-3 text-bf-muted">{row.requests}</td>
                  <td className="px-4 py-3 text-bf-muted">{row.percentage.toFixed(1)}%</td>
                  <td className="px-4 py-3 font-mono text-bf-text">
                    {formatMoney(row.cost_usd, row.cost_inr_estimate, currency, { precise: true })}
                  </td>
                </tr>
              ))}
              {dist.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-5 py-8 text-center text-bf-muted">
                    No usage data available for this mode yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
