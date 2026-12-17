"""FastAPI REST service exposing the hybrid TDS extraction pipeline and web demo UI."""

from __future__ import annotations

from pathlib import Path
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from .pipeline import run_extraction_pipeline
from .schemas import ExtractionResponse

STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"

app = FastAPI(
    title="Industrial TDS Hybrid Extractor",
    description=(
        "Deterministic-first hybrid extraction service for EN/DE industrial "
        "technical datasheets (TDS) with field-level LLM fallback and strict Pydantic v2 validation."
    ),
    version="0.2.0",
)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def serve_demo_ui() -> HTMLResponse:
    """Serve the drag-and-drop web demo interface."""
    return HTMLResponse(content=STATIC_INDEX.read_text(encoding="utf-8"))


@app.get("/health")
def health_check() -> dict[str, str]:
    """Liveness check endpoint."""
    return {"status": "ok", "service": "industrial-tds-extractor"}


@app.post("/extract", response_model=ExtractionResponse)
async def extract_datasheet(
    file: UploadFile = File(..., description="Industrial TDS document in PDF format"),
    parser_backend: str = Query(
        default="pdfplumber",
        pattern="^(pdfplumber|docling)$",
        description="PDF parsing backend",
    ),
) -> ExtractionResponse:
    """Extract and validate structured technical specifications from an uploaded PDF."""
    filename = file.filename or "uploaded.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")

    try:
        return run_extraction_pipeline(
            source=pdf_bytes,
            source_name=filename,
            parser_backend=parser_backend,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": "Extracted data failed schema validation.", "errors": exc.errors()},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc