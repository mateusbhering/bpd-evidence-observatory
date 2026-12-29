"""Silver Data Quality Gate: literal quote verification, enum checks, and quarantine routing."""

from __future__ import annotations

from collections import Counter
import difflib
import logging
import re
from typing import Any

from config import load_clinical_taxonomy
from ingestion.common import utc_now_iso
from spark.session import build_spark_session, overwrite_delta, silver_path

logger = logging.getLogger(__name__)

NEGATION_TOKENS: frozenset[str] = frozenset(
    {"no", "not", "neither", "nor", "without", "never", "failed", "none"}
)

_PUNCT_NORM_TABLE = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
)


def _normalize_text(text: str | None) -> str:
    if not text:
        return ""
    cleaned = str(text).translate(_PUNCT_NORM_TABLE).lower()
    return re.sub(r"\s+", " ", cleaned).strip()


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text)


def verify_evidence_quote(
    evidence_quote: str | None,
    original_abstract: str | None,
    min_ratio: float = 0.90,
) -> tuple[bool, float]:
    """Verify that ``evidence_quote`` is grounded literally in ``original_abstract``.

    Returns:
        ``(quote_verified, similarity_score)`` where ``quote_verified`` is True if:
        1. The normalized quote (>= 15 chars) is an exact substring of the normalized abstract, OR
        2. An order-preserving contiguous window of the abstract matches the quote tokens with
           ``difflib.SequenceMatcher(None, q_tokens, window, autojunk=False).ratio() >= min_ratio``
           (default 0.90) AND exact negation-token parity (preventing word-swapped or negated
           hallucinations from passing).
    """
    norm_quote = _normalize_text(evidence_quote)
    norm_abstract = _normalize_text(original_abstract)

    if len(norm_quote) < 15 or len(norm_abstract) < 15:
        return False, 0.0

    if norm_quote in norm_abstract:
        return True, 1.0

    q_tokens = _tokenize(norm_quote)
    a_tokens = _tokenize(norm_abstract)
    if len(q_tokens) < 4 or not a_tokens:
        return False, 0.0

    q_len = len(q_tokens)
    q_neg_counts = Counter(tok for tok in q_tokens if tok in NEGATION_TOKENS)
    q_token_set = set(q_tokens)

    # Search contiguous windows around quote length using order-preserving SequenceMatcher
    win_sizes = sorted(
        {
            size
            for size in (q_len - 2, q_len - 1, q_len, q_len + 1, q_len + 2)
            if 1 <= size <= len(a_tokens)
        }
    )
    if not win_sizes:
        win_sizes = [len(a_tokens)]

    best_valid_ratio = 0.0
    for win_size in win_sizes:
        max_start = len(a_tokens) - win_size + 1
        for start in range(max_start):
            window = a_tokens[start : start + win_size]
            # Fast pre-filter: skip windows that cannot possibly reach min_ratio
            if len(q_token_set.intersection(window)) / q_len < 0.75:
                continue
            w_neg_counts = Counter(tok for tok in window if tok in NEGATION_TOKENS)
            if w_neg_counts != q_neg_counts:
                continue
            ratio = difflib.SequenceMatcher(None, q_tokens, window, autojunk=False).ratio()
            if ratio > best_valid_ratio:
                best_valid_ratio = ratio
                if best_valid_ratio >= 0.99:
                    return True, round(best_valid_ratio, 4)

    return (best_valid_ratio >= min_ratio), round(best_valid_ratio, 4)


