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
  RequestLogItem,
  RoutingSettings,
  UsageSummary,
} from "../types/api";

const STORAGE_KEY = "budgetflow_static_demo_v1";

interface DemoState {
  settings: AppSettings;
  routing: RoutingSettings;
  providers: ProviderItem[];
  models: ModelItem[];
  budgets: BudgetItem[];
  requests: RequestLogItem[];
}

function nowIso(): string {
  return new Date().toISOString();
}

function calcInr(usd: number, rate: number): string {
  return (usd * rate).toFixed(2);
}

function makeSeedState(): DemoState {
  const rate = 84.5;
  const now = new Date();
  const tz = "Asia/Kolkata";
  const monthKey = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  const dayKey = `${monthKey}-${String(now.getDate()).padStart(2, "0")}`;

  const providers: ProviderItem[] = [
    {
      id: "prov_mock",
      name: "Demo Mock Provider",
      provider_type: "mock",
      base_url: null,
      is_local: false,
      enabled: true,
      configured: true,
      credentials_source: "none",
      timeout_seconds: 10,
      connection_status: "connected",
      last_checked_at: nowIso(),
      last_error: null,
      model_count: 3,
    },
    {
      id: "prov_ollama",
      name: "Ollama (Local)",
      provider_type: "ollama",
      base_url: "http://localhost:11434",
      is_local: true,
      enabled: true,
      configured: false,
      credentials_source: "local_daemon",
      timeout_seconds: 60,
      connection_status: "unconfigured",
      last_checked_at: null,
      last_error: "Run BudgetFlow AI locally to connect to your Ollama daemon.",
      model_count: 1,
    },
    {
      id: "prov_openai",
      name: "OpenAI (Hosted)",
      provider_type: "openai",
      base_url: "https://api.openai.com/v1",
      is_local: false,
      enabled: true,
      configured: false,
      credentials_source: "env:OPENAI_API_KEY",
      timeout_seconds: 60,
      connection_status: "unconfigured",
      last_checked_at: null,
      last_error: "Public portfolio demo runs in isolated mock mode (no paid keys).",
      model_count: 2,
    },
  ];

  const models: ModelItem[] = [
    {
      id: "mdl_mock_local",
      provider_id: "prov_mock",
      provider_name: "Demo Mock Provider",
      provider_type: "mock",
      model_name: "mock-local-fast",
      display_name: "Mock Local Fast (Demo)",
      tier: "local",
      is_local: true,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "0.0000",
      output_cost_per_1m_usd: "0.0000",
      context_window: 32768,
      max_output_tokens: 4096,
      is_demo_model: true,
    },
    {
      id: "mdl_mock_budget",
      provider_id: "prov_mock",
      provider_name: "Demo Mock Provider",
      provider_type: "mock",
      model_name: "mock-cloud-budget",
      display_name: "Mock Cloud Budget (Demo)",
      tier: "budget_cloud",
      is_local: false,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "0.1500",
      output_cost_per_1m_usd: "0.6000",
      context_window: 128000,
      max_output_tokens: 8192,
      is_demo_model: true,
    },
    {
      id: "mdl_mock_premium",
      provider_id: "prov_mock",
      provider_name: "Demo Mock Provider",
      provider_type: "mock",
      model_name: "mock-cloud-premium",
      display_name: "Mock Cloud Premium (Demo)",
      tier: "premium_cloud",
      is_local: false,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "2.5000",
      output_cost_per_1m_usd: "10.0000",
      context_window: 128000,
      max_output_tokens: 8192,
      is_demo_model: true,
    },
    {
      id: "mdl_ollama_default",
      provider_id: "prov_ollama",
      provider_name: "Ollama (Local)",
      provider_type: "ollama",
      model_name: "llama3.2",
      display_name: "Ollama · llama3.2",
      tier: "local",
      is_local: true,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "0.0000",
      output_cost_per_1m_usd: "0.0000",
      context_window: 16384,
      max_output_tokens: 4096,
      is_demo_model: false,
    },
    {
      id: "mdl_openai_mini",
      provider_id: "prov_openai",
      provider_name: "OpenAI (Hosted)",
      provider_type: "openai",
      model_name: "gpt-4o-mini",
      display_name: "GPT-4o mini",
      tier: "budget_cloud",
      is_local: false,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "0.1500",
      output_cost_per_1m_usd: "0.6000",
      context_window: 128000,
      max_output_tokens: 16384,
      is_demo_model: false,
    },
    {
      id: "mdl_openai_4o",
      provider_id: "prov_openai",
      provider_name: "OpenAI (Hosted)",
      provider_type: "openai",
      model_name: "gpt-4o",
      display_name: "GPT-4o",
      tier: "premium_cloud",
      is_local: false,
      enabled: true,
      pricing_known: true,
      input_cost_per_1m_usd: "2.5000",
      output_cost_per_1m_usd: "10.0000",
      context_window: 128000,
      max_output_tokens: 16384,
      is_demo_model: false,
    },
  ];

  // Realistic 7-day synthetic requests totaling ~₹684 out of ₹1,000 monthly budget
  const dayTargetsInr = [72, 98, 64, 136, 88, 122, 104]; // sum = ₹684
  const requests: RequestLogItem[] = [];
  let seq = 1;
  for (let d = 6; d >= 0; d--) {
    const dt = new Date(now.getTime() - d * 24 * 60 * 60 * 1000);
    const daySpendUsd = dayTargetsInr[6 - d] / rate;
    const count = 12 + (d % 4);
    const hostedCount = Math.max(4, Math.round(count * 0.58));
    let hostedSeen = 0;

    for (let i = 0; i < count; i++) {
      const ts = new Date(dt.getTime() - i * 42 * 60 * 1000).toISOString();
      const isLocal = i % 5 === 0 || i % 5 === 3;
      const isPremium = !isLocal && i % 4 === 2;
      const isRejected = d === 2 && i === 3;
      const isFailed = d === 4 && i === 5;
      const isFallback = isLocal && i % 5 === 3;

      let costUsd = 0;
      if (!isLocal && !isRejected && !isFailed) {
        hostedSeen++;
        const share = isPremium ? 1.55 : 0.72;
        costUsd = (daySpendUsd / hostedCount) * share;
      }

      requests.push({
        id: `req_demo_${String(seq++).padStart(3, "0")}`,
        is_demo: true,
        provider_name: "mock",
        model_name: isLocal
          ? "mock-local-fast"
          : isPremium
          ? "mock-cloud-premium"
          : "mock-cloud-budget",
        model_tier: isLocal ? "local" : isPremium ? "premium_cloud" : "budget_cloud",
        is_local: isLocal,
        routing_policy: isFallback
          ? "budget_aware_fallback"
          : isLocal
          ? "local_first"
          : isPremium
          ? "cloud_only"
          : "budget_aware_fallback",
        routing_reason: isFallback
          ? "Budget-aware fallback rerouted request to local model 'mock-local-fast' after guardrail check."
          : isLocal
          ? "Local-first policy selected local model 'mock-local-fast' to keep hosted API spend at zero."
          : isPremium
          ? "Explicit model selection 'mock-cloud-premium' under cloud_only policy."
          : "Budget-aware policy selected hosted model 'mock-cloud-budget' (local fallback armed).",
        input_tokens: isLocal ? 140 + (i * 31) % 210 : 1200 + (i * 197) % 1800,
        output_tokens: isRejected || isFailed ? 0 : isLocal ? 210 + (i * 43) % 240 : 800 + (i * 131) % 1100,
        max_output_tokens: 1200,
        estimated_cost_usd: (costUsd * 1.18).toFixed(6),
        actual_cost_usd: costUsd.toFixed(6),
        actual_cost_inr_estimate: calcInr(costUsd, rate),
        cost_status: isLocal ? "local_no_api_cost" : "exact",
        latency_ms: isRejected ? 8 : isLocal ? 210 + (i * 29) % 180 : isPremium ? 740 + (i * 53) % 410 : 390 + (i * 41) % 250,
        status: isRejected
          ? "rejected_budget"
          : isFailed
          ? "failed"
          : isFallback
          ? "fallback_completed"
          : "completed",
        error_code: isRejected ? "budget_exceeded" : isFailed ? "mock_confirmed_failure" : null,
        error_message: isRejected
          ? "Daily demo guardrail blocked over-budget request."
          : isFailed
          ? "Simulated upstream 502 error (reservation released)."
          : null,
        prompt_stored: false,
        created_at: ts,
      });
    }
    void hostedSeen;
  }

  // Normalize hosted demo spend precisely to ₹684 (~$8.0947)
  const rawTotal = requests.reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);
  const targetUsd = 684 / rate;
  const factor = rawTotal > 0 ? targetUsd / rawTotal : 1;
  for (const r of requests) {
    if (!r.is_local && Number(r.actual_cost_usd) > 0) {
      const scaled = Number(r.actual_cost_usd) * factor;
      r.actual_cost_usd = scaled.toFixed(6);
      r.estimated_cost_usd = (scaled * 1.18).toFixed(6);
      r.actual_cost_inr_estimate = calcInr(scaled, rate);
    }
  }
  requests.sort((a, b) => (a.created_at < b.created_at ? 1 : -1));

  const monthlyLimitUsd = 1000 / rate;
  const dailyLimitUsd = 200 / rate;
  const budgets: BudgetItem[] = [
    {
      id: "bgt_demo_monthly",
      name: "Monthly Demo Budget",
      period: "monthly",
      period_key: monthKey,
      limit_usd: monthlyLimitUsd.toFixed(2),
      limit_inr_estimate: "1000.00",
      settled_usd: targetUsd.toFixed(6),
      reserved_usd: "0.000000",
      uncertain_held_usd: "0.000000",
      committed_usd: targetUsd.toFixed(6),
      remaining_usd: (monthlyLimitUsd - targetUsd).toFixed(6),
      remaining_inr_estimate: "316.00",
      utilization_pct: 68.4,
      warning_threshold_pct: 75,
      status: "healthy",
      timezone: tz,
      exceeded_action: "fallback_local",
      strict_mode: true,
      enabled: true,
      is_demo: true,
      updated_at: nowIso(),
    },
    {
      id: "bgt_demo_daily",
      name: "Daily Demo Guardrail",
      period: "daily",
      period_key: dayKey,
      limit_usd: dailyLimitUsd.toFixed(2),
      limit_inr_estimate: "200.00",
      settled_usd: (104 / rate).toFixed(6),
      reserved_usd: "0.000000",
      uncertain_held_usd: "0.000000",
      committed_usd: (104 / rate).toFixed(6),
      remaining_usd: (dailyLimitUsd - 104 / rate).toFixed(6),
      remaining_inr_estimate: "96.00",
      utilization_pct: 52.0,
      warning_threshold_pct: 80,
      status: "healthy",
      timezone: tz,
      exceeded_action: "fallback_local",
      strict_mode: true,
      enabled: true,
      is_demo: true,
      updated_at: nowIso(),
    },
  ];

  return {
    settings: {
      display_currency: "INR",
      usd_to_inr_rate: "84.50",
      exchange_rate_updated_at: nowIso(),
      exchange_rate_source: "manual_estimate",
      exchange_rate_is_estimate: true,
      demo_mode: true,
      store_prompt_content: false,
      retention_days: 90,
      timezone: tz,
      theme: "dark",
      updated_at: nowIso(),
    },
    routing: {
      default_policy: "local_first",
      local_only_global: false,
      fallback_to_local: true,
      strict_budget_mode: true,
      preferred_local_model: "mock-local-fast",
      preferred_cloud_model: "mock-cloud-budget",
      updated_at: nowIso(),
    },
    providers,
    models,
    budgets,
    requests,
  };
}

