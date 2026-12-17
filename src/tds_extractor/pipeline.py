"""Hybrid deterministic-first extraction pipeline with field-level LLM fallback."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any

from .cost_estimator import estimate_extraction_cost
from .llm_fallback import LLMFallbackClient, get_default_llm_client
from .parser import extract_text_from_pdf
from .regex_extractor import extract_deterministic
from .schemas import (
    REQUIRED_TDS_FIELDS,
    ExtractionMetadata,
    ExtractionResponse,
    TDSSpecification,
)


def run_extraction_pipeline(
    source: Path | str | bytes,
    source_name: str | None = None,
    parser_backend: str = "pdfplumber",
    llm_client: LLMFallbackClient | None = None,
) -> ExtractionResponse:
    """Run PDF parsing -> deterministic extraction -> field-level LLM fallback -> Pydantic validation."""
    start_time = time.perf_counter()

    if source_name is None:
        source_name = Path(source).name if isinstance(source, (Path, str)) else "uploaded.pdf"

    text, resolved_backend = extract_text_from_pdf(source, backend=parser_backend)
    if not text:
        raise ValueError(f"No readable text could be extracted from '{source_name}'.")

    deterministic_data, missing_fields, language = extract_deterministic(text)
    merged: dict[str, Any] = dict(deterministic_data)
    llm_fields: list[str] = []
    llm_calls = 0

    if missing_fields:
        client = llm_client or get_default_llm_client()
        fallback_values = client.extract_missing_fields(
            text=text,
            missing_fields=missing_fields,
            language=language,
        )
        llm_calls = 1
        for field in missing_fields:
            if field in fallback_values:
                merged[field] = fallback_values[field]
                llm_fields.append(field)

    validated_spec = TDSSpecification.model_validate(merged)
    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

    cost_telemetry = estimate_extraction_cost(
        text=text,
        missing_fields_count=len(missing_fields),
        total_fields_count=len(REQUIRED_TDS_FIELDS),
        llm_calls=llm_calls,
    )

    metadata = ExtractionMetadata(
        source_file=source_name,
        language=language,
        parser_backend=resolved_backend,
        extraction_route="hybrid_field_fallback" if llm_calls > 0 else "deterministic_only",
        deterministic_fields=list(deterministic_data.keys()),
        llm_fields=llm_fields,
        llm_api_calls=llm_calls,
        processing_time_ms=elapsed_ms,
        cost_telemetry=cost_telemetry,
    )
    return ExtractionResponse(data=validated_spec, metadata=metadata)