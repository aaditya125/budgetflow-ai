"""Tests for exact monetary accounting, token sizing, and currency conversion."""

from decimal import Decimal

import pytest

from app.core.money import (
    calculate_token_cost_nano,
    estimate_input_tokens_conservative,
    estimate_max_request_cost_nano,
    nano_to_inr_str,
    nano_to_usd_str,
    usd_to_nano,
)


def test_usd_to_nano_rejects_binary_float() -> None:
    with pytest.raises(TypeError):
        usd_to_nano(0.1)  # type: ignore[arg-type]


def test_exact_decimal_token_cost_calculation() -> None:
    # 10,000 input @ $0.15/1M = $0.001500
    # 2,000 output @ $0.60/1M = $0.001200
    # Total = $0.002700 exactly
    cost = calculate_token_cost_nano(
        input_tokens=10_000,
        output_tokens=2_000,
        input_cost_per_1m_nano_usd=usd_to_nano(Decimal("0.15")),
        output_cost_per_1m_nano_usd=usd_to_nano(Decimal("0.60")),
    )
    assert nano_to_usd_str(cost, places=6) == "0.002700"


def test_inr_conversion_uses_decimal_precision() -> None:
    nano = usd_to_nano(Decimal("1.00"))
    assert nano_to_inr_str(nano, Decimal("84.50")) == "84.50"

    nano_small = usd_to_nano(Decimal("10.00"))
    assert nano_to_inr_str(nano_small, Decimal("83.75")) == "837.50"


def test_conservative_max_cost_scales_with_multibyte_prompt() -> None:
    ascii_tokens = estimate_input_tokens_conservative("hello world " * 10)
    indic_tokens = estimate_input_tokens_conservative("नमस्ते दुनिया " * 10)
    assert indic_tokens >= ascii_tokens

    est_in, max_cost = estimate_max_request_cost_nano(
        prompt="Explain ACID properties in SQL databases.",
        system_prompt="Be concise.",
        max_output_tokens=500,
        input_cost_per_1m_nano_usd=usd_to_nano(Decimal("2.50")),
        output_cost_per_1m_nano_usd=usd_to_nano(Decimal("10.00")),
    )
    assert est_in > 24
    assert max_cost >= calculate_token_cost_nano(
        input_tokens=est_in,
        output_tokens=500,
        input_cost_per_1m_nano_usd=usd_to_nano(Decimal("2.50")),
        output_cost_per_1m_nano_usd=usd_to_nano(Decimal("10.00")),
    )