function loadState(): DemoState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return JSON.parse(raw) as DemoState;
    }
  } catch {
    // ignore storage errors
  }
  const seeded = makeSeedState();
  saveState(seeded);
  return seeded;
}

function saveState(state: DemoState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore quota errors
  }
}

function recomputeBudgets(state: DemoState): void {
  const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
  const demoSpent = state.requests
    .filter((r) => r.is_demo && !r.is_local && (r.status === "completed" || r.status === "fallback_completed"))
    .reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);
  const todayIso = new Date().toISOString().slice(0, 10);
  const todaySpent = state.requests
    .filter(
      (r) =>
        r.is_demo &&
        !r.is_local &&
        (r.status === "completed" || r.status === "fallback_completed") &&
        r.created_at.slice(0, 10) === todayIso
    )
    .reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);

  for (const b of state.budgets) {
    const spent = b.is_demo ? (b.period === "daily" ? todaySpent : demoSpent) : 0;
    const limit = Number(b.limit_usd) || 1;
    const rem = Math.max(0, limit - spent);
    const pct = Math.round((spent / limit) * 1000) / 10;
    b.limit_inr_estimate = calcInr(limit, rate);
    b.settled_usd = spent.toFixed(6);
    b.committed_usd = spent.toFixed(6);
    b.remaining_usd = rem.toFixed(6);
    b.remaining_inr_estimate = calcInr(rem, rate);
    b.utilization_pct = pct;
    b.status = spent >= limit ? "exceeded" : pct >= b.warning_threshold_pct ? "warning" : "healthy";
  }
}

