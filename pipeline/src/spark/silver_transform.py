"""Silver layer: deduplicate, normalize clinical taxonomy, filter high-evidence studies, and pivot WHO data."""

from __future__ import annotations

import logging
import re
from typing import Any

from config import load_clinical_taxonomy, resolve_country
from extraction.ollama_extractor import (
    classify_study_design,
    normalize_outcome_domain,
    normalize_therapy,
)
from ingestion.common import compute_content_hash
from spark.session import bronze_path, build_spark_session, overwrite_delta, silver_path

logger = logging.getLogger(__name__)

_REMISSION_RE = re.compile(
    r"\b(remission|recovery|recovered|no longer met criteria|long[- ]term outcome|sustained improvement)\b",
    re.IGNORECASE,
)


def _normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    cleaned = re.sub(r"^https?://(dx\.)?doi\.org/", "", str(doi).strip(), flags=re.IGNORECASE)
    return cleaned.lower() or None


def _resolve_primary_country(candidates: list[str] | None) -> tuple[str | None, str | None, list[str]]:
    """Resolve list of raw country strings/codes into primary (iso3, name_en) and unique iso3 list."""
    iso3_list: list[str] = []
    primary_iso3: str | None = None
    primary_name: str | None = None
    for raw in candidates or []:
        info = resolve_country(raw)
        if info:
            if primary_iso3 is None:
                primary_iso3 = info.iso3
                primary_name = info.name_en
            if info.iso3 not in iso3_list:
                iso3_list.append(info.iso3)
    return primary_iso3, primary_name, iso3_list


