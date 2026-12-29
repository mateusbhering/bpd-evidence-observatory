"""OpenAlex API ingestion for global Borderline Personality Disorder literature."""

from __future__ import annotations

import argparse
import logging
import os
import re
from pathlib import Path
from typing import Any

from config import get_raw_dir
from ingestion.common import PoliteHttpClient, compute_content_hash, utc_now_iso, write_jsonl

logger = logging.getLogger(__name__)

OPENALEX_WORKS_URL = "https://api.openalex.org/works"


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    """Reconstruct plain-text abstract from an OpenAlex ``abstract_inverted_index``."""
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""
    positioned_words: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and pos >= 0:
                positioned_words.append((pos, str(word)))
    if not positioned_words:
        return ""
    positioned_words.sort(key=lambda item: item[0])
    text = " ".join(word for _, word in positioned_words)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    cleaned = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip(), flags=re.IGNORECASE)
    return cleaned.lower() or None


def _normalize_pmid(pmid: str | None) -> str | None:
    if not pmid:
        return None
    match = re.search(r"(\d+)$", str(pmid).strip().rstrip("/"))
    return match.group(1) if match else None


def parse_work(raw_work: dict[str, Any], fetched_at: str | None = None) -> dict[str, Any] | None:
    """Parse a raw OpenAlex work JSON object into a normalized raw record."""
    full_id = raw_work.get("id")
    if not full_id:
        return None
    openalex_id = str(full_id).rstrip("/").split("/")[-1]

    ids = raw_work.get("ids") or {}
    doi = _normalize_doi(raw_work.get("doi") or ids.get("doi"))
    pmid = _normalize_pmid(ids.get("pmid"))

    title = (raw_work.get("display_name") or raw_work.get("title") or "").strip()
    if not title:
        return None

    pub_year = raw_work.get("publication_year")
    try:
        publication_year = int(pub_year) if pub_year is not None else None
    except (TypeError, ValueError):
        publication_year = None

    cited_by = raw_work.get("cited_by_count")
    try:
        cited_by_count = int(cited_by) if cited_by is not None else 0
    except (TypeError, ValueError):
        cited_by_count = 0

    countries_set: set[str] = set()
    for authorship in raw_work.get("authorships") or []:
        if not isinstance(authorship, dict):
            continue
        for code in authorship.get("countries") or []:
            if code:
                countries_set.add(str(code).strip().upper())
        for inst in authorship.get("institutions") or []:
            if isinstance(inst, dict) and inst.get("country_code"):
                countries_set.add(str(inst["country_code"]).strip().upper())

    concepts: list[str] = []
    for concept in (raw_work.get("concepts") or [])[:10]:
        if isinstance(concept, dict) and concept.get("display_name"):
            concepts.append(str(concept["display_name"]))
    for topic in (raw_work.get("topics") or [])[:6]:
        if isinstance(topic, dict) and topic.get("display_name"):
            name = str(topic["display_name"])
            if name not in concepts:
                concepts.append(name)

    primary_loc = raw_work.get("primary_location") or {}
    source_info = primary_loc.get("source") or {}
    journal = (source_info.get("display_name") or "").strip() or None

    abstract = reconstruct_abstract(raw_work.get("abstract_inverted_index"))
    url = f"https://doi.org/{doi}" if doi else str(full_id)

    stable_record: dict[str, Any] = {
        "openalex_id": openalex_id,
        "doi": doi,
        "pmid": pmid,
        "title": title,
        "publication_year": publication_year,
        "work_type": (raw_work.get("type") or "article").strip(),
        "cited_by_count": cited_by_count,
        "journal": journal,
        "countries": sorted(countries_set),
        "concepts": concepts,
        "abstract": abstract,
        "url": url,
    }
    stable_record["record_hash"] = compute_content_hash(stable_record)
    stable_record["fetched_at"] = fetched_at or utc_now_iso()
    return stable_record


def _fetch_paged_query(
    client: PoliteHttpClient,
    params_base: dict[str, Any],
    limit: int,
    fetched_at: str,
    works_by_id: dict[str, dict[str, Any]],
) -> None:
    page = 1
    fetched_this_query = 0
    while fetched_this_query < limit:
        per_page = min(100, limit - fetched_this_query)
        params = dict(params_base)
        params["page"] = page
        params["per-page"] = per_page
        payload = client.get_json(OPENALEX_WORKS_URL, params=params)
        results = payload.get("results") or []
        if not results:
            break
        for raw_work in results:
            parsed = parse_work(raw_work, fetched_at=fetched_at)
            if parsed:
                works_by_id[parsed["openalex_id"]] = parsed
        fetched_this_query += len(results)
        if len(results) < per_page:
            break
        page += 1


def ingest_openalex(
    max_works: int = 1200,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Fetch BPD treatment, remission, recovery, RCT, and meta-analysis works from OpenAlex."""
    target_dir = output_dir or (get_raw_dir() / "openalex")
    output_path = target_dir / "works.jsonl"
    fetched_at = utc_now_iso()
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip() or None

    works_by_id: dict[str, dict[str, Any]] = {}
    select_fields = (
        "id,doi,ids,display_name,title,publication_year,type,cited_by_count,"
        "primary_location,authorships,concepts,topics,abstract_inverted_index"
    )

    # Split budget between high-impact clinical studies and recent publications (2018+)
    impact_limit = int(max_works * 0.55)
    recent_limit = max_works - impact_limit

    extra_params: dict[str, Any] = {}
    if api_key:
        extra_params["api_key"] = api_key

    with PoliteHttpClient(min_interval_seconds=0.25, timeout_seconds=35.0) as client:
        logger.info("Fetching high-impact BPD works from OpenAlex (limit=%d)", impact_limit)
        _fetch_paged_query(
            client=client,
            params_base={
                "filter": (
                    'title_and_abstract.search:"borderline personality disorder",'
                    "has_abstract:true,type:article|review,publication_year:>1994"
                ),
                "sort": "cited_by_count:desc",
                "select": select_fields,
                **extra_params,
            },
            limit=impact_limit,
            fetched_at=fetched_at,
            works_by_id=works_by_id,
        )

        logger.info("Fetching recent BPD clinical evidence from OpenAlex (limit=%d)", recent_limit)
        _fetch_paged_query(
            client=client,
            params_base={
                "filter": (
                    'title_and_abstract.search:"borderline personality disorder",'
                    "has_abstract:true,type:article|review,publication_year:>2017"
                ),
                "sort": "publication_year:desc",
                "select": select_fields,
                **extra_params,
            },
            limit=recent_limit,
            fetched_at=fetched_at,
            works_by_id=works_by_id,
        )

    ordered = sorted(
        works_by_id.values(),
        key=lambda r: (-(r.get("publication_year") or 0), -(r.get("cited_by_count") or 0), r["openalex_id"]),
    )
    return write_jsonl(
        records=ordered,
        output_path=output_path,
        source_id="openalex",
        source_name="OpenAlex Scientific Works API",
        source_url="https://openalex.org",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingest BPD research works from OpenAlex API")
    parser.add_argument("--max-works", type=int, default=1200)
    args = parser.parse_args()
    manifest = ingest_openalex(max_works=args.max_works)
    logger.info("OpenAlex ingestion finished: %s", manifest)


if __name__ == "__main__":
    main()
