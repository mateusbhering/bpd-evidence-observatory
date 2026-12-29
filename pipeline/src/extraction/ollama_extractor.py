"""Local Ollama (Qwen) structured extractor with incremental hashing & clinical fallback.

Reads Silver ``clinical_evidence_candidates`` (via Delta Lake or JSONL staging),
skips abstracts already present in ``treatment_outcomes_raw`` by ``abstract_hash``,
invokes local Ollama ``/api/chat`` with strict JSON-schema structured outputs
(``temperature=0``), and provides a clinically disciplined deterministic clinical
parser fallback when ``--mode deterministic`` is requested or Ollama is unreachable.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore[assignment]

from config import get_silver_dir, load_clinical_taxonomy
from extraction.schemas import (
    ExtractedOutcome,
    ExtractionResult,
    build_ollama_json_schema,
)
from ingestion.common import read_jsonl, utc_now_iso

logger = logging.getLogger(__name__)

# Precedence order for study design classification (highest clinical evidence first)
STUDY_DESIGN_PRECEDENCE: tuple[str, ...] = (
    "Meta-Analysis",
    "RCT",
    "Longitudinal Cohort",
    "Interventional Trial",
)

# Comparator patterns ordered from most specific to general
_COMPARATOR_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\btreatment[\s-]+as[\s-]+usual\b|\btau\b", "Treatment as Usual (TAU)"),
    (r"\bwait[\s-]?list\b|\bwaiting[\s-]+list\b", "Waitlist Control"),
    (r"\bplacebo\b", "Placebo"),
    (r"\bgood psychiatric management\b|\bgeneral psychiatric management\b|\bgpm\b", "GPM"),
    (r"\bstructured clinical management\b|\bscm\b", "Structured Clinical Management"),
    (r"\bcommunity treatment by experts\b|\bctbe\b", "Community Treatment by Experts"),
    (r"\bactive control\b|\battention control\b", "Active Control"),
    (r"\bstandard care\b|\busual care\b|\bstandard psychiatric care\b", "Standard Care"),
    (r"\bcontrol group\b|\bcontrol condition\b", "Control Group"),
)

_NEGATIVE_PATTERNS: tuple[str, ...] = (
    r"\bno statistically significant difference\b",
    r"\bno significant difference\b",
    r"\bno significant differences\b",
    r"\bdid not significantly differ\b",
    r"\bdid not differ significantly\b",
    r"\bnot significantly superior\b",
    r"\bno superiority\b",
    r"\bnot superior to\b",
    r"\bfailed to show\b",
    r"\bno evidence of (?:superiority|benefit|efficacy|effect)\b",
    r"\bno significant effect\b",
)

_ACTIVE_EQUIVALENCE_PATTERNS: tuple[str, ...] = (
    r"\bcomparable efficacy\b",
    r"\bequally effective\b",
    r"\bsimilar outcomes in both\b",
    r"\bnon[- ]?inferior(?:ity)?\b",
    r"\bboth (?:groups|treatments|interventions|therapies|arms) (?:showed|demonstrated|achieved|experienced|had|improved)\b",
)

_INACTIVE_COMPARATOR_RE = re.compile(
    r"\b(?:placebo|treatment[\s-]+as[\s-]+usual|tau|wait[\s-]?list|waiting[\s-]+list|no[- ]treatment|standard care|usual care)\b",
    re.IGNORECASE,
)

_INCONCLUSIVE_PATTERNS: tuple[str, ...] = (
    r"\binsufficient evidence\b",
    r"\binconclusive\b",
    r"\bstudy protocol\b",
    r"\bprotocol for a\b",
    r"\bthis trial (?:will|aims to|is designed to)\b",
    r"\bthis study (?:will|aims to|seeks to) (?:evaluate|assess|investigate|examine|test)\b",
    r"\bcurrently recruiting\b",
    r"\bongoing trial\b",
    r"\bresults are not yet\b",
    r"\bvery low[- ]certainty evidence\b",
    r"\bremains unclear\b",
    r"\bmore research is needed\b",
    r"\bfurther (?:studies|trials|research) (?:are|is) needed\b",
)

_PARTIAL_PATTERNS: tuple[str, ...] = (
    r"\bpartial(?:ly)?\b",
    r"\bmodest (?:effect|effects|improvement|improvements|reduction|benefit)\b",
    r"\bsmall (?:to moderate )?effect\b",
    r"\bmixed results\b",
    r"\bshort[- ]term (?:improvement|reduction|benefit)\b",
    r"\bimproved some\b",
    r"\bsome outcomes\b",
    r"\btrend toward\b",
    r"\bpreliminary evidence\b",
    r"\bfeasible and acceptable\b",
)

_POSITIVE_PATTERNS: tuple[str, ...] = (
    r"\bsignificantly reduced\b",
    r"\breduced significantly\b",
    r"\bsignificant reduction\b",
    r"\bsignificant reductions\b",
    r"\bsignificantly improved\b",
    r"\bimproved significantly\b",
    r"\bsignificant improvement\b",
    r"\bsignificant improvements\b",
    r"\bsignificantly lower\b",
    r"\bsignificantly greater\b",
    r"\bsignificantly decreased\b",
    r"\bdecreased significantly\b",
    r"\bsignificant decrease\b",
    r"\bsignificant decreases\b",
    r"\bsignificant effect\b",
    r"\bsignificant effects\b",
    r"\bclinically (?:significant|meaningful|relevant)\b",
    r"\b(?:is|was|were|are|proved|demonstrated to be|found to be) (?:an )?(?:effective|efficacious|beneficial)\b",
    r"\beffective (?:in|for|at) (?:reducing|treating|improving|decreasing)\b",
    r"\befficacious (?:in|for|at)\b",
    r"\bsuperior to\b",
    r"\bstatistically significant\b",
    r"\bsustained remission\b",
    r"\bsymptomatic remission\b",
    r"\bachieved remission\b",
    r"\bremission rate\b",
    r"\bhigher (?:rates? of )?(?:remission|recovery)\b",
    r"\blarge effect\b",
    r"\bmedium[- ]to[- ]large\b",
    r"\bmoderate[- ]to[- ]large\b",
    r"\bsubstantial (?:reduction|improvement|decrease)\b",
    r"\bmarkedly reduced\b",
    r"\bgreater (?:reduction|reductions|improvement|improvements)\b",
    r"\bsymptoms? (?:significantly )?(?:decreased|improved|declined|remitted)\b",
    r"\bfewer (?:hospitalizations|suicide attempts|self[- ]harm|inpatient days)\b",
    r"\bfavorable (?:outcomes?|results?|effects?)\b",
    r"\bbeneficial effects?\b",
)


def _compile_alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias.strip().lower())
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)


def normalize_therapy(
    text: str,
    taxonomy: dict[str, Any],
    priority_text: str | None = None,
) -> str:
    """Normalize free text (title, interventions, abstract) to a canonical ``therapy_id``."""
    candidates: list[tuple[int, str, re.Pattern[str]]] = []
    for therapy in taxonomy.get("therapies") or []:
        therapy_id = str(therapy["therapy_id"])
        for alias in therapy.get("aliases") or []:
            alias_str = str(alias).strip()
            if alias_str:
                candidates.append((len(alias_str), therapy_id, _compile_alias_pattern(alias_str)))

    # Longest aliases first prevents short abbreviations matching inside longer phrases
    candidates.sort(key=lambda item: -item[0])

    # First check high-signal text (title + intervention names)
    if priority_text:
        for _, therapy_id, pattern in candidates:
            if pattern.search(priority_text):
                return therapy_id

    # Then score full text by weighted frequency so the primary intervention wins
    if text:
        scores: dict[str, int] = {}
        for alias_len, therapy_id, pattern in candidates:
            matches = pattern.findall(text)
            if matches:
                weight = 3 if alias_len >= 10 else 1
                scores[therapy_id] = scores.get(therapy_id, 0) + len(matches) * weight
        if scores:
            return max(scores.items(), key=lambda item: (item[1], item[0]))[0]

    return "Other"


def normalize_outcome_domain(
    text: str,
    taxonomy: dict[str, Any],
    priority_text: str | None = None,
) -> str:
    """Classify study text into the primary clinical ``outcome_domain`` from taxonomy."""
    domains = taxonomy.get("outcome_domains") or []
    if not domains:
        return "symptom_severity"

    scores: dict[str, int] = {}
    for domain in domains:
        domain_id = str(domain["domain_id"])
        score = 0
        for kw in domain.get("keywords") or []:
            pattern = _compile_alias_pattern(str(kw))
            if priority_text and pattern.search(priority_text):
                score += 4
            if text:
                hits = len(pattern.findall(text))
                score += hits
        if score > 0:
            scores[domain_id] = score

    if scores:
        return max(scores.items(), key=lambda item: (item[1], item[0]))[0]

    # Default clinically conservative domain if no specific outcome keywords matched
    domain_ids = [str(d["domain_id"]) for d in domains]
    return "symptom_severity" if "symptom_severity" in domain_ids else domain_ids[0]


def classify_study_design(
    text: str,
    taxonomy: dict[str, Any],
    publication_types: list[str] | None = None,
    clinicaltrial_study_type: str | None = None,
    clinicaltrial_allocation: str | None = None,
) -> str | None:
    """Classify study into a high-evidence clinical study design or ``None``."""
    pub_types_joined = " ".join(publication_types or []).lower()
    combined = f"{pub_types_joined} {text or ''}".lower()

    if clinicaltrial_study_type:
        ct_type = clinicaltrial_study_type.upper()
        ct_alloc = (clinicaltrial_allocation or "").upper()
        if ct_type == "INTERVENTIONAL" and ct_alloc == "RANDOMIZED":
            return "RCT"
        if ct_type == "INTERVENTIONAL":
            return "Interventional Trial"

    designs_cfg = taxonomy.get("study_designs") or {}
    for design_name in STUDY_DESIGN_PRECEDENCE:
        patterns = designs_cfg.get(design_name) or []
        for phrase in patterns:
            if _compile_alias_pattern(str(phrase)).search(combined):
                return design_name

    return None


def _extract_sample_size(text: str, fallback_enrollment: int | None = None) -> int | None:
    if text:
        patterns = [
            r"\b[Nn]\s*=\s*(\d{1,6})\b",
            r"\b(\d{2,6})\s+(?:patients|participants|individuals|adults|adolescents|subjects|outpatients|inpatients|women|men)\b",
            r"\bsample of\s+(\d{2,6})\b",
            r"\btotal of\s+(\d{2,6})\b",
        ]
        for pat in patterns:
            match = re.search(pat, text)
            if match:
                try:
                    n = int(match.group(1))
                    if 1 <= n <= 500000:
                        return n
                except ValueError:
                    continue
    if fallback_enrollment is not None and 1 <= fallback_enrollment <= 500000:
        return int(fallback_enrollment)
    return None


def _extract_comparator(text: str, primary_therapy: str) -> str | None:
    if not text:
        return None
    for pat, label in _COMPARATOR_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            if label.lower() != primary_therapy.lower():
                return label
    # Check explicit "versus / vs" secondary therapy comparison
    vs_match = re.search(
        r"\b(?:versus|vs\.?|compared (?:to|with))\s+([A-Za-z][A-Za-z0-9\-\s]{2,45}?)(?:[,.;\)]|\band\b|\bin\b|\bfor\b|$)",
        text,
        flags=re.IGNORECASE,
    )
    if vs_match:
        candidate = re.sub(r"\s+", " ", vs_match.group(1)).strip(" -,:;")
        if 2 <= len(candidate) <= 45 and candidate.lower() != primary_therapy.lower():
            return candidate
    return None


def _split_verbatim_sentences(abstract: str) -> list[str]:
    """Split abstract into verbatim slices preserving exact original characters."""
    if not abstract:
        return []
    slices: list[str] = []
    start = 0
    for match in re.finditer(r"(?<=[.!?])\s+(?=[A-Z0-9\(])", abstract):
        end = match.start()
        segment = abstract[start:end].strip()
        if len(segment) >= 20:
            slices.append(segment)
        start = match.end()
    tail = abstract[start:].strip()
    if len(tail) >= 20:
        slices.append(tail)
    if not slices and len(abstract.strip()) >= 15:
        slices.append(abstract.strip()[:450])
    return slices


def _select_evidence_sentence(abstract: str) -> str:
    """Select the highest-signal verbatim sentence from ``abstract``."""
    sentences = _split_verbatim_sentences(abstract)
    if not sentences:
        return abstract.strip()[:350]

    signal_terms = (
        "results:",
        "conclusions:",
        "findings:",
        "significant",
        "reduced",
        "reduction",
        "improved",
        "improvement",
        "remission",
        "recovery",
        "effect size",
        "no difference",
        "did not differ",
        "superior",
        "effective",
        "p <",
        "p=",
        "ci",
        "odds ratio",
        "hazard ratio",
        "%",
    )

    best_sentence = sentences[-1]
    best_score = -1.0
    total = len(sentences)
    for idx, sent in enumerate(sentences):
        low = sent.lower()
        score = 0.0
        for term in signal_terms:
            if term in low:
                score += 2.0
        # Later sentences in abstracts usually hold results/conclusions
        score += (idx / max(total, 1)) * 1.5
        if len(sent) > 550:
            score -= 1.0
        if score > best_score:
            best_score = score
            best_sentence = sent

    # Ensure length stays crisp and strictly verbatim
    if len(best_sentence) > 600:
        best_sentence = best_sentence[:600].rsplit(" ", 1)[0]
    return best_sentence


def _infer_result_direction(text: str, study_source: str, overall_status: str | None = None) -> str:
    """Infer conservative ``result_direction`` from clinical results text."""
    # Active/recruiting clinical trial registries without posted results are protocol-level
    if study_source == "clinicaltrials" and overall_status in {
        "RECRUITING",
        "NOT_YET_RECRUITING",
        "ACTIVE_NOT_RECRUITING",
        "ENROLLING_BY_INVITATION",
    }:
        return "inconclusive"

    low = text.lower()
    has_positive = any(re.search(p, low) for p in _POSITIVE_PATTERNS)
    has_partial = any(re.search(p, low) for p in _PARTIAL_PATTERNS)
    has_negative = any(re.search(p, low) for p in _NEGATIVE_PATTERNS)
    has_active_equiv = any(re.search(p, low) for p in _ACTIVE_EQUIVALENCE_PATTERNS)
    has_inactive_comp = bool(_INACTIVE_COMPARATOR_RE.search(low))

    # Active-comparator equivalence trials (e.g., DBT vs GPM where both arms showed
    # significant within-group clinical improvement) should NOT be classified as no_difference.
    if has_active_equiv and has_positive and not has_inactive_comp:
        return "partial_improvement" if has_partial else "significant_improvement"

    if has_negative:
        # Head-to-head active therapy equivalence with explicit positive clinical gains
        if has_active_equiv and not has_inactive_comp:
            return "partial_improvement"
        return "no_difference"

    if has_active_equiv and not has_inactive_comp:
        return "partial_improvement"

    if any(re.search(p, low) for p in _INCONCLUSIVE_PATTERNS):
        # Only mark inconclusive if there is not also an explicit positive result
        if not has_positive:
            return "inconclusive"

    if has_positive:
        return "partial_improvement" if has_partial else "significant_improvement"
    if has_partial:
        return "partial_improvement"
    return "inconclusive"


def _build_reported_metric(
    direction: str,
    domain_label: str,
    evidence_quote: str,
    study_design: str,
) -> str:
    stat_match = re.search(
        r"((?:g|d|r|OR|HR|RR|SMD)\s*=\s*-?\d+(?:\.\d+)?|p\s*[<≤=]\s*0?\.\d+|\d+(?:\.\d+)?%(?!\s*(?:CI|confidence|CrI|credible)))",
        evidence_quote,
        flags=re.IGNORECASE,
    )
    stat_suffix = f" ({stat_match.group(1)})" if stat_match else ""
    direction_text = {
        "significant_improvement": f"Significant clinical improvement in {domain_label}",
        "partial_improvement": f"Partial or modest improvement in {domain_label}",
        "no_difference": f"No statistically significant difference detected for {domain_label}",
        "inconclusive": f"Inconclusive or ongoing {study_design} evaluating {domain_label}",
    }[direction]
    return f"{direction_text}{stat_suffix}"[:240]


def deterministic_clinical_parser(
    record: dict[str, Any],
    taxonomy: dict[str, Any],
) -> ExtractedOutcome:
    """Clinically disciplined rule-based fallback extractor with verbatim quote guarantees."""
    title = str(record.get("title") or "")
    abstract = str(record.get("abstract") or "")
    interventions = " ".join(record.get("intervention_names") or [])
    priority_text = f"{title} {interventions}".strip()
    full_text = f"{priority_text} {abstract}".strip()

    therapy_id = record.get("therapy_id") or normalize_therapy(
        full_text, taxonomy=taxonomy, priority_text=priority_text
    )
    # Validate therapy_id against taxonomy
    valid_therapies = {str(t["therapy_id"]) for t in taxonomy.get("therapies") or []} | {"Other"}
    if therapy_id not in valid_therapies:
        therapy_id = normalize_therapy(full_text, taxonomy=taxonomy, priority_text=priority_text)

    outcome_domain = normalize_outcome_domain(
        full_text, taxonomy=taxonomy, priority_text=priority_text
    )
    domain_labels = {
        str(d["domain_id"]): str(d["label_en"]) for d in taxonomy.get("outcome_domains") or []
    }
    domain_label = domain_labels.get(outcome_domain, outcome_domain)

    evidence_quote = _select_evidence_sentence(abstract)
    direction = _infer_result_direction(
        text=f"{evidence_quote} {abstract[-450:]}",
        study_source=str(record.get("source") or ""),
        overall_status=record.get("overall_status"),
    )
    sample_size = _extract_sample_size(
        full_text, fallback_enrollment=record.get("enrollment")
    )
    comparator = _extract_comparator(full_text, primary_therapy=therapy_id)
    study_design = str(record.get("study_design") or "Interventional Trial")
    reported_metric = _build_reported_metric(direction, domain_label, evidence_quote, study_design)

    return ExtractedOutcome.model_validate(
        {
            "therapy_id": therapy_id,
            "comparator": comparator,
            "sample_size": sample_size,
            "outcome_domain": outcome_domain,
            "result_direction": direction,
            "reported_metric": reported_metric,
            "evidence_quote": evidence_quote,
        }
    )


def check_ollama_available(host: str, model: str, timeout: float = 4.0) -> bool:
    """Return True if local Ollama server is reachable and responds to ``/api/tags``."""
    url = f"{host.rstrip('/')}/api/tags"
    try:
        if httpx is not None:
            resp = httpx.get(url, timeout=timeout)
            if resp.status_code != 200:
                return False
            data = resp.json()
        else:  # pragma: no cover
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in (data.get("models") or []) if isinstance(m, dict)]
        base_model = model.split(":")[0]
        if any(m == model or m.startswith(f"{base_model}:") or m == base_model for m in models):
            return True
        logger.warning(
            "Ollama is reachable at %s, but model '%s' is not pulled (available: %s). "
            "Run `ollama pull %s` to enable LLM extraction.",
            host,
            model,
            models,
            model,
        )
        return False
    except Exception as exc:
        logger.info("Local Ollama not reachable at %s (%s); will use fallback if permitted.", host, exc)
        return False


def extract_with_ollama(
    record: dict[str, Any],
    taxonomy: dict[str, Any],
    host: str,
    model: str,
    timeout: float = 30.0,
    client: Any | None = None,
    max_retries: int = 1,
) -> ExtractedOutcome:
    """Extract structured clinical outcomes via local Ollama ``/api/chat`` JSON schema output."""
    therapy_ids = [str(t["therapy_id"]) for t in taxonomy.get("therapies") or []]
    domain_ids = [str(d["domain_id"]) for d in taxonomy.get("outcome_domains") or []]
    directions = list(taxonomy.get("result_directions") or [])
    valid_therapies = set(therapy_ids) | {"Other"}
    valid_domains = set(domain_ids)

    system_prompt = (
        "You are a rigorous clinical evidence extraction engine analyzing Borderline Personality "
        "Disorder (BPD) research abstracts. Return ONLY a single compact JSON object with these exact keys:\n"
        f"- therapy_id: one of {therapy_ids + ['Other']}\n"
        "- comparator: string or null (e.g. 'Treatment as Usual (TAU)', 'Waitlist', 'GPM', or null)\n"
        "- sample_size: integer or null (ONLY if explicitly stated in the text)\n"
        f"- outcome_domain: one of {domain_ids}\n"
        f"- result_direction: one of {directions}\n"
        "- reported_metric: concise summary of the finding (max 140 chars)\n"
        "- evidence_quote: ONE short VERBATIM substring (max 240 chars) copied EXACTLY character-for-character "
        "from the abstract without changing a single word or expanding acronyms.\n"
        "Strict rules: NEVER fabricate numbers; use result_direction='inconclusive' for protocols or unclear outcomes."
    )
    abstract_for_prompt = str(record.get("abstract", ""))[:2400]
    user_prompt = (
        f"Title: {record.get('title', '')}\n"
        f"Study Design: {record.get('study_design', '')}\n"
        f"Source: {record.get('source', '')}\n"
        f"Abstract:\n{abstract_for_prompt}"
    )

    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 380},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    url = f"{host.rstrip('/')}/api/chat"
    retryable_codes = {408, 429, 502, 503, 504}
    body: dict[str, Any] | None = None

    for attempt in range(max_retries + 1):
        try:
            if httpx is not None:
                if client is not None:
                    resp = client.post(url, json=payload, timeout=timeout)
                else:
                    resp = httpx.post(url, json=payload, timeout=timeout)
                if resp.status_code in retryable_codes and attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                body = resp.json()
                break
            else:  # pragma: no cover
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                break
        except Exception as exc:
            is_retryable = True
            if httpx is not None and isinstance(exc, httpx.HTTPStatusError):
                is_retryable = exc.response.status_code in retryable_codes
            if is_retryable and attempt < max_retries:
                logger.warning(
                    "Transient Ollama error for %s (attempt %d/%d): %s",
                    record.get("study_id"),
                    attempt + 1,
                    max_retries,
                    exc,
                )
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    content = ((body or {}).get("message") or {}).get("content") or ""
    parsed = json.loads(content)
    outcome = ExtractedOutcome.model_validate(parsed)

    # Strictly validate Ollama outputs against clinical_taxonomy.json before returning
    if outcome.therapy_id not in valid_therapies:
        raise ValueError(f"Ollama returned unknown therapy_id: {outcome.therapy_id!r}")
    if outcome.outcome_domain not in valid_domains:
        raise ValueError(f"Ollama returned unknown outcome_domain: {outcome.outcome_domain!r}")
    return outcome


def _save_jsonl_checkpoint(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def run_extraction(
    candidates: list[dict[str, Any]],
    output_jsonl_path: Path | None = None,
    mode: str = "auto",
    ollama_host: str | None = None,
    ollama_model: str | None = None,
    ollama_limit: int | None = None,
    max_total: int | None = None,
    checkpoint_interval: int = 25,
    taxonomy: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Run incremental extraction over candidate records with checkpointing every N records.

    Args:
        candidates: Candidate study records containing ``abstract_hash`` and ``abstract``.
        output_jsonl_path: Staging JSONL file for incremental checkpointing & persistence.
        mode: ``"auto"`` (Ollama if available else deterministic), ``"ollama"``, or ``"deterministic"``.
        ollama_host: Base URL for Ollama server (default ``OLLAMA_HOST`` env or ``http://localhost:11434``).
        ollama_model: Ollama model name (default ``OLLAMA_MODEL`` env or ``qwen2.5:7b``).
        ollama_limit: Optional cap on NEW Ollama LLM calls. In ``auto`` mode, once ``ollama_limit``
            is reached, extraction switches to ``deterministic_clinical_parser`` and continues
            processing ALL remaining candidates (never truncating the dataset).
        max_total: Optional hard cap on total newly processed records (default ``None`` = all).
        checkpoint_interval: Persist checkpoint every N newly processed records.
        taxonomy: Optional preloaded taxonomy dictionary.

    Returns:
        Full list of extracted Silver raw outcome records strictly matching current ``candidates``.
    """
    tax = taxonomy or load_clinical_taxonomy()
    staging_path = output_jsonl_path or (get_silver_dir() / "_staging" / "treatment_outcomes_raw.jsonl")
    host = ollama_host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    model = ollama_model or os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

    current_hashes = {
        str(c.get("abstract_hash") or "") for c in candidates if c.get("abstract_hash")
    }

    existing_by_hash: dict[str, dict[str, Any]] = {}
    if staging_path.exists():
        loaded_total = 0
        for rec in read_jsonl(staging_path):
            loaded_total += 1
            h = str(rec.get("abstract_hash") or "")
            if h and h in current_hashes:
                existing_by_hash[h] = rec
        logger.info(
            "Loaded %d/%d cached extractions matching current candidates from %s",
            len(existing_by_hash),
            loaded_total,
            staging_path,
        )

    use_ollama = False
    if mode == "deterministic":
        use_ollama = False
    elif mode in {"auto", "ollama"}:
        use_ollama = check_ollama_available(host=host, model=model)
        if not use_ollama and mode == "ollama":
            logger.warning(
                "Requested --mode ollama, but Ollama (%s / %s) is unavailable; "
                "falling back to deterministic_clinical_parser.",
                host,
                model,
            )

    logger.info(
        "Starting structured extraction: candidates=%d, cached=%d, mode=%s, active_engine=%s, ollama_limit=%s, max_total=%s",
        len(candidates),
        len(existing_by_hash),
        mode,
        f"ollama:{model}" if use_ollama else "deterministic_clinical_parser",
        ollama_limit,
        max_total,
    )

    processed_new = 0
    ollama_processed = 0
    results_by_hash: dict[str, dict[str, Any]] = dict(existing_by_hash)

    http_client = httpx.Client(timeout=35.0) if (httpx is not None and use_ollama) else None
    try:
        for candidate in candidates:
            abstract_hash = str(candidate.get("abstract_hash") or "")
            if not abstract_hash or abstract_hash in results_by_hash:
                continue
            if max_total is not None and processed_new >= max_total:
                break

            if use_ollama and ollama_limit is not None and ollama_processed >= ollama_limit:
                if mode == "auto":
                    logger.info(
                        "Reached ollama_limit=%d; switching remaining candidates to deterministic_clinical_parser.",
                        ollama_limit,
                    )
                    use_ollama = False
                else:
                    break

            method = "deterministic_clinical_parser"
            model_label = "deterministic-clinical-v1"
            outcome: ExtractedOutcome

            if use_ollama:
                try:
                    outcome = extract_with_ollama(
                        candidate,
                        taxonomy=tax,
                        host=host,
                        model=model,
                        client=http_client,
                    )
                    method = "ollama_qwen"
                    model_label = model
                    ollama_processed += 1
                except Exception as exc:
                    logger.warning(
                        "Ollama extraction failed for %s (%s); falling back to deterministic parser.",
                        candidate.get("study_id"),
                        exc,
                    )
                    outcome = deterministic_clinical_parser(candidate, taxonomy=tax)
            else:
                outcome = deterministic_clinical_parser(candidate, taxonomy=tax)

            outcome_dict = outcome.model_dump()
            full_record = ExtractionResult(
                study_id=str(candidate["study_id"]),
                source=str(candidate["source"]),
                abstract_hash=abstract_hash,
                title=str(candidate.get("title") or ""),
                year=candidate.get("year"),
                country=candidate.get("country"),
                country_iso3=candidate.get("country_iso3"),
                study_design=str(candidate.get("study_design") or "Interventional Trial"),  # type: ignore[arg-type]
                therapy_id=str(outcome_dict["therapy_id"]),
                comparator=outcome_dict.get("comparator"),
                sample_size=outcome_dict.get("sample_size"),
                outcome_domain=str(outcome_dict["outcome_domain"]),
                result_direction=str(outcome_dict["result_direction"]),  # type: ignore[arg-type]
                reported_metric=str(outcome_dict["reported_metric"]),
                evidence_quote=str(outcome_dict["evidence_quote"]),
                original_abstract=str(candidate.get("abstract") or ""),
                extraction_method=method,  # type: ignore[arg-type]
                extraction_model=model_label,
                extracted_at=utc_now_iso(),
                url=str(candidate.get("url") or ""),
                doi=candidate.get("doi"),
                cited_by_count=int(candidate.get("cited_by_count") or 0),
            ).model_dump()

            results_by_hash[abstract_hash] = full_record
            processed_new += 1

            if processed_new % checkpoint_interval == 0:
                _save_jsonl_checkpoint(list(results_by_hash.values()), staging_path)
                logger.info(
                    "Checkpointed %d extracted outcomes (+%d new, ollama=%d)",
                    len(results_by_hash),
                    processed_new,
                    ollama_processed,
                )
    finally:
        if http_client is not None:
            http_client.close()

    ordered_results = sorted(
        results_by_hash.values(),
        key=lambda r: (-(r.get("year") or 0), -(r.get("cited_by_count") or 0), r["study_id"]),
    )
    _save_jsonl_checkpoint(ordered_results, staging_path)
    logger.info(
        "Extraction complete: total=%d, newly_processed=%d, ollama_processed=%d",
        len(ordered_results),
        processed_new,
        ollama_processed,
    )
    return ordered_results