def unify_and_normalize_records(
    pubmed_rows: list[dict[str, Any]],
    openalex_rows: list[dict[str, Any]],
    clinicaltrials_rows: list[dict[str, Any]],
    taxonomy: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Pure transformation unifying PubMed + OpenAlex + ClinicalTrials into Silver datasets.

    Shared by both the PySpark Silver job and unit tests / local compatibility runner to
    guarantee identical deduplication, taxonomy normalization, and abstract hashing.
    """
    # Index OpenAlex citations & countries by PMID and DOI so PubMed records inherit them
    oa_by_pmid: dict[str, dict[str, Any]] = {}
    oa_by_doi: dict[str, dict[str, Any]] = {}
    for row in openalex_rows:
        pmid = str(row.get("pmid") or "").strip()
        doi = _normalize_doi(row.get("doi"))
        if pmid:
            oa_by_pmid[pmid] = row
        if doi:
            oa_by_doi[doi] = row

    unified: list[dict[str, Any]] = []
    seen_pmids: set[str] = set()
    seen_dois: set[str] = set()

    # 1. PubMed articles (highest fidelity structured abstracts & MeSH)
    for row in pubmed_rows:
        pmid = str(row.get("pmid") or "").strip()
        if not pmid or pmid in seen_pmids:
            continue
        doi = _normalize_doi(row.get("doi"))
        seen_pmids.add(pmid)
        if doi:
            seen_dois.add(doi)

        oa_match = oa_by_pmid.get(pmid) or (oa_by_doi.get(doi) if doi else None)
        country_candidates: list[str] = []
        if oa_match and oa_match.get("countries"):
            country_candidates.extend(oa_match["countries"])
        for aff in row.get("affiliations") or []:
            if aff:
                country_candidates.append(str(aff))
        if row.get("country_hint") and str(row["country_hint"]) not in country_candidates:
            country_candidates.append(str(row["country_hint"]))
        # Intentionally do NOT fall back to journal_country (publisher HQ skews country counts)

        primary_iso3, primary_name, iso3_list = _resolve_primary_country(country_candidates)
        title = str(row.get("title") or "").strip()
        abstract = str(row.get("abstract") or "").strip()
        mesh_str = " ".join(row.get("mesh_terms") or [])
        full_text = f"{title} {mesh_str} {abstract}"

        study_design = classify_study_design(
            text=f"{title} {abstract}",
            taxonomy=taxonomy,
            publication_types=row.get("publication_types") or [],
        )
        therapy_id = normalize_therapy(full_text, taxonomy=taxonomy, priority_text=title)
        outcome_domain = normalize_outcome_domain(full_text, taxonomy=taxonomy, priority_text=title)
        study_id = f"PMID:{pmid}"

        unified.append(
            {
                "study_id": study_id,
                "source": "pubmed",
                "title": title,
                "abstract": abstract,
                "abstract_hash": compute_content_hash(f"{study_id}::{abstract}") if abstract else "",
                "year": row.get("publication_year"),
                "country": primary_name,
                "country_iso3": primary_iso3,
                "countries_iso3": iso3_list,
                "study_design": study_design,
                "is_high_evidence": bool(study_design is not None and len(abstract) >= 80),
                "therapy_id": therapy_id,
                "outcome_domain": outcome_domain,
                "mentions_remission_recovery": bool(_REMISSION_RE.search(full_text)),
                "cited_by_count": int((oa_match or {}).get("cited_by_count") or 0),
                "enrollment": None,
                "overall_status": None,
                "intervention_names": [],
                "doi": doi,
                "url": str(row.get("url") or f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"),
            }
        )

    # 2. OpenAlex works not already represented via PubMed
    for row in openalex_rows:
        oa_id = str(row.get("openalex_id") or "").strip()
        if not oa_id:
            continue
        pmid = str(row.get("pmid") or "").strip()
        doi = _normalize_doi(row.get("doi"))
        if (pmid and pmid in seen_pmids) or (doi and doi in seen_dois):
            continue
        if pmid:
            seen_pmids.add(pmid)
        if doi:
            seen_dois.add(doi)

        primary_iso3, primary_name, iso3_list = _resolve_primary_country(row.get("countries") or [])
        title = str(row.get("title") or "").strip()
        abstract = str(row.get("abstract") or "").strip()
        concepts_str = " ".join(row.get("concepts") or [])
        full_text = f"{title} {concepts_str} {abstract}"

        study_design = classify_study_design(
            text=f"{title} {abstract}",
            taxonomy=taxonomy,
            publication_types=[str(row.get("work_type") or "")],
        )
        therapy_id = normalize_therapy(full_text, taxonomy=taxonomy, priority_text=title)
        outcome_domain = normalize_outcome_domain(full_text, taxonomy=taxonomy, priority_text=title)
        study_id = f"OPENALEX:{oa_id}"

        unified.append(
            {
                "study_id": study_id,
                "source": "openalex",
                "title": title,
                "abstract": abstract,
                "abstract_hash": compute_content_hash(f"{study_id}::{abstract}") if abstract else "",
                "year": row.get("publication_year"),
                "country": primary_name,
                "country_iso3": primary_iso3,
                "countries_iso3": iso3_list,
                "study_design": study_design,
                "is_high_evidence": bool(study_design is not None and len(abstract) >= 80),
                "therapy_id": therapy_id,
                "outcome_domain": outcome_domain,
                "mentions_remission_recovery": bool(_REMISSION_RE.search(full_text)),
                "cited_by_count": int(row.get("cited_by_count") or 0),
                "enrollment": None,
                "overall_status": None,
                "intervention_names": [],
                "doi": doi,
                "url": str(row.get("url") or f"https://openalex.org/{oa_id}"),
            }
        )

    # 3. ClinicalTrials.gov registry trials
    for row in clinicaltrials_rows:
        nct_id = str(row.get("nct_id") or "").strip()
        if not nct_id:
            continue
        primary_iso3, primary_name, iso3_list = _resolve_primary_country(row.get("countries") or [])
        title = str(row.get("title") or "").strip()
        summary = str(row.get("brief_summary") or "").strip()
        interventions = [str(i) for i in (row.get("intervention_names") or []) if i]
        outcomes = " ".join(str(o) for o in (row.get("primary_outcome_measures") or []) if o)
        priority_text = f"{title} {' '.join(interventions)}".strip()
        full_text = f"{priority_text} {outcomes} {summary}".strip()

        study_design = classify_study_design(
            text=full_text,
            taxonomy=taxonomy,
            clinicaltrial_study_type=row.get("study_type"),
            clinicaltrial_allocation=row.get("allocation"),
        )
        therapy_id = normalize_therapy(full_text, taxonomy=taxonomy, priority_text=priority_text)
        outcome_domain = normalize_outcome_domain(full_text, taxonomy=taxonomy, priority_text=f"{title} {outcomes}")

        unified.append(
            {
                "study_id": nct_id,
                "source": "clinicaltrials",
                "title": title,
                "abstract": summary,
                "abstract_hash": compute_content_hash(f"{nct_id}::{summary}") if summary else "",
                "year": row.get("start_year"),
                "country": primary_name,
                "country_iso3": primary_iso3,
                "countries_iso3": iso3_list,
                "study_design": study_design,
                # Only ClinicalTrials with posted results enter efficacy outcome extraction;
                # prospective/recruiting protocols remain tracked in publications_all & global landscape.
                "is_high_evidence": bool(
                    study_design is not None
                    and len(summary) >= 80
                    and bool(row.get("has_results"))
                ),
                "therapy_id": therapy_id,
                "outcome_domain": outcome_domain,
                "mentions_remission_recovery": bool(_REMISSION_RE.search(full_text)),
                "cited_by_count": 0,
                "enrollment": row.get("enrollment"),
                "overall_status": row.get("overall_status"),
                "intervention_names": interventions,
                "doi": None,
                "url": str(row.get("url") or f"https://clinicaltrials.gov/study/{nct_id}"),
            }
        )

    candidates = [r for r in unified if r["is_high_evidence"] and r["abstract_hash"]]
    # Order candidates by clinical priority: PubMed/OpenAlex Meta-Analysis & RCT first, then recent
    design_rank = {"Meta-Analysis": 0, "RCT": 1, "Longitudinal Cohort": 2, "Interventional Trial": 3}
    source_rank = {"pubmed": 0, "openalex": 1, "clinicaltrials": 2}
    candidates.sort(
        key=lambda r: (
            source_rank.get(r["source"], 9),
            design_rank.get(str(r["study_design"]), 9),
            -(r.get("year") or 0),
            -(r.get("cited_by_count") or 0),
            r["study_id"],
        )
    )
    return unified, candidates


def pivot_who_mental_health(who_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pivot WHO GHO workforce indicators (MH_6, MH_7, MH_8) into one clean row per ISO3 country."""
    by_iso3: dict[str, dict[str, Any]] = {}
    for row in who_rows:
        iso3 = str(row.get("iso3") or "").strip().upper()
        if len(iso3) != 3:
            continue
        entry = by_iso3.setdefault(
            iso3,
            {
                "iso3": iso3,
                "country_name": str(row.get("country_name") or iso3),
                "who_region": str(row.get("who_region") or "Other"),
                "psychiatrists_per_100k": None,
                "psychologists_per_100k": None,
                "nurses_per_100k": None,
                "who_data_year": None,
            },
        )
        code = str(row.get("indicator_code") or "").upper()
        val = row.get("value")
        year = row.get("year")
        if val is not None:
            if code == "MH_6":
                entry["psychiatrists_per_100k"] = round(float(val), 2)
            elif code == "MH_8":
                entry["psychologists_per_100k"] = round(float(val), 2)
            elif code == "MH_7":
                entry["nurses_per_100k"] = round(float(val), 2)
        if year is not None:
            y_int = int(year)
            if entry["who_data_year"] is None or y_int > entry["who_data_year"]:
                entry["who_data_year"] = y_int

    result: list[dict[str, Any]] = []
    for entry in sorted(by_iso3.values(), key=lambda x: x["iso3"]):
        parts = [
            v
            for v in (
                entry["psychiatrists_per_100k"],
                entry["psychologists_per_100k"],
                entry["nurses_per_100k"],
            )
            if v is not None
        ]
        entry["mental_health_workforce_per_100k"] = round(sum(parts), 2) if parts else None
        result.append(entry)
    return result


def run_silver_transform() -> dict[str, int]:
    """Execute PySpark Silver transformations reading Bronze Delta and writing Silver Delta."""
    from pyspark.sql import functions as F
    from pyspark.sql import types as T

    taxonomy = load_clinical_taxonomy()
    spark = build_spark_session("BPD-Silver-Transform")
    try:
        pubmed_df = spark.read.format("delta").load(str(bronze_path("pubmed_articles")))
        openalex_df = spark.read.format("delta").load(str(bronze_path("openalex_works")))
        ct_df = spark.read.format("delta").load(str(bronze_path("clinical_trials")))
        who_df = spark.read.format("delta").load(str(bronze_path("who_mental_health")))

        pubmed_rows = [r.asDict(recursive=True) for r in pubmed_df.collect()]
        openalex_rows = [r.asDict(recursive=True) for r in openalex_df.collect()]
        ct_rows = [r.asDict(recursive=True) for r in ct_df.collect()]

        unified, candidates = unify_and_normalize_records(
            pubmed_rows=pubmed_rows,
            openalex_rows=openalex_rows,
            clinicaltrials_rows=ct_rows,
            taxonomy=taxonomy,
        )

        pub_schema = T.StructType(
            [
                T.StructField("study_id", T.StringType(), False),
                T.StructField("source", T.StringType(), False),
                T.StructField("title", T.StringType(), False),
                T.StructField("abstract", T.StringType(), False),
                T.StructField("abstract_hash", T.StringType(), False),
                T.StructField("year", T.IntegerType(), True),
                T.StructField("country", T.StringType(), True),
                T.StructField("country_iso3", T.StringType(), True),
                T.StructField("countries_iso3", T.ArrayType(T.StringType()), True),
                T.StructField("study_design", T.StringType(), True),
                T.StructField("is_high_evidence", T.BooleanType(), False),
                T.StructField("therapy_id", T.StringType(), False),
                T.StructField("outcome_domain", T.StringType(), False),
                T.StructField("mentions_remission_recovery", T.BooleanType(), False),
                T.StructField("cited_by_count", T.IntegerType(), False),
                T.StructField("enrollment", T.IntegerType(), True),
                T.StructField("overall_status", T.StringType(), True),
                T.StructField("intervention_names", T.ArrayType(T.StringType()), True),
                T.StructField("doi", T.StringType(), True),
                T.StructField("url", T.StringType(), False),
            ]
        )

        publications_df = spark.createDataFrame(unified, schema=pub_schema).withColumn(
            "transformed_at", F.current_timestamp()
        )
        candidates_df = spark.createDataFrame(candidates, schema=pub_schema).withColumn(
            "transformed_at", F.current_timestamp()
        )

        # Idiomatic PySpark pivot for WHO mental health workforce per ISO3 country
        who_pivoted_df = (
            who_df.groupBy("iso3")
            .agg(
                F.first("country_name", ignorenulls=True).alias("country_name"),
                F.first("who_region", ignorenulls=True).alias("who_region"),
                F.round(
                    F.max(F.when(F.col("indicator_code") == "MH_6", F.col("value"))), 2
                ).alias("psychiatrists_per_100k"),
                F.round(
                    F.max(F.when(F.col("indicator_code") == "MH_8", F.col("value"))), 2
                ).alias("psychologists_per_100k"),
                F.round(
                    F.max(F.when(F.col("indicator_code") == "MH_7", F.col("value"))), 2
                ).alias("nurses_per_100k"),
                F.max("year").alias("who_data_year"),
            )
            .withColumn(
                "mental_health_workforce_per_100k",
                F.when(
                    F.col("psychiatrists_per_100k").isNotNull()
                    | F.col("psychologists_per_100k").isNotNull()
                    | F.col("nurses_per_100k").isNotNull(),
                    F.round(
                        F.coalesce(F.col("psychiatrists_per_100k"), F.lit(0.0))
                        + F.coalesce(F.col("psychologists_per_100k"), F.lit(0.0))
                        + F.coalesce(F.col("nurses_per_100k"), F.lit(0.0)),
                        2,
                    ),
                ),
            )
            .withColumn("transformed_at", F.current_timestamp())
        )

        n_pub = overwrite_delta(publications_df, silver_path("publications_all"))
        n_cand = overwrite_delta(candidates_df, silver_path("clinical_evidence_candidates"))
        n_who = overwrite_delta(who_pivoted_df, silver_path("who_mental_health_access"))

        stats = {
            "publications_all": n_pub,
            "clinical_evidence_candidates": n_cand,
            "who_mental_health_access": n_who,
        }
        logger.info("Silver Delta transform complete: %s", stats)
        return stats
    finally:
        spark.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run_silver_transform()


if __name__ == "__main__":
    main()
