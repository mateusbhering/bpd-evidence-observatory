"""Gold layer: PySpark aggregations into Gold Delta tables & Data-Contract JSON exports."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
from typing import Any

from config import (
    PIPELINE_VERSION,
    get_raw_dir,
    get_web_data_dir,
    load_clinical_taxonomy,
    load_longitudinal_benchmarks,
    resolve_country,
)
from ingestion.common import utc_now_iso
from spark.session import bronze_path, build_spark_session, gold_path, overwrite_delta, silver_path

logger = logging.getLogger(__name__)

STUDY_EXPLORER_LIMIT = 300
MIN_TIMELINE_YEAR = 2000


def _write_json_atomic(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    logger.info("Exported Gold JSON: %s", path)


def _load_source_manifests(raw_dir: Path | None = None) -> list[dict[str, Any]]:
    base = raw_dir or get_raw_dir()
    defaults = [
        ("clinicaltrials", "ClinicalTrials.gov API v2", "https://clinicaltrials.gov"),
        ("openalex", "OpenAlex Scientific Works API", "https://openalex.org"),
        ("pubmed", "NCBI PubMed E-utilities", "https://pubmed.ncbi.nlm.nih.gov"),
        ("who_gho", "WHO Global Health Observatory (GHO)", "https://www.who.int/data/gho"),
    ]
    sources: list[dict[str, Any]] = []
    for src_id, default_name, default_url in defaults:
        manifest_path = base / src_id / "_manifest.json"
        if manifest_path.exists():
            with manifest_path.open("r", encoding="utf-8") as fh:
                m = json.load(fh)
            sources.append(
                {
                    "id": str(m.get("id") or src_id),
                    "name": str(m.get("name") or default_name),
                    "url": str(m.get("url") or default_url),
                    "records_ingested": int(m.get("records_ingested") or 0),
                    "last_fetched": str(m.get("last_fetched") or utc_now_iso()),
                }
            )
        else:
            sources.append(
                {
                    "id": src_id,
                    "name": default_name,
                    "url": default_url,
                    "records_ingested": 0,
                    "last_fetched": utc_now_iso(),
                }
            )
    return sources


def _extract_longitudinal_kpi(benchmarks: dict[str, Any]) -> dict[str, Any]:
    """Derive ``overview_kpis.longitudinal_remission_benchmark`` dynamically from curated benchmarks."""
    traj = benchmarks.get("remission_trajectory") or []
    by_year = {int(item["years_followup"]): item for item in traj if "years_followup" in item}

    two_y = float(by_year[2]["remission_pct"]) if 2 in by_year else 34.5
    six_y = float(by_year[6]["remission_pct"]) if 6 in by_year else 68.6
    ten_y = float(by_year[10]["remission_pct"]) if 10 in by_year else 93.0

    # Prefer the verified 16-year MSAD landmark review DOI (10.1176/appi.ajp.2011.11101550)
    doi = "10.1176/appi.ajp.2011.11101550"
    for review in benchmarks.get("landmark_reviews") or []:
        if str(review.get("id") or "") == "msad-2012-ajp" and review.get("doi"):
            doi = str(review["doi"])
            break
    else:
        if 16 in by_year and by_year[16].get("doi"):
            doi = str(by_year[16]["doi"])

    return {
        "ten_year_remission_pct": ten_y,
        "two_year_remission_pct": two_y,
        "six_year_remission_pct": six_y,
        "source_label": "McLean Study of Adult Development (Zanarini et al., Am J Psychiatry)",
        "doi": doi,
    }


def build_gold_payloads(
    publications: list[dict[str, Any]],
    verified_outcomes: list[dict[str, Any]],
    clinical_trials: list[dict[str, Any]],
    who_access: list[dict[str, Any]],
    dq_metrics: dict[str, Any],
    taxonomy: dict[str, Any],
    benchmarks: dict[str, Any],
    sources_manifest: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Build all 7 Gold JSON payloads strictly complying with ``docs/DATA_CONTRACT.md``."""
    generated_at = utc_now_iso()

    # 1. metadata.json
    metadata_json: dict[str, Any] = {
        "generated_at": generated_at,
        "pipeline_version": PIPELINE_VERSION,
        "stack": {
            "orchestrator": "Apache Airflow",
            "compute": "PySpark + Delta Lake",
            "extractor": "Ollama (qwen2.5:7b) + Deterministic Clinical Parser",
        },
        "sources": sources_manifest,
        "quality_gate": {
            "total_candidates": int(dq_metrics.get("total_candidates", 0)),
            "extracted_records": int(dq_metrics.get("extracted_records", 0)),
            "quote_verified_count": int(dq_metrics.get("quote_verified_count", 0)),
            "quarantined_count": int(dq_metrics.get("quarantined_count", 0)),
            "pass_rate_pct": float(dq_metrics.get("pass_rate_pct", 0.0)),
            "extraction_methods": {
                "ollama_qwen": int(dq_metrics.get("ollama_qwen_count", 0)),
                "deterministic_clinical_parser": int(dq_metrics.get("deterministic_parser_count", 0)),
            },
        },
    }

    # 3. therapy_efficacy.json
    tax_therapies = taxonomy.get("therapies") or []
    tax_domains = taxonomy.get("outcome_domains") or []

    # Count ClinicalTrials mapped per therapy from publications_all where source == 'clinicaltrials'
    ct_count_by_therapy: dict[str, int] = {}
    for pub in publications:
        if pub.get("source") == "clinicaltrials":
            tid = str(pub.get("therapy_id") or "Other")
            ct_count_by_therapy[tid] = ct_count_by_therapy.get(tid, 0) + 1

    # Group verified outcomes by therapy_id
    outcomes_by_therapy: dict[str, list[dict[str, Any]]] = {}
    for out in verified_outcomes:
        tid = str(out.get("therapy_id") or "Other")
        outcomes_by_therapy.setdefault(tid, []).append(out)

    therapies_payload: list[dict[str, Any]] = []
    therapies_with_evidence = 0

    for t_cfg in tax_therapies:
        tid = str(t_cfg["therapy_id"])
        rows = outcomes_by_therapy.get(tid, [])
        total = len(rows)
        if total > 0 or ct_count_by_therapy.get(tid, 0) > 0:
            therapies_with_evidence += 1

        directions = {
            "significant_improvement": sum(1 for r in rows if r.get("result_direction") == "significant_improvement"),
            "partial_improvement": sum(1 for r in rows if r.get("result_direction") == "partial_improvement"),
            "no_difference": sum(1 for r in rows if r.get("result_direction") == "no_difference"),
            "inconclusive": sum(1 for r in rows if r.get("result_direction") == "inconclusive"),
        }
        positive_count = directions["significant_improvement"] + directions["partial_improvement"]
        decisive_count = total - directions["inconclusive"]
        # Aligned with overview_kpis.positive_evidence_share_pct: share among decisive audited outcomes
        # while exposing all 4 raw direction counts transparently.
        positive_rate = round((positive_count / decisive_count) * 100.0, 1) if decisive_count > 0 else 0.0

        by_domain: list[dict[str, Any]] = []
        for d_cfg in tax_domains:
            did = str(d_cfg["domain_id"])
            d_rows = [r for r in rows if r.get("outcome_domain") == did]
            if not d_rows:
                continue
            by_domain.append(
                {
                    "domain_id": did,
                    "label_en": str(d_cfg["label_en"]),
                    "label_pt": str(d_cfg["label_pt"]),
                    "total": len(d_rows),
                    "significant_improvement": sum(
                        1 for r in d_rows if r.get("result_direction") == "significant_improvement"
                    ),
                    "partial_improvement": sum(
                        1 for r in d_rows if r.get("result_direction") == "partial_improvement"
                    ),
                    "no_difference": sum(
                        1 for r in d_rows if r.get("result_direction") == "no_difference"
                    ),
                    "inconclusive": sum(
                        1 for r in d_rows if r.get("result_direction") == "inconclusive"
                    ),
                }
            )
        by_domain.sort(key=lambda item: (-item["total"], item["domain_id"]))

        therapies_payload.append(
            {
                "therapy_id": tid,
                "name_en": str(t_cfg["name_en"]),
                "name_pt": str(t_cfg["name_pt"]),
                "category": str(t_cfg["category"]),
                "description_en": str(t_cfg["description_en"]),
                "description_pt": str(t_cfg["description_pt"]),
                "total_studies": total,
                "rct_count": sum(1 for r in rows if r.get("study_design") == "RCT"),
                "meta_analysis_count": sum(1 for r in rows if r.get("study_design") == "Meta-Analysis"),
                "clinical_trials_count": int(ct_count_by_therapy.get(tid, 0)),
                "directions": directions,
                "positive_rate_pct": positive_rate,
                "by_outcome_domain": by_domain,
            }
        )

    therapies_payload.sort(key=lambda item: (-item["total_studies"], -item["clinical_trials_count"], item["therapy_id"]))

    therapy_efficacy_json: dict[str, Any] = {
        "therapies": therapies_payload,
        "outcome_domains": [
            {
                "domain_id": str(d["domain_id"]),
                "label_en": str(d["label_en"]),
                "label_pt": str(d["label_pt"]),
            }
            for d in tax_domains
        ],
    }

    # 4. evidence_timeline.json
    therapy_keys = [str(t["therapy_id"]) for t in tax_therapies] + ["Other"]
    yearly_buckets: dict[int, dict[str, Any]] = {}
    upper_year_bound = datetime.now(timezone.utc).year + 1
    valid_years = [
        int(p["year"])
        for p in publications
        if p.get("year") is not None and MIN_TIMELINE_YEAR <= int(p["year"]) <= upper_year_bound
    ]
    max_year = max(valid_years) if valid_years else datetime.now(timezone.utc).year

    for pub in publications:
        yr = pub.get("year")
        if yr is None:
            continue
        yr_int = int(yr)
        if yr_int < MIN_TIMELINE_YEAR or yr_int > max_year:
            continue
        bucket = yearly_buckets.setdefault(
            yr_int,
            {
                "year": yr_int,
                "total_publications": 0,
                "high_evidence_studies": 0,
                "clinical_trials_started": 0,
                "remission_recovery_mentions": 0,
                "by_therapy": {k: 0 for k in therapy_keys},
            },
        )
        if pub.get("source") == "clinicaltrials":
            bucket["clinical_trials_started"] += 1
        else:
            bucket["total_publications"] += 1
        if pub.get("mentions_remission_recovery"):
            bucket["remission_recovery_mentions"] += 1

    for out in verified_outcomes:
        yr = out.get("year")
        if yr is None:
            continue
        yr_int = int(yr)
        if yr_int < MIN_TIMELINE_YEAR or yr_int > max_year:
            continue
        bucket = yearly_buckets.setdefault(
            yr_int,
            {
                "year": yr_int,
                "total_publications": 0,
                "high_evidence_studies": 0,
                "clinical_trials_started": 0,
                "remission_recovery_mentions": 0,
                "by_therapy": {k: 0 for k in therapy_keys},
            },
        )
        bucket["high_evidence_studies"] += 1
        tid = str(out.get("therapy_id") or "Other")
        if tid not in bucket["by_therapy"]:
            tid = "Other"
        bucket["by_therapy"][tid] += 1

    evidence_timeline_json: dict[str, Any] = {
        "yearly": [yearly_buckets[y] for y in sorted(yearly_buckets.keys())]
    }

    # 5. global_landscape.json
    who_by_iso3 = {str(w["iso3"]).upper(): w for w in who_access if w.get("iso3")}
    trials_by_iso3: dict[str, int] = {}
    recruiting_by_iso3: dict[str, int] = {}
    pubs_by_iso3: dict[str, int] = {}

    for ct in clinical_trials:
        status = str(ct.get("overall_status") or "").upper()
        is_recruiting = status in {"RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION"}
        seen_for_trial: set[str] = set()
        for raw_c in ct.get("countries") or []:
            info = resolve_country(str(raw_c))
            if info and info.iso3 not in seen_for_trial:
                seen_for_trial.add(info.iso3)
                trials_by_iso3[info.iso3] = trials_by_iso3.get(info.iso3, 0) + 1
                if is_recruiting:
                    recruiting_by_iso3[info.iso3] = recruiting_by_iso3.get(info.iso3, 0) + 1

    for pub in publications:
        if pub.get("source") == "clinicaltrials":
            continue
        iso3_list = pub.get("countries_iso3") or (
            [pub["country_iso3"]] if pub.get("country_iso3") else []
        )
        for iso3 in set(str(x).upper() for x in iso3_list if x):
            pubs_by_iso3[iso3] = pubs_by_iso3.get(iso3, 0) + 1

    all_iso3 = set(trials_by_iso3) | set(pubs_by_iso3) | set(who_by_iso3)
    countries_payload: list[dict[str, Any]] = []
    region_stats: dict[str, dict[str, int]] = {}

    for iso3 in sorted(all_iso3):
        t_cnt = int(trials_by_iso3.get(iso3, 0))
        r_cnt = int(recruiting_by_iso3.get(iso3, 0))
        p_cnt = int(pubs_by_iso3.get(iso3, 0))
        who_row = who_by_iso3.get(iso3)

        # Include countries with research/trials OR meaningful WHO workforce metrics
        if t_cnt == 0 and p_cnt == 0 and (who_row is None or who_row.get("mental_health_workforce_per_100k") is None):
            continue

        c_info = resolve_country(iso3)
        name_en = c_info.name_en if c_info else str((who_row or {}).get("country_name") or iso3)
        name_pt = c_info.name_pt if c_info else name_en
        iso2 = c_info.iso2 if c_info else ""
        region = c_info.region if c_info else str((who_row or {}).get("who_region") or "Other")

        psychiatrists = who_row.get("psychiatrists_per_100k") if who_row else None
        psychologists = who_row.get("psychologists_per_100k") if who_row else None
        nurses = who_row.get("nurses_per_100k") if who_row else None
        workforce = who_row.get("mental_health_workforce_per_100k") if who_row else None
        who_year = who_row.get("who_data_year") if who_row else None

        countries_payload.append(
            {
                "iso3": iso3,
                "iso2": iso2,
                "name_en": name_en,
                "name_pt": name_pt,
                "region": region,
                "clinical_trials_count": t_cnt,
                "recruiting_trials_count": r_cnt,
                "publications_count": p_cnt,
                "psychiatrists_per_100k": float(psychiatrists) if psychiatrists is not None else None,
                "psychologists_per_100k": float(psychologists) if psychologists is not None else None,
                "nurses_per_100k": float(nurses) if nurses is not None else None,
                "mental_health_workforce_per_100k": float(workforce) if workforce is not None else None,
                "who_data_year": int(who_year) if who_year is not None else None,
            }
        )

        if t_cnt > 0 or p_cnt > 0:
            reg = region_stats.setdefault(region, {"trials": 0, "publications": 0})
            reg["trials"] += t_cnt
            reg["publications"] += p_cnt

    countries_payload.sort(
        key=lambda item: (
            -(item["clinical_trials_count"] + item["publications_count"]),
            -item["clinical_trials_count"],
            item["name_en"],
        )
    )

    top_regions = [
        {"region": reg, "trials": vals["trials"], "publications": vals["publications"]}
        for reg, vals in sorted(
            region_stats.items(),
            key=lambda kv: (-(kv[1]["trials"] + kv[1]["publications"]), kv[0]),
        )
    ]

    global_landscape_json: dict[str, Any] = {
        "countries": countries_payload,
        "summary": {
            "total_countries_with_trials": len(trials_by_iso3),
            "top_regions": top_regions,
        },
    }

    # 2. overview_kpis.json
    non_trial_pubs = [p for p in publications if p.get("source") != "clinicaltrials"]
    active_recruiting = sum(
        1
        for ct in clinical_trials
        if str(ct.get("overall_status") or "").upper()
        in {"RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION"}
    )
    countries_with_research = len(set(trials_by_iso3) | set(pubs_by_iso3))

    verified_non_inconclusive = [
        o for o in verified_outcomes if o.get("result_direction") != "inconclusive"
    ]
    positive_verified = sum(
        1
        for o in verified_non_inconclusive
        if o.get("result_direction") in {"significant_improvement", "partial_improvement"}
    )
    positive_share_pct = (
        round((positive_verified / len(verified_non_inconclusive)) * 100.0, 1)
        if verified_non_inconclusive
        else 0.0
    )

    overview_kpis_json: dict[str, Any] = {
        "total_publications_analyzed": len(non_trial_pubs),
        "high_evidence_studies": len(verified_outcomes),
        "global_clinical_trials": len(clinical_trials),
        "countries_with_research": countries_with_research,
        "therapies_evaluated": therapies_with_evidence,
        "positive_evidence_share_pct": positive_share_pct,
        "active_recruiting_trials": active_recruiting,
        "longitudinal_remission_benchmark": _extract_longitudinal_kpi(benchmarks),
    }

    # 6. longitudinal_benchmarks.json (validated & enriched from curated config)
    longitudinal_benchmarks_json: dict[str, Any] = {
        "remission_trajectory": benchmarks.get("remission_trajectory") or [],
        "landmark_reviews": benchmarks.get("landmark_reviews") or [],
    }

    # 7. study_explorer.json (top 300 highest-signal verified studies)
    design_priority = {"Meta-Analysis": 0, "RCT": 1, "Longitudinal Cohort": 2, "Interventional Trial": 3}
    source_priority = {"pubmed": 0, "openalex": 1, "clinicaltrials": 2}
    direction_priority = {
        "significant_improvement": 0,
        "partial_improvement": 1,
        "no_difference": 1,
        "inconclusive": 2,
    }

    ranked_studies = sorted(
        verified_outcomes,
        key=lambda r: (
            0 if r.get("therapy_id") != "Other" else 1,
            direction_priority.get(str(r.get("result_direction")), 2),
            source_priority.get(str(r.get("source")), 3),
            design_priority.get(str(r.get("study_design")), 4),
            -(int(r["year"]) if r.get("year") is not None else 0),
            -int(r.get("cited_by_count") or 0),
            str(r.get("study_id") or ""),
        ),
    )[:STUDY_EXPLORER_LIMIT]

    study_explorer_json: dict[str, Any] = {
        "studies": [
            {
                "id": str(r["study_id"]),
                "source": str(r["source"]),
                "title": str(r["title"]),
                "year": r.get("year"),
                "country": r.get("country"),
                "study_design": str(r["study_design"]),
                "therapy_id": str(r["therapy_id"]),
                "comparator": r.get("comparator"),
                "sample_size": r.get("sample_size"),
                "outcome_domain": str(r["outcome_domain"]),
                "result_direction": str(r["result_direction"]),
                "reported_metric": str(r["reported_metric"]),
                "evidence_quote": str(r["evidence_quote"]),
                "quote_verified": bool(r.get("quote_verified", True)),
                "extraction_method": str(r["extraction_method"]),
                "url": str(r["url"]),
                "doi": r.get("doi"),
            }
            for r in ranked_studies
        ]
    }

    return {
        "metadata.json": metadata_json,
        "overview_kpis.json": overview_kpis_json,
        "therapy_efficacy.json": therapy_efficacy_json,
        "evidence_timeline.json": evidence_timeline_json,
        "global_landscape.json": global_landscape_json,
        "longitudinal_benchmarks.json": longitudinal_benchmarks_json,
        "study_explorer.json": study_explorer_json,
    }


