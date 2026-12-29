"""ClinicalTrials.gov API v2 ingestion for Borderline Personality Disorder studies."""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path
from typing import Any

from config import get_raw_dir
from ingestion.common import PoliteHttpClient, compute_content_hash, utc_now_iso, write_jsonl

logger = logging.getLogger(__name__)

CLINICALTRIALS_API_URL = "https://clinicaltrials.gov/api/v2/studies"


def _extract_year(date_str: str | None) -> int | None:
    if not date_str:
        return None
    match = re.search(r"\b(19\d{2}|20\d{2})\b", str(date_str))
    return int(match.group(1)) if match else None


def parse_study(raw_study: dict[str, Any], fetched_at: str | None = None) -> dict[str, Any] | None:
    """Parse a raw ClinicalTrials.gov v2 study payload into a normalized raw record."""
    protocol = raw_study.get("protocolSection") or {}
    ident = protocol.get("identificationModule") or {}
    nct_id = ident.get("nctId")
    if not nct_id:
        return None

    status_mod = protocol.get("statusModule") or {}
    design_mod = protocol.get("designModule") or {}
    design_info = design_mod.get("designInfo") or {}
    enrollment_info = design_mod.get("enrollmentInfo") or {}
    desc_mod = protocol.get("descriptionModule") or {}
    cond_mod = protocol.get("conditionsModule") or {}
    arms_mod = protocol.get("armsInterventionsModule") or {}
    outcomes_mod = protocol.get("outcomesModule") or {}
    locations_mod = protocol.get("contactsLocationsModule") or {}

    interventions_raw = arms_mod.get("interventions") or []
    interventions = [
        {
            "type": item.get("type") or "",
            "name": item.get("name") or "",
            "description": item.get("description") or "",
        }
        for item in interventions_raw
        if isinstance(item, dict) and item.get("name")
    ]
    intervention_names = [i["name"] for i in interventions]

    primary_outcomes_raw = outcomes_mod.get("primaryOutcomes") or []
    primary_outcomes = [
        {
            "measure": item.get("measure") or "",
            "time_frame": item.get("timeFrame") or "",
            "description": item.get("description") or "",
        }
        for item in primary_outcomes_raw
        if isinstance(item, dict) and item.get("measure")
    ]
    primary_outcome_measures = [o["measure"] for o in primary_outcomes]

    locations = locations_mod.get("locations") or []
    countries = sorted(
        {
            str(loc.get("country")).strip()
            for loc in locations
            if isinstance(loc, dict) and loc.get("country")
        }
    )

    start_date = (status_mod.get("startDateStruct") or {}).get("date")
    completion_date = (status_mod.get("completionDateStruct") or {}).get("date")
    enrollment_raw = enrollment_info.get("count")
    enrollment: int | None = None
    if enrollment_raw is not None:
        try:
            val = int(enrollment_raw)
            if val >= 0:
                enrollment = val
        except (TypeError, ValueError):
            enrollment = None

    title = (ident.get("briefTitle") or ident.get("officialTitle") or "").strip()
    official_title = (ident.get("officialTitle") or "").strip()
    brief_summary = (desc_mod.get("briefSummary") or "").strip()
    detailed_description = (desc_mod.get("detailedDescription") or "").strip()

    stable_record: dict[str, Any] = {
        "nct_id": str(nct_id).strip(),
        "title": title,
        "official_title": official_title,
        "overall_status": (status_mod.get("overallStatus") or "UNKNOWN").strip(),
        "study_type": (design_mod.get("studyType") or "UNKNOWN").strip(),
        "phases": [str(p) for p in (design_mod.get("phases") or []) if p],
        "allocation": (design_info.get("allocation") or "").strip() or None,
        "start_date": start_date,
        "start_year": _extract_year(start_date),
        "completion_date": completion_date,
        "enrollment": enrollment,
        "conditions": [str(c) for c in (cond_mod.get("conditions") or []) if c],
        "intervention_names": intervention_names,
        "primary_outcome_measures": primary_outcome_measures,
        "countries": countries,
        "brief_summary": brief_summary,
        "detailed_description": detailed_description,
        "has_results": bool(raw_study.get("hasResults", False)),
        "url": f"https://clinicaltrials.gov/study/{str(nct_id).strip()}",
    }
    stable_record["record_hash"] = compute_content_hash(stable_record)
    stable_record["fetched_at"] = fetched_at or utc_now_iso()
    return stable_record


def ingest_clinicaltrials(
    max_studies: int = 1000,
    page_size: int = 100,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Fetch Borderline Personality Disorder studies from ClinicalTrials.gov API v2."""
    target_dir = output_dir or (get_raw_dir() / "clinicaltrials")
    output_path = target_dir / "studies.jsonl"
    fetched_at = utc_now_iso()

    studies_by_id: dict[str, dict[str, Any]] = {}
    next_token: str | None = None
    pages_fetched = 0

    with PoliteHttpClient(min_interval_seconds=0.35, timeout_seconds=35.0) as client:
        while len(studies_by_id) < max_studies:
            params: dict[str, Any] = {
                "query.cond": "Borderline Personality Disorder",
                "pageSize": min(page_size, max_studies - len(studies_by_id)),
                "format": "json",
            }
            if next_token:
                params["pageToken"] = next_token

            logger.info(
                "Fetching ClinicalTrials.gov page %d (collected=%d)",
                pages_fetched + 1,
                len(studies_by_id),
            )
            payload = client.get_json(CLINICALTRIALS_API_URL, params=params)
            raw_studies = payload.get("studies") or []
            if not raw_studies:
                break

            for raw_study in raw_studies:
                parsed = parse_study(raw_study, fetched_at=fetched_at)
                if parsed:
                    studies_by_id[parsed["nct_id"]] = parsed

            pages_fetched += 1
            next_token = payload.get("nextPageToken")
            if not next_token:
                break

    ordered = sorted(studies_by_id.values(), key=lambda r: r["nct_id"])
    return write_jsonl(
        records=ordered,
        output_path=output_path,
        source_id="clinicaltrials",
        source_name="ClinicalTrials.gov API v2",
        source_url="https://clinicaltrials.gov",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingest BPD clinical trials from ClinicalTrials.gov")
    parser.add_argument("--max-studies", type=int, default=1000)
    args = parser.parse_args()
    manifest = ingest_clinicaltrials(max_studies=args.max_studies)
    logger.info("ClinicalTrials ingestion finished: %s", manifest)


if __name__ == "__main__":
    main()
