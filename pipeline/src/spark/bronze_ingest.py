"""Bronze layer: ingest raw public API JSONL landings into explicit-schema Delta Lake tables."""

from __future__ import annotations

import logging
from pathlib import Path

from config import get_raw_dir
from spark.session import bronze_path, build_spark_session, upsert_delta

logger = logging.getLogger(__name__)


def _build_schemas():
    from pyspark.sql import types as T

    clinical_trials_schema = T.StructType(
        [
            T.StructField("nct_id", T.StringType(), False),
            T.StructField("title", T.StringType(), True),
            T.StructField("official_title", T.StringType(), True),
            T.StructField("overall_status", T.StringType(), True),
            T.StructField("study_type", T.StringType(), True),
            T.StructField("phases", T.ArrayType(T.StringType()), True),
            T.StructField("allocation", T.StringType(), True),
            T.StructField("start_date", T.StringType(), True),
            T.StructField("start_year", T.IntegerType(), True),
            T.StructField("completion_date", T.StringType(), True),
            T.StructField("enrollment", T.IntegerType(), True),
            T.StructField("conditions", T.ArrayType(T.StringType()), True),
            T.StructField("intervention_names", T.ArrayType(T.StringType()), True),
            T.StructField("primary_outcome_measures", T.ArrayType(T.StringType()), True),
            T.StructField("countries", T.ArrayType(T.StringType()), True),
            T.StructField("brief_summary", T.StringType(), True),
            T.StructField("detailed_description", T.StringType(), True),
            T.StructField("has_results", T.BooleanType(), True),
            T.StructField("url", T.StringType(), True),
            T.StructField("record_hash", T.StringType(), True),
            T.StructField("fetched_at", T.StringType(), True),
        ]
    )

    openalex_schema = T.StructType(
        [
            T.StructField("openalex_id", T.StringType(), False),
            T.StructField("doi", T.StringType(), True),
            T.StructField("pmid", T.StringType(), True),
            T.StructField("title", T.StringType(), True),
            T.StructField("publication_year", T.IntegerType(), True),
            T.StructField("work_type", T.StringType(), True),
            T.StructField("cited_by_count", T.IntegerType(), True),
            T.StructField("journal", T.StringType(), True),
            T.StructField("countries", T.ArrayType(T.StringType()), True),
            T.StructField("concepts", T.ArrayType(T.StringType()), True),
            T.StructField("abstract", T.StringType(), True),
            T.StructField("url", T.StringType(), True),
            T.StructField("record_hash", T.StringType(), True),
            T.StructField("fetched_at", T.StringType(), True),
        ]
    )

    pubmed_schema = T.StructType(
        [
            T.StructField("pmid", T.StringType(), False),
            T.StructField("doi", T.StringType(), True),
            T.StructField("title", T.StringType(), True),
            T.StructField("abstract", T.StringType(), True),
            T.StructField("publication_year", T.IntegerType(), True),
            T.StructField("journal", T.StringType(), True),
            T.StructField("publication_types", T.ArrayType(T.StringType()), True),
            T.StructField("mesh_terms", T.ArrayType(T.StringType()), True),
            T.StructField("affiliations", T.ArrayType(T.StringType()), True),
            T.StructField("country_hint", T.StringType(), True),
            T.StructField("journal_country", T.StringType(), True),
            T.StructField("url", T.StringType(), True),
            T.StructField("record_hash", T.StringType(), True),
            T.StructField("fetched_at", T.StringType(), True),
        ]
    )

    who_schema = T.StructType(
        [
            T.StructField("record_key", T.StringType(), False),
            T.StructField("iso3", T.StringType(), False),
            T.StructField("country_name", T.StringType(), True),
            T.StructField("who_region", T.StringType(), True),
            T.StructField("indicator_code", T.StringType(), False),
            T.StructField("indicator_name", T.StringType(), True),
            T.StructField("year", T.IntegerType(), True),
            T.StructField("value", T.DoubleType(), True),
            T.StructField("record_hash", T.StringType(), True),
            T.StructField("fetched_at", T.StringType(), True),
        ]
    )

    return {
        "clinical_trials": (get_raw_dir() / "clinicaltrials" / "studies.jsonl", clinical_trials_schema, "nct_id"),
        "openalex_works": (get_raw_dir() / "openalex" / "works.jsonl", openalex_schema, "openalex_id"),
        "pubmed_articles": (get_raw_dir() / "pubmed" / "articles.jsonl", pubmed_schema, "pmid"),
        "who_mental_health": (get_raw_dir() / "who_gho" / "indicators.jsonl", who_schema, "record_key"),
    }


def _ingest_single_table(
    spark,
    table_name: str,
    raw_file: Path,
    schema,
    merge_key: str,
) -> int:
    from pyspark.sql import functions as F

    if not raw_file.exists():
        logger.warning("Raw JSONL file missing for Bronze table %s: %s (creating empty table)", table_name, raw_file)
        empty_df = (
            spark.createDataFrame([], schema=schema)
            .withColumn("ingested_at", F.current_timestamp())
        )
        return upsert_delta(spark, empty_df, bronze_path(table_name), merge_key=merge_key)

    df = spark.read.schema(schema).json(str(raw_file))
    df = df.filter(F.col(merge_key).isNotNull())
    df = df.withColumn(
        "record_hash",
        F.coalesce(F.col("record_hash"), F.sha2(F.to_json(F.struct(*df.columns)), 256)),
    ).withColumn("ingested_at", F.current_timestamp())

    return upsert_delta(spark, df, bronze_path(table_name), merge_key=merge_key)


def run_bronze_ingest() -> dict[str, int]:
    """Load all 4 raw API JSONL datasets into idempotent Bronze Delta Lake tables."""
    spark = build_spark_session("BPD-Bronze-Delta-Ingest")
    counts: dict[str, int] = {}
    try:
        for table_name, (raw_file, schema, merge_key) in _build_schemas().items():
            counts[table_name] = _ingest_single_table(
                spark=spark,
                table_name=table_name,
                raw_file=raw_file,
                schema=schema,
                merge_key=merge_key,
            )
    finally:
        spark.stop()
    logger.info("Bronze Delta ingestion complete: %s", counts)
    return counts


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run_bronze_ingest()


if __name__ == "__main__":
    main()
