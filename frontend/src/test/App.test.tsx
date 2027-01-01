import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";

const mockFetch = vi.fn();
globalThis.fetch = mockFetch as unknown as typeof fetch;

function jsonResponse(data: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  });
}

describe("BudgetFlow AI frontend", () => {
  beforeEach(() => {
    mockFetch.mockReset();
    mockFetch.mockImplementation((input: string) => {
      const url = String(input);
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          app: "BudgetFlow AI",
          version: "0.1.0",
          environment: "test",
          demo_mode_default: true,
          database: "ok",
        });
      }
      if (url.includes("/api/v1/settings")) {
        return jsonResponse({
          display_currency: "INR",
          usd_to_inr_rate: "84.50",
          exchange_rate_updated_at: "2026-12-26T00:00:00Z",
          exchange_rate_source: "manual_estimate",
          exchange_rate_is_estimate: true,
          demo_mode: true,
          store_prompt_content: false,
          retention_days: 90,
          timezone: "Asia/Kolkata",
          theme: "dark",
          updated_at: "2026-12-26T00:00:00Z",
        });
      }
      if (url.includes("/api/v1/usage/summary")) {
        return jsonResponse({
          is_demo: true,
          period: "This month",
          timezone: "Asia/Kolkata",
          display_currency: "INR",
          usd_to_inr_rate: "84.50",
          exchange_rate_updated_at: "2026-12-26T00:00:00Z",
          exchange_rate_is_estimate: true,
          monthly_spend_usd: "8.0900",
          monthly_spend_inr_estimate: "683.60",
          monthly_budget_usd: "11.83",
          monthly_budget_inr_estimate: "999.64",
          remaining_budget_usd: "3.7400",
          remaining_budget_inr_estimate: "316.03",
          budget_utilization_pct: 68.4,
          daily_spend_usd: "0.8500",
          daily_spend_inr_estimate: "71.83",
          total_requests: 96,
          local_requests: 42,
          hosted_requests: 54,
          rejected_requests: 1,
          failed_requests: 1,
          local_request_pct: 43.8,
          total_input_tokens: 185000,
          total_output_tokens: 92000,
          avg_latency_ms: 420,
          warnings: [],
          recent_requests: [],
          providers_online: 1,
          providers_total: 3,
        });
      }
      if (url.includes("/api/v1/usage/daily")) {
        return jsonResponse([
          {
            date: "2026-12-26",
            label: "Sat",
            hosted_cost_usd: "0.85",
            hosted_cost_inr_estimate: "71.83",
            requests: 14,
            local_requests: 6,
            hosted_requests: 8,
            input_tokens: 24000,
            output_tokens: 12000,
          },
        ]);
      }
      if (url.includes("/api/v1/usage/distribution")) {
        return jsonResponse([
          {
            key: "local",
            label: "Local Model",
            requests: 42,
            percentage: 43.8,
            cost_usd: "0.0000",
            cost_inr_estimate: "0.00",
          },
        ]);
      }
      if (url.includes("/api/v1/models")) {
        return jsonResponse([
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
        ]);
      }
      if (url.includes("/api/v1/generate")) {
        return jsonResponse({
          request_id: "req_test_001",
          text: "[Simulated] Database normalization removes redundancy.",
          provider: "mock",
          model: "mock-local-fast",
          model_tier: "local",
          is_local: true,
          routing_policy: "local_first",
          routing_reason: "Local-first policy selected mock-local-fast.",
          usage: { input_tokens: 10, output_tokens: 18, total_tokens: 28 },
          estimated_cost_usd: "0.000000",
          hosted_cost_usd: "0.000000",
          estimated_cost_inr: "0.00",
          hosted_cost_inr: "0.00",
          cost_status: "local_no_api_cost",
          latency_ms: 195,
          status: "completed",
          demo: true,
          currency_note: "INR estimated",
          fallback_used: false,
          created_at: "2026-12-26T00:00:00Z",
        });
      }
      return jsonResponse([]);
    });
  });

  it("renders dashboard KPIs and simulated demo banner", async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText("Monthly Spend")).toBeInTheDocument();
      expect(screen.getAllByText("₹684").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("Demo Mode")).toBeInTheDocument();
      expect(screen.getAllByText(/68\.4%/i).length).toBeGreaterThanOrEqual(1);
    });
  });

  it("navigates to Playground and submits a mock request", async () => {
    const user = userEvent.setup();
    render(<App />);
    await waitFor(() => expect(screen.getByText("Monthly Spend")).toBeInTheDocument());

    await user.click(screen.getByRole("link", { name: /^Playground$/i }));
    await waitFor(() => expect(screen.getByText("Model Playground")).toBeInTheDocument());

    await user.click(screen.getByRole("button", { name: /Send Request/i }));
    await waitFor(() => {
      expect(screen.getByText(/Database normalization removes redundancy/i)).toBeInTheDocument();
      expect(screen.getByText(/Local-first policy selected mock-local-fast/i)).toBeInTheDocument();
    });
  });
});
