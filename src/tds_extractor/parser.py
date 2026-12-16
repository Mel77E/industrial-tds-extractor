"""Modular PDF-to-text parser with pdfplumber default and optional Docling backend."""

from __future__ import annotations

import io
from pathlib import Path
import pdfplumber


def extract_text_from_pdf(
    source: Path | str | bytes,
    backend: str = "pdfplumber",
) -> tuple[str, str]:
    """Extract normalized plain text from a PDF file path or raw bytes.

    Returns a tuple of ``(extracted_text, resolved_backend_name)``.
    """
    if backend == "docling":
        return _extract_with_docling(source), "docling"
    return _extract_with_pdfplumber(source), "pdfplumber"


def _extract_with_pdfplumber(source: Path | str | bytes) -> str:
    pdf_input = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else Path(source)
    pages: list[str] = []
    with pdfplumber.open(pdf_input) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text)
    return "\n".join(pages).strip()


def _extract_with_docling(source: Path | str | bytes) -> str:
    """Optional IBM Docling adapter for complex multi-column or scanned layouts."""
    try:
        from docling.document_converter import DocumentConverter  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Docling backend requested but 'docling' is not installed. "
            "Install it optionally or use backend='pdfplumber'."
        ) from exc

    if isinstance(source, (bytes, bytearray)):
        raise ValueError("Docling adapter expects a filesystem path.")

    converter = DocumentConverter()
    result = converter.convert(str(source))
    return result.document.export_to_markdown().strip()