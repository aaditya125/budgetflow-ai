import type {
  AppSettings,
  BudgetCreatePayload,
  BudgetItem,
  DailySpendPoint,
  DataMode,
  DistributionSlice,
  GeneratePayload,
  GenerateResponse,
  HealthResponse,
  ModelItem,
  PaginatedRequests,
  ProviderItem,
  ProviderTestResult,
  RequestLogDetail,
  RoutingSettings,
  UsageSummary,
} from "../types/api";
import { demoEngine } from "./demoEngine";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";
const STATIC_DEMO = import.meta.env.VITE_STATIC_DEMO === "true";

export class ApiError extends Error {
  status: number;
  errorCode: string;
  details: Record<string, unknown>;

  constructor(message: string, status: number, errorCode: string, details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.details = details;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (res.status === 204) {
    return undefined as T;
  }

  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }

  if (!res.ok) {
    const errObj = (body ?? {}) as {
      message?: string;
      error_code?: string;
      details?: Record<string, unknown>;
    };
    throw new ApiError(
      errObj.message ?? `Request failed with HTTP ${res.status}`,
      res.status,
      errObj.error_code ?? `http_${res.status}`,
      errObj.details ?? {}
    );
  }
  return body as T;
}

export const api = {
  health: () => (STATIC_DEMO ? Promise.resolve(demoEngine.health()) : request<HealthResponse>("/health")),

  getSummary: (mode: DataMode) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.getSummary(mode))
      : request<UsageSummary>(`/api/v1/usage/summary?mode=${mode}`),

  getDailyUsage: (mode: DataMode, days = 7) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.getDailyUsage(mode, days))
      : request<DailySpendPoint[]>(`/api/v1/usage/daily?mode=${mode}&days=${days}`),

  getDistribution: (mode: DataMode) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.getDistribution(mode))
      : request<DistributionSlice[]>(`/api/v1/usage/distribution?mode=${mode}`),

  generate: (payload: GeneratePayload) => {
    if (STATIC_DEMO) {
      const outcome = demoEngine.generate(payload);
      if (!outcome.ok) {
        return Promise.reject(new ApiError(outcome.message, outcome.status, outcome.code));
      }
      return Promise.resolve(outcome.data);
    }
    return request<GenerateResponse>("/api/v1/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listRequests: (params: {
    mode: DataMode;
    page?: number;
    page_size?: number;
    search?: string;
    provider?: string;
    model?: string;
    status?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    if (STATIC_DEMO) {
      return Promise.resolve(demoEngine.listRequests(params));
    }
    const qs = new URLSearchParams();
    qs.set("mode", params.mode);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    if (params.search) qs.set("search", params.search);
    if (params.provider) qs.set("provider", params.provider);
    if (params.model) qs.set("model", params.model);
    if (params.status) qs.set("status", params.status);
    if (params.date_from) qs.set("date_from", params.date_from);
    if (params.date_to) qs.set("date_to", params.date_to);
    return request<PaginatedRequests>(`/api/v1/requests?${qs.toString()}`);
  },

  getRequestDetail: (id: string) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.getRequestDetail(id))
      : request<RequestLogDetail>(`/api/v1/requests/${id}`),

  listBudgets: (mode: DataMode) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.listBudgets(mode))
      : request<BudgetItem[]>(`/api/v1/budgets?mode=${mode}`),

  createBudget: (payload: BudgetCreatePayload) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.createBudget(payload))
      : request<BudgetItem>("/api/v1/budgets", {
          method: "POST",
          body: JSON.stringify(payload),
        }),

  updateBudget: (id: string, payload: Partial<BudgetCreatePayload>) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.updateBudget(id, payload))
      : request<BudgetItem>(`/api/v1/budgets/${id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        }),

  deleteBudget: (id: string) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.deleteBudget(id))
      : request<void>(`/api/v1/budgets/${id}`, { method: "DELETE" }),

  listProviders: () =>
    STATIC_DEMO ? Promise.resolve(demoEngine.listProviders()) : request<ProviderItem[]>("/api/v1/providers"),

  updateProvider: (id: string, payload: { base_url?: string; enabled?: boolean; timeout_seconds?: number }) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.updateProvider(id, payload))
      : request<ProviderItem>(`/api/v1/providers/${id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        }),

  testProvider: (id: string) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.testProvider(id))
      : request<ProviderTestResult>(`/api/v1/providers/${id}/test`, { method: "POST" }),

  listModels: (includeDemo = true) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.listModels())
      : request<ModelItem[]>(`/api/v1/models?include_demo=${includeDemo}`),

  updateModel: (
    id: string,
    payload: {
      enabled?: boolean;
      pricing_known?: boolean;
      input_cost_per_1m_usd?: string;
      output_cost_per_1m_usd?: string;
      max_output_tokens?: number;
    }
  ) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.updateModel(id, payload))
      : request<ModelItem>(`/api/v1/models/${id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        }),

  createModel: (payload: {
    provider_id: string;
    model_name: string;
    display_name: string;
    tier: "local" | "budget_cloud" | "premium_cloud";
    is_local: boolean;
    enabled: boolean;
    pricing_known: boolean;
    input_cost_per_1m_usd: string;
    output_cost_per_1m_usd: string;
    max_output_tokens: number;
  }) =>
    request<ModelItem>("/api/v1/models", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRouting: () =>
    STATIC_DEMO ? Promise.resolve(demoEngine.getRouting()) : request<RoutingSettings>("/api/v1/routing"),

  updateRouting: (payload: Partial<RoutingSettings>) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.updateRouting(payload))
      : request<RoutingSettings>("/api/v1/routing", {
          method: "PUT",
          body: JSON.stringify(payload),
        }),

  getSettings: () =>
    STATIC_DEMO ? Promise.resolve(demoEngine.getSettings()) : request<AppSettings>("/api/v1/settings"),

  updateSettings: (
    payload: Partial<{
      display_currency: "USD" | "INR";
      usd_to_inr_rate: string;
      demo_mode: boolean;
      store_prompt_content: boolean;
      retention_days: number;
      timezone: string;
      theme: "dark" | "light";
    }>
  ) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.updateSettings(payload))
      : request<AppSettings>("/api/v1/settings", {
          method: "PUT",
          body: JSON.stringify(payload),
        }),

  seedDemo: (resetFirst = false) =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.seedDemo())
      : request<{ status: string; message: string; demo_requests: number; demo_budgets: number }>(
          `/api/v1/demo/seed?reset_first=${resetFirst}`,
          { method: "POST" }
        ),

  resetDemo: () =>
    STATIC_DEMO
      ? Promise.resolve(demoEngine.resetDemo())
      : request<{ status: string; message: string; demo_requests: number; demo_budgets: number }>(
          "/api/v1/demo/reset",
          { method: "POST" }
        ),
};
