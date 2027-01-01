# BudgetFlow AI Python SDK

Lightweight, typed Python client for the BudgetFlow AI gateway REST API.

## Install

```bash
pip install -e ./sdk
```

## Quick Start

```python
from budgetflow import BudgetFlow

client = BudgetFlow(base_url="http://localhost:8000")

response = client.generate(
    prompt="Explain database normalization.",
    routing="local_first",
    max_output_tokens=300,
)

print(response.text)
print(response.usage)
```
