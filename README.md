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
