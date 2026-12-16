"""Unit and API integration tests for the hybrid TDS extraction pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

from tds_extractor.api import app
from tds_extractor.pipeline import run_extraction_pipeline
from tds_extractor.schemas import REQUIRED_TDS_FIELDS, TDSSpecification

PDF_DIR = Path("data/synthetic_pdfs")
GROUND_TRUTH = json.loads(Path("data/ground_truth.json").read_text(encoding="utf-8"))
GT_BY_ID = {item["doc_id"]: item for item in GROUND_TRUTH}

client = TestClient(app)


def test_tier1_structured_uses_zero_llm_calls() -> None:
    response = run_extraction_pipeline(PDF_DIR / "TDS_001_EN.pdf")
    assert response.metadata.extraction_route == "deterministic_only"
    assert response.metadata.llm_api_calls == 0
    assert len(response.metadata.deterministic_fields) == 8
    assert response.metadata.llm_fields == []
    assert response.data.product_name == GT_BY_ID["TDS_001_EN"]["product_name"]
    assert response.data.density_g_cm3 == GT_BY_ID["TDS_001_EN"]["density_g_cm3"]


def test_tier2_german_partial_routes_only_missing_fields() -> None:
    response = run_extraction_pipeline(PDF_DIR / "TDS_008_DE.pdf")
    assert response.metadata.language == "DE"
    assert response.metadata.extraction_route == "hybrid_field_fallback"
    assert response.metadata.llm_api_calls == 1
    assert len(response.metadata.deterministic_fields) == 5
    assert sorted(response.metadata.llm_fields) == [
        "reach_compliant",
        "shelf_life_months",
        "solids_content_pct",
    ]
    assert response.data.solids_content_pct == GT_BY_ID["TDS_008_DE"]["solids_content_pct"]
    assert response.data.reach_compliant is True


def test_tier3_narrative_matches_ground_truth() -> None:
    response = run_extraction_pipeline(PDF_DIR / "TDS_017_EN.pdf")
    assert response.metadata.extraction_route == "hybrid_field_fallback"
    assert response.metadata.llm_api_calls == 1
    assert len(response.metadata.deterministic_fields) == 3
    assert len(response.metadata.llm_fields) == 5
    assert response.data.reach_compliant is False
    assert response.data.voc_g_l == GT_BY_ID["TDS_017_EN"]["voc_g_l"]


def test_all_18_synthetic_documents_match_ground_truth() -> None:
    for record in GROUND_TRUTH:
        pdf_path = PDF_DIR / f"{record['doc_id']}.pdf"
        result = run_extraction_pipeline(pdf_path)
        extracted = result.data.model_dump()
        for field in REQUIRED_TDS_FIELDS:
            assert extracted[field] == record[field], f"Mismatch on {record['doc_id']}.{field}"


def test_schema_rejects_invalid_cas_number() -> None:
    with pytest.raises(ValidationError):
        TDSSpecification(
            product_name="Test Coat",
            manufacturer="Test GmbH",
            cas_number="NOT-A-CAS",
            density_g_cm3=1.2,
            voc_g_l=10.0,
            solids_content_pct=60.0,
            shelf_life_months=12,
            reach_compliant=True,
        )


def test_api_health_and_extract_endpoints() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    pdf_path = PDF_DIR / "TDS_002_DE.pdf"
    with pdf_path.open("rb") as fp:
        res = client.post("/extract", files={"file": (pdf_path.name, fp, "application/pdf")})

    assert res.status_code == 200
    payload = res.json()
    assert payload["metadata"]["language"] == "DE"
    assert payload["metadata"]["llm_api_calls"] == 0
    assert payload["data"]["cas_number"] == "25068-38-6"


def test_api_rejects_non_pdf_upload() -> None:
    res = client.post("/extract", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert res.status_code == 400