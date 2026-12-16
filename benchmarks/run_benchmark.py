"""Run reproducible 3-tier benchmark across the 18 synthetic EN/DE TDS documents."""

from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tds_extractor.pipeline import run_extraction_pipeline  # noqa: E402
from tds_extractor.schemas import REQUIRED_TDS_FIELDS  # noqa: E402

PDF_DIR = ROOT / "data" / "synthetic_pdfs"
GROUND_TRUTH_PATH = ROOT / "data" / "ground_truth.json"
RESULTS_PATH = ROOT / "benchmarks" / "results.json"


def evaluate_tier(records: list[dict]) -> dict:
    total_fields = 0
    correct_fields = 0
    det_fields = 0
    llm_fields = 0
    llm_calls = 0
    latencies_ms: list[float] = []

    for rec in records:
        pdf_path = PDF_DIR / f"{rec['doc_id']}.pdf"
        res = run_extraction_pipeline(pdf_path)
        extracted = res.data.model_dump()

        for field in REQUIRED_TDS_FIELDS:
            total_fields += 1
            if extracted[field] == rec[field]:
                correct_fields += 1

        det_fields += len(res.metadata.deterministic_fields)
        llm_fields += len(res.metadata.llm_fields)
        llm_calls += res.metadata.llm_api_calls
        latencies_ms.append(res.metadata.processing_time_ms)

    docs = len(records)
    return {
        "documents": docs,
        "field_accuracy_pct": round((correct_fields / total_fields) * 100, 2),
        "deterministic_fields_pct": round((det_fields / total_fields) * 100, 2),
        "llm_fields_pct": round((llm_fields / total_fields) * 100, 2),
        "llm_calls_hybrid": llm_calls,
        "llm_calls_baseline": docs,
        "llm_call_reduction_pct": round(((docs - llm_calls) / docs) * 100, 2),
        "avg_latency_ms": round(statistics.mean(latencies_ms), 2),
    }


def main() -> None:
    records = json.loads(GROUND_TRUTH_PATH.read_text(encoding="utf-8"))
    tiers = ("structured", "partial", "narrative")

    summary: dict[str, dict] = {}
    for tier in tiers:
        tier_records = [r for r in records if r["tier"] == tier]
        summary[tier] = evaluate_tier(tier_records)

    summary["overall"] = evaluate_tier(records)

    RESULTS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("| Tier | Docs | Field Accuracy | Deterministic Fields | LLM Fields | LLM Calls (Hybrid vs LLM-Only) | Avg Latency |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for key in ("structured", "partial", "narrative", "overall"):
        m = summary[key]
        print(
            f"| {key} | {m['documents']} | {m['field_accuracy_pct']:.1f}% | "
            f"{m['deterministic_fields_pct']:.1f}% | {m['llm_fields_pct']:.1f}% | "
            f"{m['llm_calls_hybrid']} / {m['llm_calls_baseline']} (-{m['llm_call_reduction_pct']:.1f}%) | "
            f"{m['avg_latency_ms']:.1f} ms |"
        )
    print(f"\nSaved benchmark report to {RESULTS_PATH}")


if __name__ == "__main__":
    main()