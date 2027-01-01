"""Demonstrates local-only guarantee and budget-aware routing with the Python SDK."""

from budgetflow import BudgetExceededError, BudgetFlow, RoutingError


def main() -> None:
    with BudgetFlow(base_url="http://localhost:8000") as client:
        # 1. Strictly local-only request (never routed to a hosted provider)
        local_resp = client.generate(
            prompt="Explain binary search in two sentences.",
            routing="local_only",
            max_output_tokens=150,
            demo=True,
        )
        print("[local_only]", local_resp.model, "->", local_resp.routing_reason)

        # 2. Attempt to violate local_only with a cloud model (safely rejected)
        try:
            client.generate(
                prompt="Sensitive prompt.",
                routing="local_only",
                model="mock-cloud-premium",
                demo=True,
            )
        except RoutingError as err:
            print("[local_only guard blocked]", err.message)

        # 3. Budget-aware fallback policy
        try:
            routed = client.generate(
                prompt="Summarize why budget reservations prevent runaway API spend.",
                routing="budget_aware_fallback",
                max_output_tokens=200,
                demo=True,
            )
            print(
                f"[budget_aware_fallback] model={routed.model} "
                f"fallback_used={routed.fallback_used} cost=${routed.hosted_cost_usd}"
            )
        except BudgetExceededError as err:
            print("[budget_exceeded]", err.message)

        # 4. Live dashboard summary
        summary = client.usage_summary(mode="demo")
        print(
            f"\nDemo utilization: {summary.budget_utilization_pct}% "
            f"({summary.total_requests} requests, {summary.local_request_pct}% local)"
        )


if __name__ == "__main__":
    main()
