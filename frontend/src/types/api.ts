export type RoutingPolicy =
  | "local_first"
  | "local_only"
  | "cloud_only"
  | "budget_aware_fallback"
  | "lowest_cost";

export type CurrencyCode = "USD" | "INR";
export type DataMode = "demo" | "real";

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  environment: string;
  demo_mode_default: boolean;
  database: string;
}

export interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface GeneratePayload {
  prompt: string;
  system_prompt?: string;
  routing?: RoutingPolicy;
  model?: string;
  max_output_tokens: number;
  temperature: number;
  demo?: boolean;
}

export interface GenerateResponse {
  request_id: string;
  text: string;
  provider: string;
  model: string;
  model_tier: string;
  is_local: boolean;
  routing_policy: string;
  routing_reason: string;
  usage: TokenUsage;
  estimated_cost_usd: string;
  hosted_cost_usd: string;
  estimated_cost_inr: string;
  hosted_cost_inr: string;
  cost_status: string;
  latency_ms: number;
  status: string;
  demo: boolean;
  currency_note: string;
  fallback_used: boolean;
  created_at: string;
}

export interface BudgetItem {
  id: string;
  name: string;
  period: "daily" | "monthly";
  period_key: string;
  limit_usd: string;
  limit_inr_estimate: string;
  settled_usd: string;
  reserved_usd: string;
  uncertain_held_usd: string;
  committed_usd: string;
  remaining_usd: string;
  remaining_inr_estimate: string;
  utilization_pct: number;
  warning_threshold_pct: number;
  status: "healthy" | "warning" | "exceeded";
  timezone: string;
  exceeded_action: "reject" | "fallback_local";
  strict_mode: boolean;
  enabled: boolean;
  is_demo: boolean;
  updated_at: string;
}

export interface BudgetCreatePayload {
  name: string;
  period: "daily" | "monthly";
  limit_usd: string;
  warning_threshold_pct: number;
  timezone: string;
  exceeded_action: "reject" | "fallback_local";
  strict_mode: boolean;
  enabled: boolean;
  is_demo: boolean;
}

export interface ProviderItem {
  id: string;
  name: string;
  provider_type: "mock" | "ollama" | "openai";
  base_url: string | null;
  is_local: boolean;
  enabled: boolean;
  configured: boolean;
  credentials_source: string;
  timeout_seconds: number;
  connection_status: "connected" | "disconnected" | "unconfigured" | "unknown";
  last_checked_at: string | null;
  last_error: string | null;
  model_count: number;
}

export interface ProviderTestResult {
  provider_id: string;
  connected: boolean;
  status: string;
  message: string;
  latency_ms: number;
  available_models: string[];
}

export interface ModelItem {
  id: string;
  provider_id: string;
  provider_name: string;
  provider_type: string;
  model_name: string;
  display_name: string;
  tier: "local" | "budget_cloud" | "premium_cloud";
  is_local: boolean;
  enabled: boolean;
  pricing_known: boolean;
  input_cost_per_1m_usd: string;
  output_cost_per_1m_usd: string;
  context_window: number;
  max_output_tokens: number;
  is_demo_model: boolean;
}

export interface RoutingSettings {
  default_policy: RoutingPolicy;
  local_only_global: boolean;
  fallback_to_local: boolean;
  strict_budget_mode: boolean;
  preferred_local_model: string | null;
  preferred_cloud_model: string | null;
  updated_at: string;
}

export interface AppSettings {
  display_currency: CurrencyCode;
  usd_to_inr_rate: string;
  exchange_rate_updated_at: string;
  exchange_rate_source: string;
  exchange_rate_is_estimate: boolean;
  demo_mode: boolean;
  store_prompt_content: boolean;
  retention_days: number;
  timezone: string;
  theme: "dark" | "light";
  updated_at: string;
}

export interface RequestLogItem {
  id: string;
  is_demo: boolean;
  provider_name: string;
  model_name: string;
  model_tier: string;
  is_local: boolean;
  routing_policy: string;
  routing_reason: string;
  input_tokens: number;
  output_tokens: number;
  max_output_tokens: number;
  estimated_cost_usd: string;
  actual_cost_usd: string;
  actual_cost_inr_estimate: string;
  cost_status: string;
  latency_ms: number;
  status: string;
  error_code: string | null;
  error_message: string | null;
  prompt_stored: boolean;
  created_at: string;
}

export interface RequestLogDetail extends RequestLogItem {
  prompt_text: string | null;
  response_text: string | null;
  reservations: Array<{
    id: string;
    budget_id: string;
    period_key: string;
    state: string;
    reserved_usd: string;
    settled_usd: string;
  }>;
}

export interface PaginatedRequests {
  items: RequestLogItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  is_demo: boolean;
}

export interface DailySpendPoint {
  date: string;
  label: string;
  hosted_cost_usd: string;
  hosted_cost_inr_estimate: string;
  requests: number;
  local_requests: number;
  hosted_requests: number;
  input_tokens: number;
  output_tokens: number;
}

export interface DistributionSlice {
  key: string;
  label: string;
  requests: number;
  percentage: number;
  cost_usd: string;
  cost_inr_estimate: string;
}

export interface BudgetWarningItem {
  budget_id: string;
  name: string;
  period: string;
  status: "warning" | "exceeded";
  utilization_pct: number;
  message: string;
}

export interface UsageSummary {
  is_demo: boolean;
  period: string;
  timezone: string;
  display_currency: CurrencyCode;
  usd_to_inr_rate: string;
  exchange_rate_updated_at: string;
  exchange_rate_is_estimate: boolean;
  monthly_spend_usd: string;
  monthly_spend_inr_estimate: string;
  monthly_budget_usd: string;
  monthly_budget_inr_estimate: string;
  remaining_budget_usd: string;
  remaining_budget_inr_estimate: string;
  budget_utilization_pct: number;
  daily_spend_usd: string;
  daily_spend_inr_estimate: string;
  total_requests: number;
  local_requests: number;
  hosted_requests: number;
  rejected_requests: number;
  failed_requests: number;
  local_request_pct: number;
  total_input_tokens: number;
  total_output_tokens: number;
  avg_latency_ms: number;
  warnings: BudgetWarningItem[];
  recent_requests: RequestLogItem[];
  providers_online: number;
  providers_total: number;
}