def export_gold_json_files(
    payloads: dict[str, dict[str, Any]],
    output_dir: Path | None = None,
) -> list[Path]:
    """Write all 7 Gold JSON payloads atomically to ``web/public/data/``."""
    target_dir = output_dir or get_web_data_dir()
    written: list[Path] = []
    for filename, payload in payloads.items():
        path = target_dir / filename
        _write_json_atomic(payload, path)
        written.append(path)
    return written


def run_gold_aggregate(output_dir: Path | None = None) -> dict[str, int]:
    """Run PySpark Gold Delta aggregations and export the 7 frontend JSON files."""
    from pyspark.sql import functions as F
    from pyspark.sql import types as T

    taxonomy = load_clinical_taxonomy()
    benchmarks = load_longitudinal_benchmarks()
    sources_manifest = _load_source_manifests()

    spark = build_spark_session("BPD-Gold-Aggregate")
    try:
        pub_df = spark.read.format("delta").load(str(silver_path("publications_all")))
        verified_df = spark.read.format("delta").load(str(silver_path("treatment_outcomes_verified")))
        dq_df = spark.read.format("delta").load(str(silver_path("dq_metrics")))
        who_df = spark.read.format("delta").load(str(silver_path("who_mental_health_access")))
        ct_df = spark.read.format("delta").load(str(bronze_path("clinical_trials")))

        # Materialize Gold Delta analytical tables directly in Spark
        gold_therapy_df = (
            verified_df.groupBy("therapy_id")
            .agg(
                F.count("*").alias("total_studies"),
                F.sum(F.when(F.col("study_design") == "RCT", 1).otherwise(0)).alias("rct_count"),
                F.sum(F.when(F.col("study_design") == "Meta-Analysis", 1).otherwise(0)).alias(
                    "meta_analysis_count"
                ),
                F.sum(
                    F.when(F.col("result_direction") == "significant_improvement", 1).otherwise(0)
                ).alias("significant_improvement"),
                F.sum(
                    F.when(F.col("result_direction") == "partial_improvement", 1).otherwise(0)
                ).alias("partial_improvement"),
                F.sum(F.when(F.col("result_direction") == "no_difference", 1).otherwise(0)).alias(
                    "no_difference"
                ),
                F.sum(F.when(F.col("result_direction") == "inconclusive", 1).otherwise(0)).alias(
                    "inconclusive"
                ),
            )
            .withColumn("aggregated_at", F.current_timestamp())
        )
        overwrite_delta(gold_therapy_df, gold_path("therapy_efficacy"))

        gold_timeline_df = (
            pub_df.filter(F.col("year").isNotNull() & (F.col("year") >= MIN_TIMELINE_YEAR))
            .groupBy("year")
            .agg(
                F.sum(F.when(F.col("source") != "clinicaltrials", 1).otherwise(0)).alias(
                    "total_publications"
                ),
                F.sum(F.when(F.col("source") == "clinicaltrials", 1).otherwise(0)).alias(
                    "clinical_trials_started"
                ),
                F.sum(F.when(F.col("mentions_remission_recovery"), 1).otherwise(0)).alias(
                    "remission_recovery_mentions"
                ),
            )
            .withColumn("aggregated_at", F.current_timestamp())
        )
        overwrite_delta(gold_timeline_df, gold_path("evidence_timeline"))

        # Collect curated Silver datasets to build exact DATA_CONTRACT JSON structures
        publications = [r.asDict(recursive=True) for r in pub_df.collect()]
        verified_outcomes = [r.asDict(recursive=True) for r in verified_df.collect()]
        clinical_trials = [r.asDict(recursive=True) for r in ct_df.collect()]
        who_access = [r.asDict(recursive=True) for r in who_df.collect()]
        dq_rows = [r.asDict(recursive=True) for r in dq_df.collect()]
        dq_metrics = dq_rows[0] if dq_rows else {}

        payloads = build_gold_payloads(
            publications=publications,
            verified_outcomes=verified_outcomes,
            clinical_trials=clinical_trials,
            who_access=who_access,
            dq_metrics=dq_metrics,
            taxonomy=taxonomy,
            benchmarks=benchmarks,
            sources_manifest=sources_manifest,
        )

        # Persist Gold landscape and study_explorer Delta tables with explicit schemas
        landscape_schema = T.StructType(
            [
                T.StructField("iso3", T.StringType(), False),
                T.StructField("iso2", T.StringType(), False),
                T.StructField("name_en", T.StringType(), False),
                T.StructField("name_pt", T.StringType(), False),
                T.StructField("region", T.StringType(), False),
                T.StructField("clinical_trials_count", T.IntegerType(), False),
                T.StructField("recruiting_trials_count", T.IntegerType(), False),
                T.StructField("publications_count", T.IntegerType(), False),
                T.StructField("psychiatrists_per_100k", T.DoubleType(), True),
                T.StructField("psychologists_per_100k", T.DoubleType(), True),
                T.StructField("nurses_per_100k", T.DoubleType(), True),
                T.StructField("mental_health_workforce_per_100k", T.DoubleType(), True),
                T.StructField("who_data_year", T.IntegerType(), True),
            ]
        )
        explorer_schema = T.StructType(
            [
                T.StructField("id", T.StringType(), False),
                T.StructField("source", T.StringType(), False),
                T.StructField("title", T.StringType(), False),
                T.StructField("year", T.IntegerType(), True),
                T.StructField("country", T.StringType(), True),
                T.StructField("study_design", T.StringType(), False),
                T.StructField("therapy_id", T.StringType(), False),
                T.StructField("comparator", T.StringType(), True),
                T.StructField("sample_size", T.IntegerType(), True),
                T.StructField("outcome_domain", T.StringType(), False),
                T.StructField("result_direction", T.StringType(), False),
                T.StructField("reported_metric", T.StringType(), False),
                T.StructField("evidence_quote", T.StringType(), False),
                T.StructField("quote_verified", T.BooleanType(), False),
                T.StructField("extraction_method", T.StringType(), False),
                T.StructField("url", T.StringType(), False),
                T.StructField("doi", T.StringType(), True),
            ]
        )
        landscape_rows = [
            {
                **row,
                "psychiatrists_per_100k": (
                    float(row["psychiatrists_per_100k"])
                    if row.get("psychiatrists_per_100k") is not None
                    else None
                ),
                "psychologists_per_100k": (
                    float(row["psychologists_per_100k"])
                    if row.get("psychologists_per_100k") is not None
                    else None
                ),
                "nurses_per_100k": (
                    float(row["nurses_per_100k"])
                    if row.get("nurses_per_100k") is not None
                    else None
                ),
                "mental_health_workforce_per_100k": (
                    float(row["mental_health_workforce_per_100k"])
                    if row.get("mental_health_workforce_per_100k") is not None
                    else None
                ),
                "who_data_year": (
                    int(row["who_data_year"]) if row.get("who_data_year") is not None else None
                ),
            }
            for row in payloads["global_landscape.json"]["countries"]
        ]
        overwrite_delta(
            spark.createDataFrame(landscape_rows, schema=landscape_schema),
            gold_path("global_landscape"),
        )
        overwrite_delta(
            spark.createDataFrame(
                payloads["study_explorer.json"]["studies"], schema=explorer_schema
            ),
            gold_path("study_explorer"),
        )

        export_gold_json_files(payloads, output_dir=output_dir)

        summary = {
            "publications": len(publications),
            "verified_outcomes": len(verified_outcomes),
            "countries": len(payloads["global_landscape.json"]["countries"]),
            "explorer_studies": len(payloads["study_explorer.json"]["studies"]),
        }
        logger.info("Gold Delta & JSON export complete: %s", summary)
        return summary
    finally:
        spark.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run_gold_aggregate()


if __name__ == "__main__":
    main()
