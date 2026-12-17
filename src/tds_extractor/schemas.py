"""Strict Pydantic v2 schemas for industrial technical datasheets (TDS) and routing metadata."""

from __future__ import annotations

import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

CAS_PATTERN = re.compile(r"^\d{2,7}-\d{2}-\d$")

REQUIRED_TDS_FIELDS: tuple[str, ...] = (
    "product_name",
    "manufacturer",
    "cas_number",
    "density_g_cm3",
    "voc_g_l",
    "solids_content_pct",
    "shelf_life_months",
    "reach_compliant",
)


class TDSSpecification(BaseModel):
    """Validated technical specification extracted from an industrial datasheet."""

    model_config = ConfigDict(extra="forbid")

    product_name: str = Field(..., min_length=2, description="Commercial product name")
    manufacturer: str = Field(..., min_length=2, description="Manufacturer or supplier name")
    cas_number: str = Field(..., description="Primary CAS Registry Number (e.g., 25068-38-6)")
    density_g_cm3: float = Field(..., gt=0.1, lt=25.0, description="Density at 20 C in g/cm3")
    voc_g_l: float = Field(..., ge=0.0, le=1500.0, description="Volatile organic compounds in g/L")
    solids_content_pct: float = Field(..., gt=0.0, le=100.0, description="Non-volatile solids content in %")
    shelf_life_months: int = Field(..., gt=0, le=120, description="Unopened storage shelf life in months")
    reach_compliant: bool = Field(..., description="EU REACH compliance indicator")

    @field_validator("cas_number")
    @classmethod
    def validate_cas_number(cls, value: str) -> str:
        cleaned = value.strip()
        if not CAS_PATTERN.match(cleaned):
            raise ValueError(f"Invalid CAS number format: {value!r}")
        return cleaned


class CostTelemetry(BaseModel):
    """Estimated token and USD cost comparison against an LLM-only baseline."""

    model_config = ConfigDict(extra="forbid")

    pricing_reference: str
    estimated_tokens_used: int = Field(..., ge=0)
    estimated_tokens_baseline: int = Field(..., ge=0)
    token_savings_pct: float = Field(..., ge=0.0, le=100.0)
    estimated_cost_usd: float = Field(..., ge=0.0)
    baseline_cost_usd: float = Field(..., ge=0.0)


class ExtractionMetadata(BaseModel):
    """Observability metadata capturing routing decisions and cost drivers."""

    source_file: str
    language: Literal["EN", "DE", "UNKNOWN"]
    parser_backend: str
    extraction_route: Literal["deterministic_only", "hybrid_field_fallback"]
    deterministic_fields: list[str]
    llm_fields: list[str]
    llm_api_calls: int = Field(..., ge=0)
    processing_time_ms: float = Field(..., ge=0.0)
    cost_telemetry: CostTelemetry


class ExtractionResponse(BaseModel):
    """Top-level API response combining validated TDS data with routing telemetry."""

    data: TDSSpecification
    metadata: ExtractionMetadata