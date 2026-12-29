"""WHO Global Health Observatory (GHO) OData API ingestion for mental health workforce."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any

from config import get_raw_dir, map_who_region
from ingestion.common import PoliteHttpClient, compute_content_hash, utc_now_iso, write_jsonl

logger = logging.getLogger(__name__)

WHO_GHO_BASE_URL = "https://ghoapi.azureedge.net/api"

WHO_INDICATORS: dict[str, str] = {
    "MH_6": "psychiatrists_per_100k",
    "MH_7": "nurses_per_100k",
    "MH_8": "psychologists_per_100k",
}


def parse_country_dimension(payload: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Map ISO3 country codes to official WHO country name and region."""
    countries: dict[str, dict[str, str]] = {}
    for row in payload.get("value") or []:
        if not isinstance(row, dict):
            continue
        code = str(row.get("Code") or "").strip().upper()
        title = str(row.get("Title") or "").strip()
        if not code or len(code) != 3:
            continue
        region = map_who_region(row.get("ParentTitle") or row.get("ParentCode"))
        countries[code] = {
            "iso3": code,
            "country_name": title or code,
            "who_region": region,
        }
    return countries


def select_latest_indicator_values(
    indicator_code: str,
    indicator_name: str,
    rows: list[dict[str, Any]],
    country_dim: dict[str, dict[str, str]],
    fetched_at: str | None = None,
) -> list[dict[str, Any]]:
    """Select the most recent valid country-level observation per ISO3 code."""
    latest_by_iso3: dict[str, tuple[int, float]] = {}

    for row in rows:
        if not isinstance(row, dict):
            continue
        spatial_type = str(row.get("SpatialDimType") or "").upper()
        if spatial_type and spatial_type != "COUNTRY":
            continue
        iso3 = str(row.get("SpatialDim") or "").strip().upper()
        if len(iso3) != 3:
            continue

        numeric_raw = row.get("NumericValue")
        if numeric_raw is None:
            continue
        try:
            numeric_val = float(numeric_raw)
        except (TypeError, ValueError):
            continue
        if numeric_val < 0:
            continue

        year_raw = row.get("TimeDim")
        try:
            year = int(str(year_raw).strip()[:4])
        except (TypeError, ValueError):
            continue

        prev = latest_by_iso3.get(iso3)
        if prev is None or year > prev[0]:
            latest_by_iso3[iso3] = (year, numeric_val)

    ts = fetched_at or utc_now_iso()
    records: list[dict[str, Any]] = []
    for iso3, (year, value) in sorted(latest_by_iso3.items()):
        meta = country_dim.get(iso3, {})
        stable_record: dict[str, Any] = {
            "record_key": f"{iso3}:{indicator_code}",
            "iso3": iso3,
            "country_name": meta.get("country_name") or iso3,
            "who_region": meta.get("who_region") or "Other",
            "indicator_code": indicator_code,
            "indicator_name": indicator_name,
            "year": year,
            "value": round(value, 3),
        }
        stable_record["record_hash"] = compute_content_hash(stable_record)
        stable_record["fetched_at"] = ts
        records.append(stable_record)

    return records


def ingest_who_gho(output_dir: Path | None = None) -> dict[str, Any]:
    """Fetch WHO GHO mental health workforce indicators (MH_6, MH_7, MH_8) per country."""
    target_dir = output_dir or (get_raw_dir() / "who_gho")
    output_path = target_dir / "indicators.jsonl"
    fetched_at = utc_now_iso()

    all_records: list[dict[str, Any]] = []

    with PoliteHttpClient(min_interval_seconds=0.3, timeout_seconds=40.0) as client:
        logger.info("Fetching WHO GHO COUNTRY dimension metadata")
        dim_payload = client.get_json(f"{WHO_GHO_BASE_URL}/DIMENSION/COUNTRY/DimensionValues")
        country_dim = parse_country_dimension(dim_payload)
        logger.info("Loaded %d WHO country dimension entries", len(country_dim))

        for code, metric_name in WHO_INDICATORS.items():
            logger.info("Fetching WHO GHO indicator %s (%s)", code, metric_name)
            payload = client.get_json(f"{WHO_GHO_BASE_URL}/{code}")
            rows = payload.get("value") or []
            selected = select_latest_indicator_values(
                indicator_code=code,
                indicator_name=metric_name,
                rows=rows,
                country_dim=country_dim,
                fetched_at=fetched_at,
            )
            logger.info("Selected %d latest country rows for %s", len(selected), code)
            all_records.extend(selected)

    return write_jsonl(
        records=all_records,
        output_path=output_path,
        source_id="who_gho",
        source_name="WHO Global Health Observatory (GHO)",
        source_url="https://www.who.int/data/gho",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingest mental health workforce metrics from WHO GHO")
    parser.parse_args()
    manifest = ingest_who_gho()
    logger.info("WHO GHO ingestion finished: %s", manifest)


if __name__ == "__main__":
    main()