function buildSimulatedReply(prompt: string, modelName: string): string {
  const lower = prompt.toLowerCase();
  let body =
    `Simulated response for '${prompt.slice(0, 90)}'. This interactive public demo showcases BudgetFlow AI's routing engine, exact nano-USD reservation accounting, and cost analytics with zero paid API keys.`;
  if (lower.includes("normaliz")) {
    body =
      "Database normalization organizes relational tables to reduce redundancy and update anomalies: 1NF enforces atomic columns, 2NF removes partial dependencies on composite keys, and 3NF removes transitive dependencies between non-key attributes.";
  } else if (lower.includes("binary search")) {
    body =
      "Binary search finds a target inside a sorted array in O(log n) time by repeatedly halving the search interval until the midpoint matches or low exceeds high.";
  } else if (lower.includes("budget") || lower.includes("cost")) {
    body =
      "BudgetFlow AI enforces AI spending in three steps: (1) atomically reserve conservative max USD cost before hosted calls, (2) route prompts locally or by budget-aware policy, and (3) reconcile reservations against reported token usage.";
  }
  return `[Simulated · ${modelName}] ${body}`;
}

export const demoEngine = {
  health(): HealthResponse {
    return {
      status: "ok",
      app: "BudgetFlow AI (Public Isolated Demo)",
      version: "0.1.0",
      environment: "portfolio-demo",
      demo_mode_default: true,
      database: "localStorage-sandbox",
    };
  },

  getSummary(mode: DataMode): UsageSummary {
    const state = loadState();
    recomputeBudgets(state);
    saveState(state);
    const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
    const isDemo = mode === "demo";
    const rows = state.requests.filter((r) => r.is_demo === isDemo);
    const monthlyBudgets = state.budgets.filter((b) => b.is_demo === isDemo && b.period === "monthly" && b.enabled);
    const spendUsd = rows
      .filter((r) => !r.is_local && (r.status === "completed" || r.status === "fallback_completed"))
      .reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);
    const limitUsd = monthlyBudgets.reduce((acc, b) => acc + Number(b.limit_usd), 0);
    const remUsd = Math.max(0, limitUsd - spendUsd);
    const utilPct = limitUsd > 0 ? Math.round((spendUsd / limitUsd) * 1000) / 10 : 0;
    const todayIso = new Date().toISOString().slice(0, 10);
    const dailyUsd = rows
      .filter((r) => !r.is_local && r.created_at.slice(0, 10) === todayIso)
      .reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);
    const localCount = rows.filter((r) => r.is_local).length;
    const total = rows.length;
    const avgLatency = total ? Math.round(rows.reduce((a, r) => a + r.latency_ms, 0) / total) : 0;

    return {
      is_demo: isDemo,
      period: "This month",
      timezone: state.settings.timezone,
      display_currency: state.settings.display_currency,
      usd_to_inr_rate: state.settings.usd_to_inr_rate,
      exchange_rate_updated_at: state.settings.exchange_rate_updated_at,
      exchange_rate_is_estimate: true,
      monthly_spend_usd: spendUsd.toFixed(4),
      monthly_spend_inr_estimate: calcInr(spendUsd, rate),
      monthly_budget_usd: limitUsd.toFixed(2),
      monthly_budget_inr_estimate: calcInr(limitUsd, rate),
      remaining_budget_usd: remUsd.toFixed(4),
      remaining_budget_inr_estimate: calcInr(remUsd, rate),
      budget_utilization_pct: utilPct,
      daily_spend_usd: dailyUsd.toFixed(4),
      daily_spend_inr_estimate: calcInr(dailyUsd, rate),
      total_requests: total,
      local_requests: localCount,
      hosted_requests: total - localCount,
      rejected_requests: rows.filter((r) => r.status === "rejected_budget" || r.status === "rejected_strict").length,
      failed_requests: rows.filter((r) => r.status === "failed" || r.status === "uncertain").length,
      local_request_pct: total ? Math.round((localCount / total) * 1000) / 10 : 0,
      total_input_tokens: rows.reduce((a, r) => a + r.input_tokens, 0),
      total_output_tokens: rows.reduce((a, r) => a + r.output_tokens, 0),
      avg_latency_ms: avgLatency,
      warnings: state.budgets
        .filter((b) => b.is_demo === isDemo && b.enabled && b.status !== "healthy")
        .map((b) => ({
          budget_id: b.id,
          name: b.name,
          period: b.period,
          status: b.status === "exceeded" ? "exceeded" : "warning",
          utilization_pct: b.utilization_pct,
          message: `${b.name} (${b.period_key}) has reached ${b.utilization_pct.toFixed(1)}%.`,
        })),
      recent_requests: rows.slice(0, 8),
      providers_online: state.providers.filter((p) => p.connection_status === "connected" && p.enabled).length,
      providers_total: state.providers.length,
    };
  },

  getDailyUsage(mode: DataMode, days = 7): DailySpendPoint[] {
    const state = loadState();
    const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
    const isDemo = mode === "demo";
    const rows = state.requests.filter((r) => r.is_demo === isDemo);
    const points: DailySpendPoint[] = [];
    const now = new Date();
    for (let i = days - 1; i >= 0; i--) {
      const dt = new Date(now.getTime() - i * 24 * 60 * 60 * 1000);
      const iso = dt.toISOString().slice(0, 10);
      const dayRows = rows.filter((r) => r.created_at.slice(0, 10) === iso);
      const costUsd = dayRows
        .filter((r) => !r.is_local)
        .reduce((acc, r) => acc + Number(r.actual_cost_usd), 0);
      points.push({
        date: iso,
        label: dt.toLocaleDateString("en-US", { weekday: "short" }),
        hosted_cost_usd: costUsd.toFixed(4),
        hosted_cost_inr_estimate: calcInr(costUsd, rate),
        requests: dayRows.length,
        local_requests: dayRows.filter((r) => r.is_local).length,
        hosted_requests: dayRows.filter((r) => !r.is_local).length,
        input_tokens: dayRows.reduce((a, r) => a + r.input_tokens, 0),
        output_tokens: dayRows.reduce((a, r) => a + r.output_tokens, 0),
      });
    }
    return points;
  },

  getDistribution(mode: DataMode): DistributionSlice[] {
    const state = loadState();
    const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
    const rows = state.requests.filter((r) => r.is_demo === (mode === "demo"));
    const total = rows.length || 1;
    const tiers: Array<[string, string]> = [
      ["local", "Local Model"],
      ["budget_cloud", "Budget Cloud"],
      ["premium_cloud", "Premium Cloud"],
    ];
    return tiers
      .map(([key, label]) => {
        const subset = rows.filter((r) => r.model_tier === key);
        const cost = subset.reduce((a, r) => a + Number(r.actual_cost_usd), 0);
        return {
          key,
          label,
          requests: subset.length,
          percentage: Math.round((subset.length / total) * 1000) / 10,
          cost_usd: cost.toFixed(4),
          cost_inr_estimate: calcInr(cost, rate),
        };
      })
      .filter((s) => s.requests > 0);
  },

  generate(payload: GeneratePayload): { ok: true; data: GenerateResponse } | { ok: false; status: number; code: string; message: string } {
    const state = loadState();
    const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
    const policy = payload.routing || state.routing.default_policy;
    const isDemo = payload.demo !== false;

    if (!isDemo) {
      return {
        ok: false,
        status: 503,
        code: "no_providers_configured",
        message: "Live providers are disabled on the public portfolio demo. Switch to Demo mode, or run BudgetFlow AI locally with Ollama / OPENAI_API_KEY.",
      };
    }

    const effectivePolicy = state.routing.local_only_global ? "local_only" : policy;
    const requested = payload.model ? state.models.find((m) => m.model_name === payload.model) : undefined;

    if (effectivePolicy === "local_only" && requested && !requested.is_local) {
      return {
        ok: false,
        status: 403,
        code: "local_only_violation",
        message: `Local-only policy refused hosted model '${requested.model_name}'. A local-only prompt is never sent to a hosted provider.`,
      };
    }

    let chosen = requested;
    let reason = "";
    let fallbackUsed = false;
    if (!chosen) {
      if (effectivePolicy === "local_only" || effectivePolicy === "local_first" || effectivePolicy === "lowest_cost") {
        chosen = state.models.find((m) => m.is_demo_model && m.is_local && m.enabled);
        reason = `${effectivePolicy} policy selected local model '${chosen?.model_name}' to keep hosted API spend at zero.`;
      } else {
        chosen = state.models.find((m) => m.is_demo_model && !m.is_local && m.enabled);
        reason = `${effectivePolicy} policy selected hosted model '${chosen?.model_name}'.`;
      }
    } else {
      reason = `Explicit model selection '${chosen.model_name}' under ${effectivePolicy} policy.`;
    }
    if (!chosen) {
      return {
        ok: false,
        status: 503,
        code: "model_unavailable",
        message: "No matching enabled demo model is available.",
      };
    }

    const inputTokens = Math.max(8, Math.ceil(payload.prompt.length / 4));
    const text = buildSimulatedReply(payload.prompt, chosen.model_name);
    const outputTokens = Math.min(payload.max_output_tokens, Math.max(24, Math.ceil(text.length / 4)));
    const inRate = Number(chosen.input_cost_per_1m_usd);
    const outRate = Number(chosen.output_cost_per_1m_usd);
    const estUsd = chosen.is_local ? 0 : ((inputTokens + 24) * inRate + payload.max_output_tokens * outRate) / 1_000_000;
    const actUsd = chosen.is_local ? 0 : (inputTokens * inRate + outputTokens * outRate) / 1_000_000;

    if (!chosen.is_local) {
      recomputeBudgets(state);
      const exceeded = state.budgets.find(
        (b) => b.is_demo && b.enabled && Number(b.committed_usd) + estUsd > Number(b.limit_usd)
      );
      if (exceeded) {
        if (exceeded.exceeded_action === "fallback_local" && state.routing.fallback_to_local && effectivePolicy !== "cloud_only") {
          const localMdl = state.models.find((m) => m.is_demo_model && m.is_local && m.enabled);
          if (localMdl) {
            chosen = localMdl;
            fallbackUsed = true;
            reason = `Budget-aware fallback rerouted request to local model '${localMdl.model_name}' because '${exceeded.name}' was insufficient.`;
          }
        } else {
          return {
            ok: false,
            status: 429,
            code: "budget_exceeded",
            message: `${exceeded.period} budget '${exceeded.name}' exceeded in isolated demo mode.`,
          };
        }
      }
    }

    const finalAct = chosen.is_local ? 0 : actUsd;
    const finalEst = chosen.is_local ? 0 : estUsd;
    const latency = chosen.is_local ? 215 : chosen.tier === "premium_cloud" ? 680 : 390;
    const id = `req_web_${Math.random().toString(16).slice(2, 10)}`;
    const createdAt = nowIso();

    state.requests.unshift({
      id,
      is_demo: true,
      provider_name: "mock",
      model_name: chosen.model_name,
      model_tier: chosen.tier,
      is_local: chosen.is_local,
      routing_policy: policy,
      routing_reason: reason,
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      max_output_tokens: payload.max_output_tokens,
      estimated_cost_usd: finalEst.toFixed(6),
      actual_cost_usd: finalAct.toFixed(6),
      actual_cost_inr_estimate: calcInr(finalAct, rate),
      cost_status: chosen.is_local ? "local_no_api_cost" : "exact",
      latency_ms: latency,
      status: fallbackUsed ? "fallback_completed" : "completed",
      error_code: null,
      error_message: null,
      prompt_stored: state.settings.store_prompt_content,
      created_at: createdAt,
    });
    recomputeBudgets(state);
    saveState(state);

    return {
      ok: true,
      data: {
        request_id: id,
        text,
        provider: "mock",
        model: chosen.model_name,
        model_tier: chosen.tier,
        is_local: chosen.is_local,
        routing_policy: policy,
        routing_reason: reason,
        usage: { input_tokens: inputTokens, output_tokens: outputTokens, total_tokens: inputTokens + outputTokens },
        estimated_cost_usd: finalEst.toFixed(6),
        hosted_cost_usd: finalAct.toFixed(6),
        estimated_cost_inr: calcInr(finalEst, rate),
        hosted_cost_inr: calcInr(finalAct, rate),
        cost_status: chosen.is_local ? "local_no_api_cost" : "exact",
        latency_ms: latency,
        status: fallbackUsed ? "fallback_completed" : "completed",
        demo: true,
        currency_note: `INR converted at estimated rate ₹${state.settings.usd_to_inr_rate}/USD (public browser demo).`,
        fallback_used: fallbackUsed,
        created_at: createdAt,
      },
    };
  },

  listRequests(params: {
    mode: DataMode;
    page?: number;
    page_size?: number;
    search?: string;
    provider?: string;
    model?: string;
    status?: string;
  }): PaginatedRequests {
    const state = loadState();
    const isDemo = params.mode === "demo";
    let items = state.requests.filter((r) => r.is_demo === isDemo);
    if (params.provider) items = items.filter((r) => r.provider_name === params.provider);
    if (params.model) items = items.filter((r) => r.model_name.toLowerCase().includes(params.model!.toLowerCase()));
    if (params.status) items = items.filter((r) => r.status === params.status);
    if (params.search) {
      const q = params.search.toLowerCase();
      items = items.filter(
        (r) =>
          r.id.toLowerCase().includes(q) ||
          r.model_name.toLowerCase().includes(q) ||
          r.routing_reason.toLowerCase().includes(q)
      );
    }
    const page = params.page ?? 1;
    const size = params.page_size ?? 12;
    const total = items.length;
    const slice = items.slice((page - 1) * size, page * size);
    return {
      items: slice,
      total,
      page,
      page_size: size,
      total_pages: Math.max(1, Math.ceil(total / size)),
      is_demo: isDemo,
    };
  },

  getRequestDetail(id: string): RequestLogDetail {
    const state = loadState();
    const found = state.requests.find((r) => r.id === id) ?? state.requests[0];
    return {
      ...found,
      prompt_text: null,
      response_text: null,
      reservations: [],
    };
  },

  listBudgets(mode: DataMode): BudgetItem[] {
    const state = loadState();
    recomputeBudgets(state);
    saveState(state);
    return state.budgets.filter((b) => b.is_demo === (mode === "demo"));
  },

  createBudget(payload: BudgetCreatePayload): BudgetItem {
    const state = loadState();
    const rate = Number(state.settings.usd_to_inr_rate) || 84.5;
    const now = new Date();
    const item: BudgetItem = {
      id: `bgt_${Math.random().toString(16).slice(2, 10)}`,
      name: payload.name,
      period: payload.period,
      period_key: now.toISOString().slice(0, payload.period === "daily" ? 10 : 7),
      limit_usd: Number(payload.limit_usd).toFixed(2),
      limit_inr_estimate: calcInr(Number(payload.limit_usd), rate),
      settled_usd: "0.000000",
      reserved_usd: "0.000000",
      uncertain_held_usd: "0.000000",
      committed_usd: "0.000000",
      remaining_usd: Number(payload.limit_usd).toFixed(6),
      remaining_inr_estimate: calcInr(Number(payload.limit_usd), rate),
      utilization_pct: 0,
      warning_threshold_pct: payload.warning_threshold_pct,
      status: "healthy",
      timezone: payload.timezone,
      exceeded_action: payload.exceeded_action,
      strict_mode: payload.strict_mode,
      enabled: payload.enabled,
      is_demo: payload.is_demo,
      updated_at: nowIso(),
    };
    state.budgets.push(item);
    recomputeBudgets(state);
    saveState(state);
    return item;
  },

  updateBudget(id: string, payload: Partial<BudgetCreatePayload>): BudgetItem {
    const state = loadState();
    const b = state.budgets.find((x) => x.id === id);
    if (b) {
      if (payload.name !== undefined) b.name = payload.name;
      if (payload.limit_usd !== undefined) b.limit_usd = Number(payload.limit_usd).toFixed(2);
      if (payload.warning_threshold_pct !== undefined) b.warning_threshold_pct = payload.warning_threshold_pct;
      if (payload.exceeded_action !== undefined) b.exceeded_action = payload.exceeded_action;
      if (payload.strict_mode !== undefined) b.strict_mode = payload.strict_mode;
      if (payload.enabled !== undefined) b.enabled = payload.enabled;
      b.updated_at = nowIso();
    }
    recomputeBudgets(state);
    saveState(state);
    return b ?? state.budgets[0];
  },

  deleteBudget(id: string): void {
    const state = loadState();
    state.budgets = state.budgets.filter((x) => x.id !== id);
    saveState(state);
  },

  listProviders(): ProviderItem[] {
    return loadState().providers;
  },

  updateProvider(id: string, payload: { enabled?: boolean; timeout_seconds?: number }): ProviderItem {
    const state = loadState();
    const p = state.providers.find((x) => x.id === id);
    if (p) {
      if (payload.enabled !== undefined) p.enabled = payload.enabled;
      if (payload.timeout_seconds !== undefined) p.timeout_seconds = payload.timeout_seconds;
    }
    saveState(state);
    return p ?? state.providers[0];
  },

  testProvider(id: string): ProviderTestResult {
    if (id === "prov_mock") {
      return {
        provider_id: id,
        connected: true,
        status: "connected",
        message: "Deterministic mock provider is ready (no API key required).",
        latency_ms: 4,
        available_models: ["mock-local-fast", "mock-cloud-budget", "mock-cloud-premium"],
      };
    }
    return {
      provider_id: id,
      connected: false,
      status: "unconfigured",
      message: "Live provider connections require running BudgetFlow AI locally (public demo is safely isolated).",
      latency_ms: 0,
      available_models: [],
    };
  },

  listModels(): ModelItem[] {
    return loadState().models;
  },

  updateModel(id: string, payload: Partial<ModelItem>): ModelItem {
    const state = loadState();
    const m = state.models.find((x) => x.id === id);
    if (m) {
      Object.assign(m, payload);
    }
    saveState(state);
    return m ?? state.models[0];
  },

  getRouting(): RoutingSettings {
    return loadState().routing;
  },

  updateRouting(payload: Partial<RoutingSettings>): RoutingSettings {
    const state = loadState();
    Object.assign(state.routing, payload, { updated_at: nowIso() });
    saveState(state);
    return state.routing;
  },

  getSettings(): AppSettings {
    return loadState().settings;
  },

  updateSettings(payload: Partial<AppSettings>): AppSettings {
    const state = loadState();
    Object.assign(state.settings, payload, { updated_at: nowIso() });
    if (payload.usd_to_inr_rate !== undefined) {
      state.settings.exchange_rate_updated_at = nowIso();
      recomputeBudgets(state);
    }
    saveState(state);
    return state.settings;
  },

  seedDemo(): { status: string; message: string; demo_requests: number; demo_budgets: number } {
    const fresh = makeSeedState();
    saveState(fresh);
    return {
      status: "ok",
      message: `Re-seeded ${fresh.requests.length} synthetic demo requests and ${fresh.budgets.length} demo budgets.`,
      demo_requests: fresh.requests.length,
      demo_budgets: fresh.budgets.length,
    };
  },

  resetDemo(): { status: string; message: string; demo_requests: number; demo_budgets: number } {
    const state = loadState();
    const count = state.requests.filter((r) => r.is_demo).length;
    state.requests = state.requests.filter((r) => !r.is_demo);
    state.budgets = state.budgets.filter((b) => !b.is_demo);
    saveState(state);
    return {
      status: "ok",
      message: `Cleared ${count} synthetic demo request(s).`,
      demo_requests: 0,
      demo_budgets: 0,
    };
  },
};
