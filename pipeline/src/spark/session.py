"""SparkSession factory configured for local Delta Lake Medallion storage."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from config import get_bronze_dir, get_gold_dir, get_silver_dir

logger = logging.getLogger(__name__)


def bronze_path(table_name: str) -> Path:
    return get_bronze_dir() / table_name


def silver_path(table_name: str) -> Path:
    return get_silver_dir() / table_name


def gold_path(table_name: str) -> Path:
    return get_gold_dir() / table_name


def build_spark_session(app_name: str = "BPD-Global-Evidence-Lakehouse") -> Any:
    """Create a local SparkSession enabled with Delta Lake extensions and catalog."""
    from delta import configure_spark_with_delta_pip
    from pyspark.sql import SparkSession

    driver_memory = os.environ.get("SPARK_DRIVER_MEMORY", "2g")
    shuffle_partitions = os.environ.get("SPARK_SHUFFLE_PARTITIONS", "8")

    builder = (
        SparkSession.builder.appName(app_name)
        .master(os.environ.get("SPARK_MASTER", "local[*]"))
        .config("spark.driver.memory", driver_memory)
        .config("spark.sql.shuffle.partitions", shuffle_partitions)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .config("spark.databricks.delta.schema.autoMerge.enabled", "true")
        .config("spark.ui.enabled", "false")
    )

    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel(os.environ.get("SPARK_LOG_LEVEL", "WARN"))
    logger.info("Initialized SparkSession '%s' with Delta Lake catalog", app_name)
    return spark


def delta_table_exists(spark: Any, path: Path) -> bool:
    """Return True if a valid Delta Lake table exists at ``path``."""
    from delta.tables import DeltaTable

    if not path.exists():
        return False
    return bool(DeltaTable.isDeltaTable(spark, str(path)))


def upsert_delta(spark: Any, df: Any, target_path: Path, merge_key: str) -> int:
    """Idempotently MERGE a DataFrame into a Delta Lake table on ``merge_key``."""
    from delta.tables import DeltaTable

    target_path.parent.mkdir(parents=True, exist_ok=True)
    dedup_df = df.dropDuplicates([merge_key]).persist()
    try:
        row_count = dedup_df.count()
        if delta_table_exists(spark, target_path):
            delta_tbl = DeltaTable.forPath(spark, str(target_path))
            (
                delta_tbl.alias("target")
                .merge(dedup_df.alias("source"), f"target.{merge_key} = source.{merge_key}")
                .whenMatchedUpdateAll()
                .whenNotMatchedInsertAll()
                .execute()
            )
            logger.info(
                "Merged %d rows into Delta table %s (key=%s)", row_count, target_path, merge_key
            )
        else:
            dedup_df.write.format("delta").mode("overwrite").save(str(target_path))
            logger.info("Created Delta table %s with %d rows", target_path, row_count)
        return row_count
    finally:
        dedup_df.unpersist()


def overwrite_delta(
    df: Any,
    target_path: Path,
    partition_by: list[str] | None = None,
) -> int:
    """Atomically overwrite a Delta Lake table with schema evolution enabled."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    cached_df = df.persist()
    try:
        row_count = cached_df.count()
        writer = (
            cached_df.write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
        )
        if partition_by:
            writer = writer.partitionBy(*partition_by)
        writer.save(str(target_path))
        logger.info("Overwrote Delta table %s with %d rows", target_path, row_count)
        return row_count
    finally:
        cached_df.unpersist()