def evaluate_quality_gate(
    record: dict[str, Any],
    valid_therapies: set[str],
    valid_domains: set[str],
    valid_directions: set[str],
) -> dict[str, Any]:
    """Run all clinical Data Quality Gate checks on a single extracted outcome record."""
    failures: list[str] = []

    quote_verified, quote_score = verify_evidence_quote(
        record.get("evidence_quote"),
        record.get("original_abstract"),
    )
    if not quote_verified:
        failures.append("unverified_evidence_quote")

    therapy_id = str(record.get("therapy_id") or "")
    if therapy_id not in valid_therapies:
        failures.append(f"invalid_therapy_id:{therapy_id}")

    outcome_domain = str(record.get("outcome_domain") or "")
    if outcome_domain not in valid_domains:
        failures.append(f"invalid_outcome_domain:{outcome_domain}")

    result_direction = str(record.get("result_direction") or "")
    if result_direction not in valid_directions:
        failures.append(f"invalid_result_direction:{result_direction}")

    sample_size = record.get("sample_size")
    if sample_size is not None:
        try:
            n = int(sample_size)
            if not (1 <= n <= 500000):
                failures.append(f"sample_size_out_of_bounds:{sample_size}")
        except (TypeError, ValueError):
            failures.append(f"invalid_sample_size:{sample_size}")

    enriched = dict(record)
    enriched["quote_verified"] = bool(quote_verified)
    enriched["quote_match_score"] = float(quote_score)
    enriched["dq_passed"] = len(failures) == 0
    enriched["dq_failure_reasons"] = failures
    return enriched


