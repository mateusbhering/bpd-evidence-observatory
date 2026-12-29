"""Apache Airflow 2.x DAG orchestrating the Global BPD Evidence Medallion Lakehouse.

Task graph:
    [ingest_clinicaltrials, ingest_openalex, ingest_pubmed, ingest_who_gho]
        >> bronze_delta_load
        >> silver_transform_and_filter
        >> silver_extract_outcomes
        >> silver_quality_gate
        >> gold_aggregate_and_export

Zero heavy top-level imports keep scheduler DAG parsing fast and isolated.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from airflow import DAG
from airflow.operators.python import PythonOperator

# Ensure pipeline/src is importable inside Airflow workers without heavy imports at parse time
_SRC_DIR = Path("/opt/airflow/pipeline/src")
if not _SRC_DIR.exists():
    _SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))


def _task_ingest_clinicaltrials(**context: Any) -> dict[str, Any]:
    from ingestion.clinicaltrials import ingest_clinicaltrials

    conf = (context.get("dag_run").conf if context.get("dag_run") else None) or {}
    max_studies = int(conf.get("max_trials", os.environ.get("BPD_MAX_TRIALS", "1000")))
    return ingest_clinicaltrials(max_studies=max_studies)


def _task_ingest_openalex(**context: Any) -> dict[str, Any]:
    from ingestion.openalex import ingest_openalex

    conf = (context.get("dag_run").conf if context.get("dag_run") else None) or {}
    max_works = int(conf.get("max_openalex", os.environ.get("BPD_MAX_OPENALEX", "1200")))
    return ingest_openalex(max_works=max_works)


def _task_ingest_pubmed(**context: Any) -> dict[str, Any]:
    from ingestion.pubmed import ingest_pubmed

    conf = (context.get("dag_run").conf if context.get("dag_run") else None) or {}
    max_articles = int(conf.get("max_pubmed", os.environ.get("BPD_MAX_PUBMED", "800")))
    return ingest_pubmed(max_articles=max_articles)


def _task_ingest_who_gho(**_: Any) -> dict[str, Any]:
    from ingestion.who_gho import ingest_who_gho

    return ingest_who_gho()


def _task_bronze_delta_load(**_: Any) -> dict[str, int]:
    from spark.bronze_ingest import run_bronze_ingest

    return run_bronze_ingest()


def _task_silver_transform(**_: Any) -> dict[str, int]:
    from spark.silver_transform import run_silver_transform

    return run_silver_transform()


def _task_silver_extract_outcomes(**context: Any) -> dict[str, int]:
    from extraction.ollama_extractor import run_spark_extraction

    conf = (context.get("dag_run").conf if context.get("dag_run") else None) or {}
    mode = str(conf.get("extraction_mode", os.environ.get("BPD_EXTRACTION_MODE", "auto")))
    ollama_limit_raw = conf.get(
        "ollama_limit",
        conf.get(
            "extraction_limit",
            os.environ.get("BPD_OLLAMA_LIMIT", os.environ.get("BPD_EXTRACTION_LIMIT", "")),
        ),
    )
    ollama_limit = int(ollama_limit_raw) if str(ollama_limit_raw).strip() else None
    max_total_raw = conf.get("max_total", os.environ.get("BPD_MAX_TOTAL", ""))
    max_total = int(max_total_raw) if str(max_total_raw).strip() else None
    return run_spark_extraction(mode=mode, ollama_limit=ollama_limit, max_total=max_total)


def _task_silver_quality_gate(**_: Any) -> dict[str, Any]:
    from spark.silver_quality_gate import run_silver_quality_gate

    return run_silver_quality_gate()


def _task_gold_aggregate_and_export(**_: Any) -> dict[str, int]:
    from spark.gold_aggregate import run_gold_aggregate

    return run_gold_aggregate()


DEFAULT_ARGS = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=15),
}

with DAG(
    dag_id="bpd_global_evidence_lakehouse",
    description=(
        "100% local Medallion Lakehouse (Bronze -> Silver -> Gold) for global "
        "Borderline Personality Disorder clinical trials, literature, WHO access, "
        "and verified structured outcomes."
    ),
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    schedule="@weekly",
    catchup=False,
    max_active_runs=1,
    tags=["medallion", "pyspark", "delta-lake", "ollama", "clinical-evidence", "bpd"],
) as dag:
    ingest_clinicaltrials = PythonOperator(
        task_id="ingest_clinicaltrials",
        python_callable=_task_ingest_clinicaltrials,
    )

    ingest_openalex = PythonOperator(
        task_id="ingest_openalex",
        python_callable=_task_ingest_openalex,
    )

    ingest_pubmed = PythonOperator(
        task_id="ingest_pubmed",
        python_callable=_task_ingest_pubmed,
    )

    ingest_who_gho = PythonOperator(
        task_id="ingest_who_gho",
        python_callable=_task_ingest_who_gho,
    )

    bronze_delta_load = PythonOperator(
        task_id="bronze_delta_load",
        python_callable=_task_bronze_delta_load,
    )

    silver_transform_and_filter = PythonOperator(
        task_id="silver_transform_and_filter",
        python_callable=_task_silver_transform,
    )

    silver_extract_outcomes = PythonOperator(
        task_id="silver_extract_outcomes",
        python_callable=_task_silver_extract_outcomes,
    )

    silver_quality_gate = PythonOperator(
        task_id="silver_quality_gate",
        python_callable=_task_silver_quality_gate,
    )

    gold_aggregate_and_export = PythonOperator(
        task_id="gold_aggregate_and_export",
        python_callable=_task_gold_aggregate_and_export,
    )

    (
        [ingest_clinicaltrials, ingest_openalex, ingest_pubmed, ingest_who_gho]
        >> bronze_delta_load
        >> silver_transform_and_filter
        >> silver_extract_outcomes
        >> silver_quality_gate
        >> gold_aggregate_and_export
    )
