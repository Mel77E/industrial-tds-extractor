"""Transparent token and USD cost telemetry comparing hybrid routing vs. LLM-only baseline."""

from __future__ import annotations

from .schemas import CostTelemetry

DEFAULT_INPUT_PRICE_PER_1M_USD = 0.15   # Reference: gpt-4o-mini input pricing
DEFAULT_OUTPUT_PRICE_PER_1M_USD = 0.60  # Reference: gpt-4o-mini output pricing
DEFAULT_PRICING_REFERENCE = "gpt-4o-mini ($0.15/1M in, $0.60/1M out)"

BASE_SYSTEM_PROMPT_TOKENS = 85
PER_FIELD_PROMPT_TOKENS = 14
PER_FIELD_OUTPUT_TOKENS = 16


def estimate_text_tokens(text: str) -> int:
    """Estimate token count using the standard ~4 characters/token heuristic."""
    return max(1, round(len(text) / 4))


def _compute_cost_usd(
    input_tokens: int,
    output_tokens: int,
    input_price_per_1m: float = DEFAULT_INPUT_PRICE_PER_1M_USD,
    output_price_per_1m: float = DEFAULT_OUTPUT_PRICE_PER_1M_USD,
) -> float:
    input_cost = (input_tokens / 1_000_000) * input_price_per_1m
    output_cost = (output_tokens / 1_000_000) * output_price_per_1m
    return round(input_cost + output_cost, 6)


def estimate_extraction_cost(
    text: str,
    missing_fields_count: int,
    total_fields_count: int,
    llm_calls: int,
) -> CostTelemetry:
    """Compute estimated token usage and USD cost vs. a full-document LLM-only baseline."""
    doc_tokens = estimate_text_tokens(text)

    baseline_input = (
        doc_tokens
        + BASE_SYSTEM_PROMPT_TOKENS
        + (total_fields_count * PER_FIELD_PROMPT_TOKENS)
    )
    baseline_output = total_fields_count * PER_FIELD_OUTPUT_TOKENS
    baseline_total = baseline_input + baseline_output

    if llm_calls == 0 or missing_fields_count == 0:
        actual_input = 0
        actual_output = 0
    else:
        actual_input = (
            doc_tokens
            + BASE_SYSTEM_PROMPT_TOKENS
            + (missing_fields_count * PER_FIELD_PROMPT_TOKENS)
        )
        actual_output = missing_fields_count * PER_FIELD_OUTPUT_TOKENS

    actual_total = actual_input + actual_output
    savings_pct = (
        round(((baseline_total - actual_total) / baseline_total) * 100.0, 2)
        if baseline_total > 0
        else 0.0
    )
    savings_pct = max(0.0, min(100.0, savings_pct))

    return CostTelemetry(
        pricing_reference=DEFAULT_PRICING_REFERENCE,
        estimated_tokens_used=actual_total,
        estimated_tokens_baseline=baseline_total,
        token_savings_pct=savings_pct,
        estimated_cost_usd=_compute_cost_usd(actual_input, actual_output),
        baseline_cost_usd=_compute_cost_usd(baseline_input, baseline_output),
    )