"""Generate a balanced 3-tier synthetic EN/DE industrial TDS corpus (PDF) + ground truth."""

from __future__ import annotations

import json
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUTPUT_DIR = Path("data/synthetic_pdfs")
GROUND_TRUTH_PATH = Path("data/ground_truth.json")

SYNTHETIC_RECORDS = [
    # --- TIER 1: STRUCTURED (6 PDFs — 3 EN, 3 DE) ---
    {
        "doc_id": "TDS_001_EN", "language": "EN", "tier": "structured",
        "product_name": "AeroShield NanoCoat 210", "manufacturer": "Nordic Surface GmbH",
        "cas_number": "68515-48-0", "density_g_cm3": 1.18, "voc_g_l": 12.5,
        "solids_content_pct": 64.5, "shelf_life_months": 12, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_002_DE", "language": "DE", "tier": "structured",
        "product_name": "ThermoGuard Epoxid 450", "manufacturer": "RheinChem Werkstoffe AG",
        "cas_number": "25068-38-6", "density_g_cm3": 1.34, "voc_g_l": 8.0,
        "solids_content_pct": 78.0, "shelf_life_months": 18, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_003_EN", "language": "EN", "tier": "structured",
        "product_name": "HydroBarrier Primer X4", "manufacturer": "RhineCoat Systems GmbH",
        "cas_number": "13463-67-7", "density_g_cm3": 1.42, "voc_g_l": 24.0,
        "solids_content_pct": 58.2, "shelf_life_months": 24, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_004_DE", "language": "DE", "tier": "structured",
        "product_name": "KorrosionsSchutz ZN-90", "manufacturer": "Alpen Polymer GmbH",
        "cas_number": "7440-66-6", "density_g_cm3": 2.05, "voc_g_l": 45.0,
        "solids_content_pct": 82.4, "shelf_life_months": 12, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_005_EN", "language": "EN", "tier": "structured",
        "product_name": "FlexiBond PU-320", "manufacturer": "Danube Adhesives GmbH",
        "cas_number": "9009-54-5", "density_g_cm3": 1.09, "voc_g_l": 5.5,
        "solids_content_pct": 71.0, "shelf_life_months": 9, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_006_DE", "language": "DE", "tier": "structured",
        "product_name": "IndustrieHarz ACR-77", "manufacturer": "Neckar Chemie GmbH",
        "cas_number": "9011-14-7", "density_g_cm3": 1.15, "voc_g_l": 31.5,
        "solids_content_pct": 52.8, "shelf_life_months": 24, "reach_compliant": False,
    },
    # --- TIER 2: PARTIALLY STRUCTURED (6 PDFs — 3 EN, 3 DE) ---
    {
        "doc_id": "TDS_007_EN", "language": "EN", "tier": "partial",
        "product_name": "OptiClear SolGel 88", "manufacturer": "Baltic Nano Labs",
        "cas_number": "7631-86-9", "density_g_cm3": 0.96, "voc_g_l": 3.2,
        "solids_content_pct": 34.0, "shelf_life_months": 6, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_008_DE", "language": "DE", "tier": "partial",
        "product_name": "SilikonLack HT-600", "manufacturer": "Bavaria Surface Tech",
        "cas_number": "63148-62-9", "density_g_cm3": 1.12, "voc_g_l": 19.2,
        "solids_content_pct": 61.5, "shelf_life_months": 12, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_009_EN", "language": "EN", "tier": "partial",
        "product_name": "DuraGlide PTFE-Mix 15", "manufacturer": "NorthSea Industrial Materials",
        "cas_number": "9002-84-0", "density_g_cm3": 1.54, "voc_g_l": 14.0,
        "solids_content_pct": 68.0, "shelf_life_months": 18, "reach_compliant": False,
    },
    {
        "doc_id": "TDS_010_DE", "language": "DE", "tier": "partial",
        "product_name": "KaltHaft Primer K2", "manufacturer": "Weser Beschichtungen GmbH",
        "cas_number": "108-88-3", "density_g_cm3": 0.89, "voc_g_l": 52.0,
        "solids_content_pct": 46.5, "shelf_life_months": 12, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_011_EN", "language": "EN", "tier": "partial",
        "product_name": "ElectroCoat EC-500", "manufacturer": "Nordmark Surface Engineering",
        "cas_number": "25038-59-9", "density_g_cm3": 1.27, "voc_g_l": 9.8,
        "solids_content_pct": 74.2, "shelf_life_months": 15, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_012_DE", "language": "DE", "tier": "partial",
        "product_name": "BioResin OekoCoat 10", "manufacturer": "Spree Green Polymers",
        "cas_number": "8001-22-7", "density_g_cm3": 1.04, "voc_g_l": 1.5,
        "solids_content_pct": 88.0, "shelf_life_months": 12, "reach_compliant": True,
    },
    # --- TIER 3: NARRATIVE / UNSTRUCTURED (6 PDFs — 3 EN, 3 DE) ---
    {
        "doc_id": "TDS_013_EN", "language": "EN", "tier": "narrative",
        "product_name": "NovaSeal Hybrid 900", "manufacturer": "Taunus Material Solutions",
        "cas_number": "25085-99-8", "density_g_cm3": 1.22, "voc_g_l": 11.0,
        "solids_content_pct": 69.5, "shelf_life_months": 18, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_014_DE", "language": "DE", "tier": "narrative",
        "product_name": "VarioCoat Keramik 55", "manufacturer": "Main Surface Systems GmbH",
        "cas_number": "1344-28-1", "density_g_cm3": 1.61, "voc_g_l": 6.5,
        "solids_content_pct": 76.0, "shelf_life_months": 24, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_015_EN", "language": "EN", "tier": "narrative",
        "product_name": "CryoCoat Industrial B7", "manufacturer": "Polaris Polymers Ltd.",
        "cas_number": "9003-07-0", "density_g_cm3": 0.94, "voc_g_l": 17.5,
        "solids_content_pct": 54.0, "shelf_life_months": 12, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_016_DE", "language": "DE", "tier": "narrative",
        "product_name": "StrukturKleber SK-40", "manufacturer": "Isar Werkstofftechnik",
        "cas_number": "25068-38-6", "density_g_cm3": 1.31, "voc_g_l": 4.0,
        "solids_content_pct": 91.5, "shelf_life_months": 9, "reach_compliant": True,
    },
    {
        "doc_id": "TDS_017_EN", "language": "EN", "tier": "narrative",
        "product_name": "PlasmaPrime Ti-12", "manufacturer": "Vanguard Coatings EU",
        "cas_number": "13463-67-7", "density_g_cm3": 1.49, "voc_g_l": 28.0,
        "solids_content_pct": 63.0, "shelf_life_months": 12, "reach_compliant": False,
    },
    {
        "doc_id": "TDS_018_DE", "language": "DE", "tier": "narrative",
        "product_name": "SchutzLack UV-Pro", "manufacturer": "Havel Industrial Coatings",
        "cas_number": "9003-01-4", "density_g_cm3": 1.11, "voc_g_l": 2.5,
        "solids_content_pct": 95.0, "shelf_life_months": 15, "reach_compliant": True,
    },
]