def run_spark_extraction(
    mode: str = "auto",
    ollama_limit: int | None = None,
    max_total: int | None = None,
    checkpoint_interval: int = 25,
) -> dict[str, int]:
    """Read Silver candidates Delta table, run incremental extraction, upsert into Delta table."""
    from pyspark.sql import types as T
    from spark.session import build_spark_session, delta_table_exists, silver_path, upsert_delta

    spark = build_spark_session("BPD-Silver-Structured-Extraction")
    try:
        candidates_path = silver_path("clinical_evidence_candidates")
        outcomes_raw_path = silver_path("treatment_outcomes_raw")
        staging_path = get_silver_dir() / "_staging" / "treatment_outcomes_raw.jsonl"

        candidates_df = spark.read.format("delta").load(str(candidates_path))
        candidates = [row.asDict(recursive=True) for row in candidates_df.collect()]

        # Seed staging cache from existing Delta table if present (ensures Delta idempotency)
        if delta_table_exists(spark, outcomes_raw_path) and not staging_path.exists():
            existing_rows = [
                row.asDict(recursive=True)
                for row in spark.read.format("delta").load(str(outcomes_raw_path)).collect()
            ]
            _save_jsonl_checkpoint(existing_rows, staging_path)

        extracted = run_extraction(
            candidates=candidates,
            output_jsonl_path=staging_path,
            mode=mode,
            ollama_limit=ollama_limit,
            max_total=max_total,
            checkpoint_interval=checkpoint_interval,
        )

        schema = T.StructType(
            [
                T.StructField("study_id", T.StringType(), False),
                T.StructField("source", T.StringType(), False),
                T.StructField("abstract_hash", T.StringType(), False),
                T.StructField("title", T.StringType(), False),
                T.StructField("year", T.IntegerType(), True),
                T.StructField("country", T.StringType(), True),
                T.StructField("country_iso3", T.StringType(), True),
                T.StructField("study_design", T.StringType(), False),
                T.StructField("therapy_id", T.StringType(), False),
                T.StructField("comparator", T.StringType(), True),
                T.StructField("sample_size", T.IntegerType(), True),
                T.StructField("outcome_domain", T.StringType(), False),
                T.StructField("result_direction", T.StringType(), False),
                T.StructField("reported_metric", T.StringType(), False),
                T.StructField("evidence_quote", T.StringType(), False),
                T.StructField("original_abstract", T.StringType(), False),
                T.StructField("extraction_method", T.StringType(), False),
                T.StructField("extraction_model", T.StringType(), False),
                T.StructField("extracted_at", T.StringType(), False),
                T.StructField("url", T.StringType(), False),
                T.StructField("doi", T.StringType(), True),
                T.StructField("cited_by_count", T.IntegerType(), False),
            ]
        )

        df = spark.createDataFrame(extracted, schema=schema)
        upsert_delta(spark, df, outcomes_raw_path, merge_key="abstract_hash")
        return {"candidates": len(candidates), "extracted": len(extracted)}
    finally:
        spark.stop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Run structured BPD clinical outcome extraction")
    parser.add_argument("--mode", choices=["auto", "ollama", "deterministic"], default="auto")
    parser.add_argument("--ollama-limit", "--limit", dest="ollama_limit", type=int, default=None)
    parser.add_argument("--max-total", type=int, default=None)
    parser.add_argument("--checkpoint-interval", type=int, default=25)
    args = parser.parse_args()
    stats = run_spark_extraction(
        mode=args.mode,
        ollama_limit=args.ollama_limit,
        max_total=args.max_total,
        checkpoint_interval=args.checkpoint_interval,
    )
    logger.info("Structured extraction summary: %s", stats)


if __name__ == "__main__":
    main()
