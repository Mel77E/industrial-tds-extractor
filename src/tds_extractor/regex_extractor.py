"""Deterministic EN/DE rule-based extractor for structured TDS key-value fields."""

from __future__ import annotations

import re
from typing import Any, Literal
from .schemas import REQUIRED_TDS_FIELDS

PATTERNS: dict[str, re.Pattern[str]] = {
    "product_name": re.compile(
        r"^(?:Product\s*Name|Produktbezeichnung)\s*:\s*(.+)$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "manufacturer": re.compile(
        r"^(?:Manufacturer|Hersteller)\s*:\s*(.+)$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "cas_number": re.compile(
        r"^(?:CAS\s*No\.?|CAS-Nr\.?)\s*:\s*(\d{2,7}-\d{2}-\d)\b",
        re.IGNORECASE | re.MULTILINE,
    ),
    "density_g_cm3": re.compile(
        r"^(?:Density|Dichte)(?:\s*\([^)]*\))?\s*:\s*([0-9]+(?:[.,][0-9]+)?)\s*g/cm3",
        re.IGNORECASE | re.MULTILINE,
    ),
    "voc_g_l": re.compile(
        r"^(?:VOC\s*Content|VOC-Gehalt)\s*:\s*([0-9]+(?:[.,][0-9]+)?)\s*g/L",
        re.IGNORECASE | re.MULTILINE,
    ),
    "solids_content_pct": re.compile(
        r"^(?:Solids\s*Content|Festk(?:oe|ö)rpergehalt)\s*:\s*([0-9]+(?:[.,][0-9]+)?)\s*%",
        re.IGNORECASE | re.MULTILINE,
    ),
    "shelf_life_months": re.compile(
        r"^(?:Shelf\s*Life|Lagerf(?:ae|ä)higkeit)\s*:\s*([0-9]+)\s*(?:months?|Monate?)",
        re.IGNORECASE | re.MULTILINE,
    ),
    "reach_compliant": re.compile(
        r"^(?:REACH\s*Compliant|REACH-konform)\s*:\s*(Yes|No|Ja|Nein)\b",
        re.IGNORECASE | re.MULTILINE,
    ),
}


def detect_language(text: str) -> Literal["EN", "DE", "UNKNOWN"]:
    """Detect EN vs DE datasheet language using high-signal header/field tokens."""
    de_hits = len(re.findall(r"\b(Produktbezeichnung|Hersteller|Dichte|Monate|Technisches Datenblatt)\b", text, re.I))
    en_hits = len(re.findall(r"\b(Product Name|Manufacturer|Density|months|Technical Datasheet)\b", text, re.I))
    if de_hits > en_hits:
        return "DE"
    if en_hits > de_hits:
        return "EN"
    return "UNKNOWN"


def _parse_float(raw: str) -> float:
    return float(raw.replace(",", ".").strip())


def extract_deterministic(text: str) -> tuple[dict[str, Any], list[str], Literal["EN", "DE", "UNKNOWN"]]:
    """Run strict key-value regex rules and report both extracted and missing fields."""
    extracted: dict[str, Any] = {}

    for field_name, pattern in PATTERNS.items():
        match = pattern.search(text)
        if not match:
            continue

        raw_value = match.group(1).strip()
        if field_name in ("density_g_cm3", "voc_g_l", "solids_content_pct"):
            extracted[field_name] = _parse_float(raw_value)
        elif field_name == "shelf_life_months":
            extracted[field_name] = int(raw_value)
        elif field_name == "reach_compliant":
            extracted[field_name] = raw_value.lower() in ("yes", "ja")
        else:
            extracted[field_name] = raw_value

    missing = [field for field in REQUIRED_TDS_FIELDS if field not in extracted]
    language = detect_language(text)
    return extracted, missing, language