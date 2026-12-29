#!/usr/bin/env python3
"""Standalone CLI runner for the Global BPD Evidence & Hope Observatory pipeline.

Runs inside Docker (full PySpark + Delta Lake engine) or directly on a local host.
When ``--engine auto`` is selected, the runner automatically uses PySpark + Delta Lake
if both ``pyspark`` and a working JVM are present, and falls back cleanly to a thin
pure-Python compatibility runner (sharing the exact same ingestion, taxonomy,
extraction, quality-gate, and Gold export logic) on hosts without a local JDK.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any

# Guarantee pipeline/src is on sys.path regardless of working directory
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from config import (  # noqa: E402
    get_bronze_dir,
    get_raw_dir,
    get_silver_dir,
    load_clinical_taxonomy,
    load_longitudinal_benchmarks,
)
from extraction.ollama_extractor import run_extraction, run_spark_extraction  # noqa: E402
from ingestion.clinicaltrials import ingest_clinicaltrials  # noqa: E402
from ingestion.common import read_jsonl  # noqa: E402
from ingestion.openalex import ingest_openalex  # noqa: E402
from ingestion.pubmed import ingest_pubmed  # noqa: E402
from ingestion.who_gho import ingest_who_gho  # noqa: E402
from spark.bronze_ingest import run_bronze_ingest  # noqa: E402
from spark.gold_aggregate import (  # noqa: E402
    _load_source_manifests,
    build_gold_payloads,
    export_gold_json_files,
    run_gold_aggregate,
)
from spark.silver_quality_gate import (  # noqa: E402
    apply_quality_gate_batch,
    run_silver_quality_gate,
)
from spark.silver_transform import (  # noqa: E402
    pivot_who_mental_health,
    run_silver_transform,
    unify_and_normalize_records,
)

logger = logging.getLogger("run_local_pipeline")


def _spark_runtime_available() -> bool:
    """Return True if ``pyspark``, ``delta``, and a working ``java`` binary are available."""
    if importlib.util.find_spec("pyspark") is None or importlib.util.find_spec("delta") is None:
        return False
    try:
        res = subprocess.run(
            ["java", "-version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=5,
        )
        return res.returncode == 0
    except Exception:
        return False


def _write_jsonl_simple(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")


def _run_ingest(max_trials: int, max_openalex: int, max_pubmed: int) -> None:
    logger.info("=== Stage 1: Real Public API Ingestion ===")
    ingest_clinicaltrials(max_studies=max_trials)
    ingest_openalex(max_works=max_openalex)
    ingest_pubmed(max_articles=max_pubmed)
    ingest_who_gho()


def _run_python_stage(
    stage: str,
    extraction_mode: str,
    ollama_limit: int | None,
    max_total: int | None,
    checkpoint_interval: int,
) -> None:
    """Thin compatibility runner executing the shared Silver/DQ/Gold logic without a JVM."""
    raw_dir = get_raw_dir()
    bronze_staging = get_bronze_dir() / "_compat"
    silver_staging = get_silver_dir() / "_compat"

    if stage in {"all", "bronze"}:
        logger.info("=== Stage 2 (Python compat): Bronze Staging ===")
        for src, fname, target in (
            ("clinicaltrials", "studies.jsonl", "clinical_trials.jsonl"),
            ("openalex", "works.jsonl", "openalex_works.jsonl"),
            ("pubmed", "articles.jsonl", "pubmed_articles.jsonl"),
            ("who_gho", "indicators.jsonl", "who_mental_health.jsonl"),
        ):
            rows = read_jsonl(raw_dir / src / fname)
            _write_jsonl_simple(rows, bronze_staging / target)
            logger.info("Bronze compat %s: %d rows", target, len(rows))

    if stage in {"all", "silver"}:
        logger.info("=== Stage 3 (Python compat): Silver Transform & Taxonomy Normalization ===")
        taxonomy = load_clinical_taxonomy()
        ct_rows = read_jsonl(bronze_staging / "clinical_trials.jsonl") or read_jsonl(
            raw_dir / "clinicaltrials" / "studies.jsonl"
        )
        oa_rows = read_jsonl(bronze_staging / "openalex_works.jsonl") or read_jsonl(
            raw_dir / "openalex" / "works.jsonl"
        )
        pm_rows = read_jsonl(bronze_staging / "pubmed_articles.jsonl") or read_jsonl(
            raw_dir / "pubmed" / "articles.jsonl"
        )
        who_rows = read_jsonl(bronze_staging / "who_mental_health.jsonl") or read_jsonl(
            raw_dir / "who_gho" / "indicators.jsonl"
        )

        unified, candidates = unify_and_normalize_records(
            pubmed_rows=pm_rows,
            openalex_rows=oa_rows,
            clinicaltrials_rows=ct_rows,
            taxonomy=taxonomy,
        )
        who_pivoted = pivot_who_mental_health(who_rows)
        _write_jsonl_simple(unified, silver_staging / "publications_all.jsonl")
        _write_jsonl_simple(candidates, silver_staging / "clinical_evidence_candidates.jsonl")
        _write_jsonl_simple(who_pivoted, silver_staging / "who_mental_health_access.jsonl")
        logger.info(
            "Silver compat complete: publications=%d, candidates=%d, who_countries=%d",
            len(unified),
            len(candidates),
            len(who_pivoted),
        )

    if stage in {"all", "extract"}:
        logger.info("=== Stage 4 (Python compat): Structured Outcome Extraction ===")
        candidates = read_jsonl(silver_staging / "clinical_evidence_candidates.jsonl")
        run_extraction(
            candidates=candidates,
            output_jsonl_path=get_silver_dir() / "_staging" / "treatment_outcomes_raw.jsonl",
            mode=extraction_mode,
            ollama_limit=ollama_limit,
            max_total=max_total,
            checkpoint_interval=checkpoint_interval,
        )

    if stage in {"all", "quality_gate"}:
        logger.info("=== Stage 5 (Python compat): Clinical Data Quality Gate ===")
        candidates = read_jsonl(silver_staging / "clinical_evidence_candidates.jsonl")
        raw_outcomes = read_jsonl(get_silver_dir() / "_staging" / "treatment_outcomes_raw.jsonl")
        verified, quarantined, metrics = apply_quality_gate_batch(
            raw_outcomes=raw_outcomes,
            total_candidates=len(candidates),
        )
        _write_jsonl_simple(verified, silver_staging / "treatment_outcomes_verified.jsonl")
        _write_jsonl_simple(quarantined, silver_staging / "treatment_outcomes_quarantine.jsonl")
        with (silver_staging / "dq_metrics.json").open("w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=2)
        logger.info("Quality Gate compat metrics: %s", metrics)

    if stage in {"all", "gold"}:
        logger.info("=== Stage 6 (Python compat): Gold Aggregations & JSON Export ===")
        taxonomy = load_clinical_taxonomy()
        benchmarks = load_longitudinal_benchmarks()
        publications = read_jsonl(silver_staging / "publications_all.jsonl")
        verified = read_jsonl(silver_staging / "treatment_outcomes_verified.jsonl")
        who_access = read_jsonl(silver_staging / "who_mental_health_access.jsonl")
        clinical_trials = read_jsonl(bronze_staging / "clinical_trials.jsonl") or read_jsonl(
            raw_dir / "clinicaltrials" / "studies.jsonl"
        )
        dq_path = silver_staging / "dq_metrics.json"
        dq_metrics = json.loads(dq_path.read_text(encoding="utf-8")) if dq_path.exists() else {}
        payloads = build_gold_payloads(
            publications=publications,
            verified_outcomes=verified,
            clinical_trials=clinical_trials,
            who_access=who_access,
            dq_metrics=dq_metrics,
            taxonomy=taxonomy,
            benchmarks=benchmarks,
            sources_manifest=_load_source_manifests(),
        )
        export_gold_json_files(payloads)


def _run_spark_stage(
    stage: str,
    extraction_mode: str,
    ollama_limit: int | None,
    max_total: int | None,
    checkpoint_interval: int,
) -> None:
    if stage in {"all", "bronze"}:
        logger.info("=== Stage 2 (PySpark + Delta): Bronze Delta Load ===")
        run_bronze_ingest()
    if stage in {"all", "silver"}:
        logger.info("=== Stage 3 (PySpark + Delta): Silver Transform & Filter ===")
        run_silver_transform()
    if stage in {"all", "extract"}:
        logger.info("=== Stage 4 (PySpark + Delta): Structured Outcome Extraction ===")
        run_spark_extraction(
            mode=extraction_mode,
            ollama_limit=ollama_limit,
            max_total=max_total,
            checkpoint_interval=checkpoint_interval,
        )
    if stage in {"all", "quality_gate"}:
        logger.info("=== Stage 5 (PySpark + Delta): Silver Quality Gate ===")
        run_silver_quality_gate()
    if stage in {"all", "gold"}:
        logger.info("=== Stage 6 (PySpark + Delta): Gold Delta & JSON Export ===")
        run_gold_aggregate()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(
        description="Run the Global BPD Evidence Medallion pipeline locally or inside Docker."
    )
    parser.add_argument(
        "--stage",
        choices=["all", "ingest", "bronze", "silver", "extract", "quality_gate", "gold"],
        default="all",
        help="Pipeline stage to execute (default: all).",
    )
    parser.add_argument(
        "--engine",
        choices=["auto", "spark", "python"],
        default="auto",
        help="Execution engine: auto-detect Spark+Delta or force spark/python (default: auto).",
    )
    parser.add_argument(
        "--extraction-mode",
        choices=["auto", "ollama", "deterministic"],
        default="auto",
        help="Extraction backend: auto (Ollama if reachable else deterministic), ollama, or deterministic.",
    )
    parser.add_argument(
        "--ollama-limit",
        "--extraction-limit",
        dest="ollama_limit",
        type=int,
        default=None,
        help="Cap NEW Ollama LLM calls (remaining candidates continue deterministically in auto mode).",
    )
    parser.add_argument(
        "--max-total",
        type=int,
        default=None,
        help="Optional hard cap on total newly extracted records (default: None = all candidates).",
    )
    parser.add_argument("--checkpoint-interval", type=int, default=25)
    parser.add_argument("--max-trials", type=int, default=1000)
    parser.add_argument("--max-openalex", type=int, default=1200)
    parser.add_argument("--max-pubmed", type=int, default=800)
    parser.add_argument("--skip-ingest", action="store_true", help="Skip API fetching and use existing data/raw.")
    args = parser.parse_args()

    if args.stage in {"all", "ingest"} and not args.skip_ingest:
        _run_ingest(
            max_trials=args.max_trials,
            max_openalex=args.max_openalex,
            max_pubmed=args.max_pubmed,
        )
    if args.stage == "ingest":
        return

    engine = args.engine
    if engine == "auto":
        engine = "spark" if _spark_runtime_available() else "python"
        logger.info("Auto-selected execution engine: %s", engine)

    if engine == "spark":
        _run_spark_stage(
            stage=args.stage,
            extraction_mode=args.extraction_mode,
            ollama_limit=args.ollama_limit,
            max_total=args.max_total,
            checkpoint_interval=args.checkpoint_interval,
        )
    else:
        _run_python_stage(
            stage=args.stage,
            extraction_mode=args.extraction_mode,
            ollama_limit=args.ollama_limit,
            max_total=args.max_total,
            checkpoint_interval=args.checkpoint_interval,
        )


if __name__ == "__main__":
    main()
