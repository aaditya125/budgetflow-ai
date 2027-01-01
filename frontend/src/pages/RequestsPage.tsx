import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Eye, Search, X } from "lucide-react";
import { ErrorState, LoadingState } from "../components/LoadingState";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../context/AppContext";
import { api } from "../services/api";
import type { PaginatedRequests, RequestLogDetail } from "../types/api";
import { formatMoney, formatTimestamp } from "../utils/format";

export const RequestsPage: React.FC = () => {
  const { mode, currency, settings, dataVersion } = useAppContext();
  const [data, setData] = useState<PaginatedRequests | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [status, setStatus] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const [selected, setSelected] = useState<RequestLogDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listRequests({
        mode,
        page,
        page_size: 12,
        search: search || undefined,
        provider: provider || undefined,
        model: model || undefined,
        status: status || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load request history.");
    } finally {
      setLoading(false);
    }
  }, [mode, page, search, provider, model, status, dateFrom, dateTo]);

  useEffect(() => {
    void load();
  }, [load, dataVersion]);

  const openDetail = async (id: string) => {
    setDetailLoading(true);
    try {
      const detail = await api.getRequestDetail(id);
      setSelected(detail);
    } catch {
      setSelected(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const resetFilters = () => {
    setSearch("");
    setProvider("");
    setModel("");
    setStatus("");
    setDateFrom("");
    setDateTo("");
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-bf-text">Request History</h1>
        <p className="mt-1 text-sm text-bf-muted">
          Search and inspect request metadata. Prompt and response content are omitted by default.
        </p>
      </div>

      {/* Filters */}
      <div className="bf-card grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-bf-muted" />
          <input
            type="text"
            className="bf-input pl-9"
            placeholder="Search ID, model, routing reason..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
        <select
          className="bf-input"
          value={provider}
          onChange={(e) => {
            setProvider(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All Providers</option>
          <option value="mock">Mock (Demo)</option>
          <option value="ollama">Ollama</option>
          <option value="openai">OpenAI</option>
        </select>
        <input
          type="text"
          className="bf-input"
          placeholder="Model name"
          value={model}
          onChange={(e) => {
            setModel(e.target.value);
            setPage(1);
          }}
        />
        <select
          className="bf-input"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All Statuses</option>
          <option value="completed">Completed</option>
          <option value="fallback_completed">Local Fallback</option>
          <option value="rejected_budget">Budget Blocked</option>
          <option value="rejected_strict">Strict Blocked</option>
          <option value="failed">Failed</option>
          <option value="uncertain">Uncertain Held</option>
        </select>
        <button type="button" onClick={resetFilters} className="bf-btn-secondary">
          Clear Filters
        </button>

        <div className="flex items-center gap-2 sm:col-span-2">
          <input
            type="date"
            aria-label="Date from"
            className="bf-input"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value);
              setPage(1);
            }}
          />
          <span className="text-xs text-bf-muted">to</span>
          <input
            type="date"
            aria-label="Date to"
            className="bf-input"
            value={dateTo}
            onChange={(e) => {
              setDateTo(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </div>

      {loading ? (
        <LoadingState label="Loading request logs..." />
      ) : error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !data || data.items.length === 0 ? (
        <div className="bf-card p-10 text-center text-sm text-bf-muted">
          No requests match the selected filters.
        </div>
      ) : (
        <div className="bf-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-sm">
              <thead className="bg-bf-sidebar/70 text-[11px] uppercase tracking-wider text-bf-muted">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Provider</th>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Tokens</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">Latency</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-bf-border/70">
                {data.items.map((r) => (
                  <tr key={r.id} className="transition hover:bg-bf-card-hover/40">
                    <td className="px-4 py-3 text-xs text-bf-muted">
                      {formatTimestamp(r.created_at, settings?.timezone)}
                    </td>
                    <td className="px-4 py-3 text-xs font-medium capitalize text-bf-text">
                      {r.provider_name}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-bf-text">{r.model_name}</td>
                    <td className="px-4 py-3 text-xs text-bf-muted">
                      {r.input_tokens} / {r.output_tokens}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-bf-text">
                      {r.is_local
                        ? "Local"
                        : formatMoney(r.actual_cost_usd, r.actual_cost_inr_estimate, currency, {
                            precise: true,
                          })}
                    </td>
                    <td className="px-4 py-3 text-xs text-bf-muted">{r.latency_ms} ms</td>
                    <td className="px-4 py-3">
                      <StatusBadge value={r.status} />
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() => void openDetail(r.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-bf-border px-2.5 py-1 text-xs text-bf-muted transition hover:border-bf-accent/40 hover:text-bf-accent"
                      >
                        <Eye className="h-3.5 w-3.5" /> Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-bf-border px-4 py-3 text-xs text-bf-muted">
            <span>
              Page {data.page} of {data.total_pages} ({data.total} total requests)
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={data.page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="bf-btn-secondary py-1.5"
              >
                <ChevronLeft className="h-4 w-4" /> Prev
              </button>
              <button
                type="button"
                disabled={data.page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="bf-btn-secondary py-1.5"
              >
                Next <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Detail modal */}
      {(selected || detailLoading) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="bf-card max-h-[85vh] w-full max-w-2xl overflow-y-auto p-6">
            <div className="flex items-center justify-between border-b border-bf-border pb-3">
              <div>
                <h2 className="text-base font-semibold text-bf-text">Request Metadata</h2>
                {selected && <p className="font-mono text-xs text-bf-muted">{selected.id}</p>}
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="rounded-lg p-1.5 text-bf-muted hover:bg-bf-card-hover hover:text-bf-text"
                aria-label="Close modal"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {detailLoading || !selected ? (
              <LoadingState label="Loading details..." />
            ) : (
              <div className="mt-4 space-y-4 text-sm">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <div>
                    <p className="text-xs text-bf-muted">Status</p>
                    <div className="mt-1">
                      <StatusBadge value={selected.status} />
                    </div>
                  </div>
                  <div>
                    <p className="text-xs text-bf-muted">Provider / Model</p>
                    <p className="mt-1 font-mono text-xs text-bf-text">
                      {selected.provider_name} / {selected.model_name}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-bf-muted">Latency</p>
                    <p className="mt-1 font-mono text-xs text-bf-text">{selected.latency_ms} ms</p>
                  </div>
                  <div>
                    <p className="text-xs text-bf-muted">Input / Output Tokens</p>
                    <p className="mt-1 font-mono text-xs text-bf-text">
                      {selected.input_tokens} in / {selected.output_tokens} out
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-bf-muted">Estimated Reserved (USD)</p>
                    <p className="mt-1 font-mono text-xs text-bf-text">
                      ${selected.estimated_cost_usd}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-bf-muted">Actual Reported (USD)</p>
                    <p className="mt-1 font-mono text-xs text-bf-accent">
                      ${selected.actual_cost_usd}
                    </p>
                  </div>
                </div>

                <div className="rounded-xl border border-bf-border bg-bf-bg/70 p-3">
                  <p className="text-xs font-medium text-bf-muted">Routing Decision</p>
                  <p className="mt-1 text-xs text-bf-text">{selected.routing_reason}</p>
                </div>

                {selected.error_message && (
                  <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-200">
                    <strong>{selected.error_code}:</strong> {selected.error_message}
                  </div>
                )}

                {selected.reservations.length > 0 && (
                  <div>
                    <p className="mb-2 text-xs font-medium text-bf-muted">Budget Reservations</p>
                    <div className="space-y-2">
                      {selected.reservations.map((res) => (
                        <div
                          key={res.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-bf-border bg-bf-sidebar/70 px-3 py-2 font-mono text-xs"
                        >
                          <span>{res.period_key}</span>
                          <span className="text-bf-muted">Reserved ${res.reserved_usd}</span>
                          <span className="text-bf-accent">Settled ${res.settled_usd}</span>
                          <StatusBadge value={res.state} />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {!selected.prompt_stored ? (
                  <p className="text-xs text-bf-muted">
                    Prompt and response content were not stored for this request (privacy default).
                  </p>
                ) : (
                  <div className="space-y-2">
                    <div className="rounded-xl border border-bf-border bg-bf-bg p-3 text-xs">
                      <p className="font-semibold text-bf-muted">Prompt</p>
                      <p className="mt-1 whitespace-pre-wrap text-bf-text">{selected.prompt_text}</p>
                    </div>
                    <div className="rounded-xl border border-bf-border bg-bf-bg p-3 text-xs">
                      <p className="font-semibold text-bf-muted">Response</p>
                      <p className="mt-1 whitespace-pre-wrap text-bf-text">{selected.response_text}</p>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
