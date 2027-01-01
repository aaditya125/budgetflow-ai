"""Basic example calling the running BudgetFlow AI gateway using the Python SDK.

Start the backend first:
    cd backend
    uvicorn app.main:app --reload
Then run:
    python examples/basic_request.py
"""

from budgetflow import BudgetFlow


def main() -> None:
    with BudgetFlow(base_url="http://localhost:8000") as client:
        health = client.health()
        print("Gateway status:", health["status"])

        response = client.generate(
            prompt="Explain database normalization.",
            routing="local_first",
            max_output_tokens=300,
        )
        print("\nResponse:\n", response.text)
        print(f"\nProvider: {response.provider} | Model: {response.model}")
        print(f"Routing reason: {response.routing_reason}")
        print(f"Tokens: {response.usage}")
        print(
            f"Hosted cost: ${response.hosted_cost_usd} "
            f"(~₹{response.hosted_cost_inr} estimated)"
        )
        print(f"Demo mode: {response.demo}")


if __name__ == "__main__":
    main()
