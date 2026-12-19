# Industrial TDS Hybrid Extractor

[![CI](https://github.com/Mel77E/industrial-tds-extractor/actions/workflows/ci.yml/badge.svg)](https://github.com/Mel77E/industrial-tds-extractor/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688.svg)
![Pydantic v2](https://img.shields.io/badge/Pydantic-v2%20Validation-E92063.svg)

A deterministic-first hybrid extraction reference pipeline for bilingual (**EN / DE**) industrial Technical Datasheets (TDS). Built with **FastAPI**, **Pydantic v2**, **pdfplumber** (with an optional Docling adapter), and **field-level LLM fallback**.

## Architecture

Instead of sending entire documents blindly to an LLM, the pipeline runs strict bilingual rule extraction first and routes **only missing fields** to an LLM fallback—reducing token surface, latency, and API calls while enforcing strict schema validation on every output.

```mermaid
flowchart LR
    A[PDF Upload / File] --> B[Modular Parser<br/>pdfplumber / optional Docling]
    B --> C[EN/DE Deterministic Extractor<br/>Key-Value Regex + Locale Normalization]
    C --> D{Missing Fields?}
    D -- No (0 LLM calls) --> F[Pydantic v2 Validation<br/>CAS & Physical Bounds]
    D -- Yes (Only Missing Fields) --> E[Field-Level LLM Fallback<br/>Offline Mock or OpenAI-Compatible API]
    E --> F
    F --> G[Validated JSON + Routing Telemetry]
```

## Quickstart (Local)

```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
pytest -v
```

## Interactive Web Demo UI

Start the FastAPI service locally and open `http://127.0.0.1:8000` to drag and drop industrial TDS PDFs directly in the browser:

```bash
uvicorn tds_extractor.api:app --app-dir src --reload
```

The interface displays live routing decisions (`deterministic_only` vs. `hybrid_field_fallback`), detected language (`EN`/`DE`), LLM API call count, estimated token savings, processing latency, and the validated Pydantic v2 JSON payload. Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

## FinOps Cost Telemetry

Every `/extract` response includes a `cost_telemetry` block comparing the hybrid pipeline's estimated token usage and USD cost against an LLM-only baseline (`gpt-4o-mini` reference pricing: `$0.15/1M` input, `$0.60/1M` output):

```json
"cost_telemetry": {
  "pricing_reference": "gpt-4o-mini ($0.15/1M in, $0.60/1M out)",
  "estimated_tokens_used": 268,
  "estimated_tokens_baseline": 403,
  "token_savings_pct": 33.48,
  "estimated_cost_usd": 0.000062,
  "baseline_cost_usd": 0.000118
}
```

- **Tier 1 (Structured Datasheets):** `0` LLM calls → **100% token & cost savings**.
- **Tier 2/3 (Partial & Narrative Datasheets):** Only unresolved fields are routed in a single batched fallback call.

## Docker (Production Container)

The repository ships with a non-root production `Dockerfile` and a built-in `/health` check:

```bash
docker build -t industrial-tds-extractor .
docker run --rm -p 8000:8000 industrial-tds-extractor
```

Once running, access the Web Demo UI at `http://localhost:8000` or `/health` for liveness probes.

---

*Disclaimer: All sample technical data sheets, material specifications, and extraction schemas in this repository are fully synthetic and developed independently for demonstration purposes.*

*Copyright (c) 2026 Melda Elmas. All rights reserved. Published for technical evaluation and portfolio review.*