def fmt_de(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def draw_lines(c: canvas.Canvas, lines: list[str], x: int, y: int, step: int = 20) -> None:
    for line in lines:
        c.drawString(x, y, line)
        y -= step


def create_pdf(record: dict, out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=A4)
    width, height = A4
    lang = record["language"]
    tier = record["tier"]

    c.setFont("Helvetica-Bold", 15)
    title = "TECHNICAL DATASHEET (TDS)" if lang == "EN" else "TECHNISCHES DATENBLATT (TDB)"
    c.drawString(50, height - 60, title)

    c.setFont("Helvetica", 9)
    c.drawString(50, height - 78, f"Document ID: {record['doc_id']}  |  Synthetic Corpus ({tier})")
    c.line(50, height - 86, width - 50, height - 86)

    c.setFont("Helvetica", 11)
    y = height - 115

    if tier == "structured":
        if lang == "EN":
            lines = [
                f"Product Name: {record['product_name']}",
                f"Manufacturer: {record['manufacturer']}",
                f"CAS No.: {record['cas_number']}",
                f"Density (20 C): {record['density_g_cm3']:.2f} g/cm3",
                f"VOC Content: {record['voc_g_l']:.1f} g/L",
                f"Solids Content: {record['solids_content_pct']:.1f} %",
                f"Shelf Life: {record['shelf_life_months']} months",
                f"REACH Compliant: {'Yes' if record['reach_compliant'] else 'No'}",
            ]
        else:
            lines = [
                f"Produktbezeichnung: {record['product_name']}",
                f"Hersteller: {record['manufacturer']}",
                f"CAS-Nr.: {record['cas_number']}",
                f"Dichte (20 C): {fmt_de(record['density_g_cm3'])} g/cm3",
                f"VOC-Gehalt: {fmt_de(record['voc_g_l'], 1)} g/L",
                f"Festkoerpergehalt: {fmt_de(record['solids_content_pct'], 1)} %",
                f"Lagerfaehigkeit: {record['shelf_life_months']} Monate",
                f"REACH-konform: {'Ja' if record['reach_compliant'] else 'Nein'}",
            ]
        draw_lines(c, lines, 50, y, step=22)

    elif tier == "partial":
        if lang == "EN":
            comp = "fully meets EU REACH obligations" if record["reach_compliant"] else "currently requires REACH exemption review"
            lines = [
                f"Product Name: {record['product_name']}",
                f"Manufacturer: {record['manufacturer']}",
                f"CAS No.: {record['cas_number']}",
                f"Density (20 C): {record['density_g_cm3']:.2f} g/cm3",
                f"VOC Content: {record['voc_g_l']:.1f} g/L",
                "",
                "Processing & Storage Notes:",
                f"By weight, the non-volatile solids fraction is approximately {record['solids_content_pct']:.1f} %.",
                f"Unopened drums remain usable for up to {record['shelf_life_months']} months under dry storage.",
                f"Regulatory note: This formulation {comp}.",
            ]
        else:
            comp = "erfuellt alle Anforderungen der EU-REACH-Verordnung" if record["reach_compliant"] else "unterliegt derzeit einer REACH-Ausnahmepruefung"
            lines = [
                f"Produktbezeichnung: {record['product_name']}",
                f"Hersteller: {record['manufacturer']}",
                f"CAS-Nr.: {record['cas_number']}",
                f"Dichte (20 C): {fmt_de(record['density_g_cm3'])} g/cm3",
                f"VOC-Gehalt: {fmt_de(record['voc_g_l'], 1)} g/L",
                "",
                "Hinweise zu Verarbeitung und Lagerung:",
                f"Der nichtfluechtige Anteil nach Gewicht liegt bei rund {fmt_de(record['solids_content_pct'], 1)} %.",
                f"Im ungeoeffneten Originalgebinde ist das Material bis zu {record['shelf_life_months']} Monate haltbar.",
                f"Regulatorischer Hinweis: Diese Rezeptur {comp}.",
            ]
        draw_lines(c, lines, 50, y, step=20)

    else:
        if lang == "EN":
            comp = "fully meets EU REACH obligations" if record["reach_compliant"] else "currently requires REACH exemption review"
            lines = [
                f"Product Name: {record['product_name']}",
                f"Manufacturer: {record['manufacturer']}",
                f"CAS No.: {record['cas_number']}",
                "",
                "Technical & Compliance Summary:",
                f"Lab measurements at ambient temperature show a specific gravity near {record['density_g_cm3']:.2f} g/cm3.",
                f"Volatile emissions during industrial spraying stay around {record['voc_g_l']:.1f} g/L.",
                f"By weight, the non-volatile solids fraction is approximately {record['solids_content_pct']:.1f} %.",
                f"Unopened drums remain usable for up to {record['shelf_life_months']} months under dry storage.",
                f"Regulatory note: This formulation {comp}.",
            ]
        else:
            comp = "erfuellt alle Anforderungen der EU-REACH-Verordnung" if record["reach_compliant"] else "unterliegt derzeit einer REACH-Ausnahmepruefung"
            lines = [
                f"Produktbezeichnung: {record['product_name']}",
                f"Hersteller: {record['manufacturer']}",
                f"CAS-Nr.: {record['cas_number']}",
                "",
                "Technische Hinweise und Konformitaet:",
                f"Bei Raumtemperatur liegt die gemessene Masse pro Volumen bei rund {fmt_de(record['density_g_cm3'])} g/cm3.",
                f"Die fluechtigen organischen Anteile betragen im Betrieb etwa {fmt_de(record['voc_g_l'], 1)} g/L.",
                f"Der nichtfluechtige Anteil nach Gewicht liegt bei rund {fmt_de(record['solids_content_pct'], 1)} %.",
                f"Im ungeoeffneten Originalgebinde ist das Material bis zu {record['shelf_life_months']} Monate haltbar.",
                f"Regulatorischer Hinweis: Diese Rezeptur {comp}.",
            ]
        draw_lines(c, lines, 50, y, step=19)

    c.save()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for record in SYNTHETIC_RECORDS:
        create_pdf(record, OUTPUT_DIR / f"{record['doc_id']}.pdf")

    GROUND_TRUTH_PATH.write_text(
        json.dumps(SYNTHETIC_RECORDS, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Generated {len(SYNTHETIC_RECORDS)} synthetic TDS PDFs in {OUTPUT_DIR}")
    print(f"Saved ground truth to {GROUND_TRUTH_PATH}")


if __name__ == "__main__":
    main()