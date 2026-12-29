"""Strict Pydantic schemas for structured BPD clinical outcome extraction.

Closed enums strictly mirror ``pipeline/config/clinical_taxonomy.json`` and
``docs/DATA_CONTRACT.md`` so Ollama structured outputs and deterministic
clinical parser outputs obey identical contracts.
"""

from __future__ import annotations

from typing import Any, Literal

ResultDirection = Literal[
    "significant_improvement",
    "partial_improvement",
    "no_difference",
    "inconclusive",
]

StudyDesign = Literal[
    "Meta-Analysis",
    "RCT",
    "Longitudinal Cohort",
    "Interventional Trial",
]

ExtractionMethod = Literal[
    "ollama_qwen",
    "deterministic_clinical_parser",
]

VALID_RESULT_DIRECTIONS: tuple[str, ...] = (
    "significant_improvement",
    "partial_improvement",
    "no_difference",
    "inconclusive",
)

VALID_STUDY_DESIGNS: tuple[str, ...] = (
    "Meta-Analysis",
    "RCT",
    "Longitudinal Cohort",
    "Interventional Trial",
)

try:
    from pydantic import BaseModel, ConfigDict, Field, field_validator

    class ExtractedOutcome(BaseModel):
        """Strict structured output contract requested from Ollama / deterministic parser."""

        model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

        therapy_id: str = Field(
            ...,
            description="Canonical therapy ID from clinical_taxonomy.json (or 'Other').",
        )
        comparator: str | None = Field(
            default=None,
            description="Comparator arm (e.g., TAU, Waitlist, GPM, Active Control) if reported.",
        )
        sample_size: int | None = Field(
            default=None,
            ge=1,
            le=500000,
            description="Total study participants (or null if not explicitly reported).",
        )
        outcome_domain: str = Field(
            ...,
            description="Primary clinical outcome domain ID from clinical_taxonomy.json.",
        )
        result_direction: ResultDirection = Field(
            ...,
            description="Closed enum summarizing observed clinical direction.",
        )
        reported_metric: str = Field(
            ...,
            min_length=3,
            max_length=280,
            description="Concise factual summary of the reported outcome metric/finding.",
        )
        evidence_quote: str = Field(
            ...,
            min_length=15,
            max_length=800,
            description="Verbatim literal substring copied directly from the study abstract.",
        )

        @field_validator("sample_size", mode="before")
        @classmethod
        def _coerce_sample_size(cls, value: Any) -> int | None:
            if value is None or value == "":
                return None
            try:
                parsed = int(value)
            except (TypeError, ValueError):
                return None
            if 1 <= parsed <= 500000:
                return parsed
            return None

    class ExtractionResult(BaseModel):
        """Complete Silver record combining study metadata with extracted clinical outcome."""

        model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

        study_id: str
        source: str
        abstract_hash: str
        title: str
        year: int | None = None
        country: str | None = None
        country_iso3: str | None = None
        study_design: StudyDesign
        therapy_id: str
        comparator: str | None = None
        sample_size: int | None = Field(default=None, ge=1, le=500000)
        outcome_domain: str
        result_direction: ResultDirection
        reported_metric: str
        evidence_quote: str
        original_abstract: str
        extraction_method: ExtractionMethod
        extraction_model: str
        extracted_at: str
        url: str
        doi: str | None = None
        cited_by_count: int = 0

except ImportError:  # pragma: no cover - bare host fallback without pydantic installed
    from dataclasses import asdict, dataclass

    @dataclass
    class ExtractedOutcome:  # type: ignore[no-redef]
        therapy_id: str
        outcome_domain: str
        result_direction: str
        reported_metric: str
        evidence_quote: str
        comparator: str | None = None
        sample_size: int | None = None

        def __post_init__(self) -> None:
            if self.result_direction not in VALID_RESULT_DIRECTIONS:
                raise ValueError(f"Invalid result_direction: {self.result_direction}")
            if self.sample_size is not None:
                try:
                    n = int(self.sample_size)
                    self.sample_size = n if 1 <= n <= 500000 else None
                except (TypeError, ValueError):
                    self.sample_size = None
            if not self.evidence_quote or len(self.evidence_quote.strip()) < 15:
                raise ValueError("evidence_quote must be at least 15 characters")

        def model_dump(self) -> dict[str, Any]:
            return asdict(self)

        @classmethod
        def model_validate(cls, data: dict[str, Any]) -> "ExtractedOutcome":
            allowed = {
                "therapy_id",
                "comparator",
                "sample_size",
                "outcome_domain",
                "result_direction",
                "reported_metric",
                "evidence_quote",
            }
            filtered = {k: v for k, v in data.items() if k in allowed}
            return cls(**filtered)

        @classmethod
        def model_json_schema(cls) -> dict[str, Any]:
            return build_ollama_json_schema(
                therapy_ids=["DBT", "MBT", "Schema Therapy", "TFP", "GPM", "STEPPS", "CBT & ACT", "Digital & Blended", "Pharmacotherapy", "Other"],
                outcome_domain_ids=[
                    "remission",
                    "self_harm_suicidality",
                    "symptom_severity",
                    "emotion_regulation",
                    "interpersonal_functioning",
                    "quality_of_life",
                    "hospitalization_crisis",
                ],
                result_directions=list(VALID_RESULT_DIRECTIONS),
            )

    @dataclass
    class ExtractionResult:  # type: ignore[no-redef]
        study_id: str
        source: str
        abstract_hash: str
        title: str
        study_design: str
        therapy_id: str
        outcome_domain: str
        result_direction: str
        reported_metric: str
        evidence_quote: str
        original_abstract: str
        extraction_method: str
        extraction_model: str
        extracted_at: str
        url: str
        year: int | None = None
        country: str | None = None
        country_iso3: str | None = None
        comparator: str | None = None
        sample_size: int | None = None
        doi: str | None = None
        cited_by_count: int = 0

        def model_dump(self) -> dict[str, Any]:
            return asdict(self)


def build_ollama_json_schema(
    therapy_ids: list[str],
    outcome_domain_ids: list[str],
    result_directions: list[str],
) -> dict[str, Any]:
    """Build a strict JSON Schema constraining Ollama structured output to taxonomy enums."""
    enum_therapies = list(dict.fromkeys([*therapy_ids, "Other"]))
    return {
        "type": "object",
        "properties": {
            "therapy_id": {"type": "string", "enum": enum_therapies},
            "comparator": {"type": ["string", "null"]},
            "sample_size": {"type": ["integer", "null"], "minimum": 1, "maximum": 500000},
            "outcome_domain": {"type": "string", "enum": outcome_domain_ids},
            "result_direction": {"type": "string", "enum": result_directions},
            "reported_metric": {"type": "string"},
            "evidence_quote": {"type": "string"},
        },
        "required": [
            "therapy_id",
            "comparator",
            "sample_size",
            "outcome_domain",
            "result_direction",
            "reported_metric",
            "evidence_quote",
        ],
        "additionalProperties": False,
    }
