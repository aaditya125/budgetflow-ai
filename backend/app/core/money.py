"""Exact monetary accounting helpers using integer nano-USD and Decimal.

Internal billing currency is strictly USD stored as integer nano-dollars:
    1 USD = 1_000_000_000 nano-USD (9 fractional decimal digits).

This avoids binary floating-point rounding drift completely while fitting
comfortably in signed 64-bit SQLite INTEGER columns (~$9.2 billion max).
"""

from __future__ import annotations

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation

NANO_USD_SCALE = 1_000_000_000
NANO_USD_DECIMAL = Decimal(NANO_USD_SCALE)
ONE_MILLION = Decimal(1_000_000)

# Token estimation overhead buffer for chat formatting / tokenizer variance.
INPUT_TOKEN_OVERHEAD_BUFFER = 24
CHARS_PER_TOKEN_CONSERVATIVE = Decimal("3")


def usd_to_nano(amount: Decimal | str | int) -> int:
    """Convert a USD Decimal/string/int amount to exact integer nano-USD."""
    if isinstance(amount, float):
        raise TypeError("Pass Decimal, str, or int for monetary values, never binary float.")
    try:
        dec = Decimal(str(amount))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid monetary amount: {amount!r}") from exc
    if dec < 0:
        raise ValueError("Monetary amounts cannot be negative.")
    return int((dec * NANO_USD_DECIMAL).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def usd_to_nano_ceil(amount: Decimal | str | int) -> int:
    """Convert a USD amount to integer nano-USD rounding UP conservatively."""
    if isinstance(amount, float):
        raise TypeError("Pass Decimal, str, or int for monetary values, never binary float.")
    dec = Decimal(str(amount))
    if dec < 0:
        raise ValueError("Monetary amounts cannot be negative.")
    return int((dec * NANO_USD_DECIMAL).quantize(Decimal("1"), rounding=ROUND_CEILING))


def nano_to_usd_decimal(nano_usd: int) -> Decimal:
    """Convert integer nano-USD to exact Decimal USD."""
    return Decimal(int(nano_usd)) / NANO_USD_DECIMAL


def nano_to_usd_str(nano_usd: int, places: int = 6) -> str:
    """Format integer nano-USD as a fixed-precision USD decimal string."""
    quant = Decimal(1).scaleb(-places)
    return str(nano_to_usd_decimal(nano_usd).quantize(quant, rounding=ROUND_HALF_UP))


def nano_to_inr_str(nano_usd: int, usd_to_inr_rate: Decimal, places: int = 2) -> str:
    """Convert integer nano-USD to an estimated INR string using Decimal math."""
    quant = Decimal(1).scaleb(-places)
    inr = nano_to_usd_decimal(nano_usd) * usd_to_inr_rate
    return str(inr.quantize(quant, rounding=ROUND_HALF_UP))


def calculate_token_cost_nano(
    *,
    input_tokens: int,
    output_tokens: int,
    input_cost_per_1m_nano_usd: int,
    output_cost_per_1m_nano_usd: int,
    round_up: bool = False,
) -> int:
    """Calculate exact cost in nano-USD from token counts and per-1M pricing."""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts must be non-negative.")
    raw = (
        Decimal(input_tokens) * Decimal(input_cost_per_1m_nano_usd)
        + Decimal(output_tokens) * Decimal(output_cost_per_1m_nano_usd)
    ) / ONE_MILLION
    rounding = ROUND_CEILING if round_up else ROUND_HALF_UP
    return int(raw.quantize(Decimal("1"), rounding=rounding))


def estimate_input_tokens_conservative(prompt: str, system_prompt: str | None = None) -> int:
    """Conservatively upper-bound input tokens without external tokenizer dependencies.

    Uses UTF-8 byte-aware sizing (~3 chars/token conservative floor plus framing overhead).
    """
    combined = f"{system_prompt or ''}\n{prompt}" if system_prompt else prompt
    char_count = len(combined)
    byte_count = len(combined.encode("utf-8"))
    # Multi-byte scripts (e.g., Devanagari/CJK/emoji) tokenize denser than ASCII.
    effective_units = max(Decimal(char_count), Decimal(byte_count) * Decimal("0.75"))
    base_tokens = int(
        (effective_units / CHARS_PER_TOKEN_CONSERVATIVE).quantize(
            Decimal("1"), rounding=ROUND_CEILING
        )
    )
    return max(1, base_tokens) + INPUT_TOKEN_OVERHEAD_BUFFER


def estimate_max_request_cost_nano(
    *,
    prompt: str,
    system_prompt: str | None,
    max_output_tokens: int,
    input_cost_per_1m_nano_usd: int,
    output_cost_per_1m_nano_usd: int,
) -> tuple[int, int]:
    """Return (estimated_input_tokens, conservative_max_cost_nano_usd)."""
    est_input_tokens = estimate_input_tokens_conservative(prompt, system_prompt)
    max_cost = calculate_token_cost_nano(
        input_tokens=est_input_tokens,
        output_tokens=max_output_tokens,
        input_cost_per_1m_nano_usd=input_cost_per_1m_nano_usd,
        output_cost_per_1m_nano_usd=output_cost_per_1m_nano_usd,
        round_up=True,
    )
    return est_input_tokens, max_cost