def apply_quality_gate_batch(
    raw_outcomes: list[dict[str, Any]],
    total_candidates: int,
    taxonomy: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Split extracted records into verified & quarantined lists and compute DQ metrics."""
    tax = taxonomy or load_clinical_taxonomy()
    valid_therapies = {str(t["therapy_id"]) for t in tax.get("therapies") or []} | {"Other"}
    valid_domains = {str(d["domain_id"]) for d in tax.get("outcome_domains") or []}
    valid_directions = set(tax.get("result_directions") or [])

    verified: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    ollama_count = 0
    deterministic_count = 0

    for rec in raw_outcomes:
        method = str(rec.get("extraction_method") or "")
        if method == "ollama_qwen":
            ollama_count += 1
        else:
            deterministic_count += 1

        checked = evaluate_quality_gate(
            rec,
            valid_therapies=valid_therapies,
            valid_domains=valid_domains,
            valid_directions=valid_directions,
        )
        if checked["dq_passed"]:
            verified.append(checked)
        else:
            quarantined.append(checked)

    extracted_total = len(raw_outcomes)
    pass_rate = round((len(verified) / extracted_total) * 100.0, 1) if extracted_total else 0.0

    metrics = {
        "run_timestamp": utc_now_iso(),
        "total_candidates": int(total_candidates),
        "extracted_records": int(extracted_total),
        "quote_verified_count": int(len(verified)),
        "quarantined_count": int(len(quarantined)),
        "pass_rate_pct": float(pass_rate),
        "ollama_qwen_count": int(ollama_count),
        "deterministic_parser_count": int(deterministic_count),
    }
    return verified, quarantined, metrics


def run_silver_quality_gate() -> dict[str, Any]:
    """Execute PySpark Data Quality Gate over ``silver/treatment_outcomes_raw``."""
    from pyspark.sql import functions as F
    from pyspark.sql import types as T

    taxonomy = load_clinical_taxonomy()
    valid_therapies = sorted({str(t["therapy_id"]) for t in taxonomy.get("therapies") or []} | {"Other"})
    valid_domains = sorted({str(d["domain_id"]) for d in taxonomy.get("outcome_domains") or []})
    valid_directions = sorted(taxonomy.get("result_directions") or [])

    spark = build_spark_session("BPD-Silver-Quality-Gate")
    try:
        candidates_df = spark.read.format("delta").load(str(silver_path("clinical_evidence_candidates")))
        raw_df = spark.read.format("delta").load(str(silver_path("treatment_outcomes_raw")))
        total_candidates = candidates_df.count()

        # Register PySpark UDF for literal evidence quote verification
        quote_udf_schema = T.StructType(
            [
                T.StructField("quote_verified", T.BooleanType(), False),
                T.StructField("quote_match_score", T.DoubleType(), False),
            ]
        )

        @F.udf(returnType=quote_udf_schema)
        def _verify_quote_udf(quote: str | None, abstract: str | None) -> tuple[bool, float]:
            return verify_evidence_quote(quote, abstract)

        evaluated_df = (
            raw_df.withColumn("_q", _verify_quote_udf(F.col("evidence_quote"), F.col("original_abstract")))
            .withColumn("quote_verified", F.coalesce(F.col("_q.quote_verified"), F.lit(False)))
            .withColumn("quote_match_score", F.coalesce(F.col("_q.quote_match_score"), F.lit(0.0)))
            .drop("_q")
            .withColumn(
                "dq_failure_reasons",
                F.array_compact(
                    F.array(
                        F.when(
                            ~F.coalesce(F.col("quote_verified"), F.lit(False)),
                            F.lit("unverified_evidence_quote"),
                        ),
                        F.when(
                            F.col("therapy_id").isNull() | ~F.col("therapy_id").isin(valid_therapies),
                            F.concat(F.lit("invalid_therapy_id:"), F.coalesce(F.col("therapy_id"), F.lit("null"))),
                        ),
                        F.when(
                            F.col("outcome_domain").isNull() | ~F.col("outcome_domain").isin(valid_domains),
                            F.concat(
                                F.lit("invalid_outcome_domain:"),
                                F.coalesce(F.col("outcome_domain"), F.lit("null")),
                            ),
                        ),
                        F.when(
                            F.col("result_direction").isNull()
                            | ~F.col("result_direction").isin(valid_directions),
                            F.concat(
                                F.lit("invalid_result_direction:"),
                                F.coalesce(F.col("result_direction"), F.lit("null")),
                            ),
                        ),
                        F.when(
                            F.col("sample_size").isNotNull()
                            & ((F.col("sample_size") < 1) | (F.col("sample_size") > 500000)),
                            F.concat(F.lit("sample_size_out_of_bounds:"), F.col("sample_size").cast("string")),
                        ),
                    )
                ),
            )
            .withColumn("dq_passed", F.size(F.col("dq_failure_reasons")) == 0)
            .withColumn("audited_at", F.current_timestamp())
        ).persist()

        try:
            verified_df = evaluated_df.filter(F.col("dq_passed"))
            quarantine_df = evaluated_df.filter(~F.col("dq_passed"))

            verified_count = overwrite_delta(verified_df, silver_path("treatment_outcomes_verified"))
            quarantined_count = overwrite_delta(quarantine_df, silver_path("treatment_outcomes_quarantine"))

            extracted_total = verified_count + quarantined_count
            pass_rate = round((verified_count / extracted_total) * 100.0, 1) if extracted_total else 0.0
            ollama_count = evaluated_df.filter(F.col("extraction_method") == "ollama_qwen").count()
            deterministic_count = extracted_total - ollama_count
        finally:
            evaluated_df.unpersist()

        metrics = {
            "run_timestamp": utc_now_iso(),
            "total_candidates": int(total_candidates),
            "extracted_records": int(extracted_total),
            "quote_verified_count": int(verified_count),
            "quarantined_count": int(quarantined_count),
            "pass_rate_pct": float(pass_rate),
            "ollama_qwen_count": int(ollama_count),
            "deterministic_parser_count": int(deterministic_count),
        }

        metrics_schema = T.StructType(
            [
                T.StructField("run_timestamp", T.StringType(), False),
                T.StructField("total_candidates", T.IntegerType(), False),
                T.StructField("extracted_records", T.IntegerType(), False),
                T.StructField("quote_verified_count", T.IntegerType(), False),
                T.StructField("quarantined_count", T.IntegerType(), False),
                T.StructField("pass_rate_pct", T.DoubleType(), False),
                T.StructField("ollama_qwen_count", T.IntegerType(), False),
                T.StructField("deterministic_parser_count", T.IntegerType(), False),
            ]
        )
        metrics_df = spark.createDataFrame([metrics], schema=metrics_schema)
        overwrite_delta(metrics_df, silver_path("dq_metrics"))

        logger.info("Silver Quality Gate complete: %s", metrics)
        return metrics
    finally:
        spark.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run_silver_quality_gate()


if __name__ == "__main__":
    main()
