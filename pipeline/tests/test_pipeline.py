"""Unit tests for the Global BPD Evidence & Hope Observatory data engineering pipeline.

Runnable via ``pytest pipeline/tests -v`` (standard) or ``python3 -m unittest``
in minimal environments without third-party test runners installed.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from config import load_clinical_taxonomy, load_longitudinal_benchmarks, resolve_country
from extraction.schemas import ExtractedOutcome
from extraction.ollama_extractor import (
    classify_study_design,
    deterministic_clinical_parser,
    normalize_outcome_domain,
    normalize_therapy,
    run_extraction,
)
from ingestion.clinicaltrials import parse_study
from ingestion.openalex import parse_work, reconstruct_abstract
from ingestion.pubmed import parse_pubmed_xml
from ingestion.who_gho import parse_country_dimension, select_latest_indicator_values
from spark.gold_aggregate import build_gold_payloads, export_gold_json_files
from spark.silver_quality_gate import (
    apply_quality_gate_batch,
    evaluate_quality_gate,
    verify_evidence_quote,
)
from spark.silver_transform import pivot_who_mental_health, unify_and_normalize_records


class TestIngestionParsers(unittest.TestCase):
    """Tests for OpenAlex, PubMed, ClinicalTrials.gov, and WHO GHO parsers."""

    def test_openalex_inverted_index_reconstruction(self) -> None:
        inv = {
            "Dialectical": [0],
            "behavior": [1],
            "therapy": [2, 8],
            "significantly": [3],
            "reduced": [4],
            "self-harm": [5],
            "compared": [6],
            "with": [7],
            "as": [9],
            "usual.": [10],
        }
        reconstructed = reconstruct_abstract(inv)
        self.assertEqual(
            reconstructed,
            "Dialectical behavior therapy significantly reduced self-harm compared with therapy as usual.",
        )
        self.assertEqual(reconstruct_abstract(None), "")
        self.assertEqual(reconstruct_abstract({}), "")

    def test_openalex_parse_work(self) -> None:
        raw = {
            "id": "https://openalex.org/W123456789",
            "doi": "https://doi.org/10.1001/JAMA.2021.0001",
            "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/33445566"},
            "display_name": "Mentalization-Based Treatment for BPD: A Randomized Trial",
            "publication_year": 2021,
            "type": "article",
            "cited_by_count": 42,
            "primary_location": {"source": {"display_name": "JAMA Psychiatry"}},
            "authorships": [
                {"countries": ["GB"], "institutions": [{"country_code": "GB"}]},
                {"countries": ["NL"], "institutions": [{"country_code": "NL"}]},
            ],
            "concepts": [{"display_name": "Borderline personality disorder"}],
            "abstract_inverted_index": {"Patients": [0], "improved": [1], "significantly.": [2]},
        }
        parsed = parse_work(raw, fetched_at="2026-12-29T00:00:00Z")
        assert parsed is not None
        self.assertEqual(parsed["openalex_id"], "W123456789")
        self.assertEqual(parsed["doi"], "10.1001/jama.2021.0001")
        self.assertEqual(parsed["pmid"], "33445566")
        self.assertEqual(parsed["countries"], ["GB", "NL"])
        self.assertEqual(parsed["abstract"], "Patients improved significantly.")

    def test_pubmed_xml_parsing(self) -> None:
        xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
        <PubmedArticleSet>
          <PubmedArticle>
            <MedlineCitation>
              <PMID>29876543</PMID>
              <Article>
                <Journal>
                  <JournalIssue><PubDate><Year>2022</Year></PubDate></JournalIssue>
                  <Title>American Journal of Psychiatry</Title>
                </Journal>
                <ArticleTitle>Dialectical Behavior Therapy vs <i>GPM</i> in BPD</ArticleTitle>
                <Abstract>
                  <AbstractText Label="BACKGROUND">Borderline personality disorder is treatable.</AbstractText>
                  <AbstractText Label="RESULTS">In this randomized controlled trial (N = 180), DBT significantly reduced self-harm episodes compared with TAU.</AbstractText>
                </Abstract>
                <AuthorList>
                  <Author>
                    <AffiliationInfo>
                      <Affiliation>Department of Psychiatry, University of Toronto, Canada.</Affiliation>
                    </AffiliationInfo>
                  </Author>
                </AuthorList>
                <PublicationTypeList>
                  <PublicationType>Randomized Controlled Trial</PublicationType>
                </PublicationTypeList>
              </Article>
              <MedlineJournalInfo><Country>United States</Country></MedlineJournalInfo>
              <MeshHeadingList>
                <MeshHeading><DescriptorName>Borderline Personality Disorder</DescriptorName></MeshHeading>
              </MeshHeadingList>
            </MedlineCitation>
            <PubmedData>
              <ArticleIdList>
                <ArticleId IdType="doi">10.1176/appi.ajp.2022.00123</ArticleId>
              </ArticleIdList>
            </PubmedData>
          </PubmedArticle>
        </PubmedArticleSet>
        """
        articles = parse_pubmed_xml(xml_sample, fetched_at="2026-12-29T00:00:00Z")
        self.assertEqual(len(articles), 1)
        art = articles[0]
        self.assertEqual(art["pmid"], "29876543")
        self.assertEqual(art["doi"], "10.1176/appi.ajp.2022.00123")
        self.assertEqual(art["publication_year"], 2022)
        self.assertIn("BACKGROUND:", art["abstract"])
        self.assertIn("RESULTS:", art["abstract"])
        self.assertIn("GPM", art["title"])
        self.assertEqual(art["publication_types"], ["Randomized Controlled Trial"])
        self.assertEqual(resolve_country(art["country_hint"]).iso3, "CAN")

    def test_clinicaltrials_parse_study(self) -> None:
        raw_ct = {
            "hasResults": True,
            "protocolSection": {
                "identificationModule": {
                    "nctId": "NCT04567890",
                    "briefTitle": "Schema Therapy vs TAU for Borderline Personality Disorder",
                },
                "statusModule": {
                    "overallStatus": "RECRUITING",
                    "startDateStruct": {"date": "2023-05-01"},
                },
                "designModule": {
                    "studyType": "INTERVENTIONAL",
                    "designInfo": {"allocation": "RANDOMIZED"},
                    "enrollmentInfo": {"count": 150},
                },
                "conditionsModule": {"conditions": ["Borderline Personality Disorder"]},
                "armsInterventionsModule": {
                    "interventions": [{"type": "BEHAVIORAL", "name": "Group Schema Therapy"}]
                },
                "outcomesModule": {
                    "primaryOutcomes": [{"measure": "BPDSI-IV Total Score", "timeFrame": "12 months"}]
                },
                "contactsLocationsModule": {
                    "locations": [{"country": "Netherlands"}, {"country": "Germany"}]
                },
                "descriptionModule": {
                    "briefSummary": "This randomized trial evaluates group schema therapy for BPD severity."
                },
            },
        }
        parsed = parse_study(raw_ct, fetched_at="2026-12-29T00:00:00Z")
        assert parsed is not None
        self.assertEqual(parsed["nct_id"], "NCT04567890")
        self.assertEqual(parsed["start_year"], 2023)
        self.assertEqual(parsed["enrollment"], 150)
        self.assertEqual(parsed["countries"], ["Germany", "Netherlands"])
        self.assertTrue(parsed["has_results"])

    def test_who_gho_latest_selection_and_pivot(self) -> None:
        dim = parse_country_dimension(
            {
                "value": [
                    {"Code": "BRA", "Title": "Brazil", "ParentCode": "AMR"},
                    {"Code": "USA", "Title": "United States of America", "ParentCode": "AMR"},
                ]
            }
        )
        mh6_rows = [
            {"SpatialDimType": "COUNTRY", "SpatialDim": "BRA", "TimeDim": 2014, "NumericValue": 3.1},
            {"SpatialDimType": "COUNTRY", "SpatialDim": "BRA", "TimeDim": 2017, "NumericValue": 3.68},
            {"SpatialDimType": "REGION", "SpatialDim": "AMR", "TimeDim": 2017, "NumericValue": 5.0},
        ]
        mh8_rows = [
            {"SpatialDimType": "COUNTRY", "SpatialDim": "BRA", "TimeDim": 2017, "NumericValue": 12.4},
        ]
        selected = select_latest_indicator_values("MH_6", "psychiatrists_per_100k", mh6_rows, dim) + (
            select_latest_indicator_values("MH_8", "psychologists_per_100k", mh8_rows, dim)
        )
        pivoted = pivot_who_mental_health(selected)
        self.assertEqual(len(pivoted), 1)
        self.assertEqual(pivoted[0]["iso3"], "BRA")
        self.assertEqual(pivoted[0]["psychiatrists_per_100k"], 3.68)
        self.assertEqual(pivoted[0]["psychologists_per_100k"], 12.4)
        self.assertEqual(pivoted[0]["mental_health_workforce_per_100k"], 16.08)
        self.assertEqual(pivoted[0]["who_data_year"], 2017)


class TestTaxonomyAndExtraction(unittest.TestCase):
    """Tests for taxonomy normalization, deterministic parser, and incremental hashing."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.taxonomy = load_clinical_taxonomy()

    def test_taxonomy_normalization(self) -> None:
        self.assertEqual(
            normalize_therapy("A trial of Dialectical Behavior Therapy skills training", self.taxonomy),
            "DBT",
        )
        self.assertEqual(
            normalize_therapy("Mentalization-based treatment for adolescents with BPD", self.taxonomy),
            "MBT",
        )
        self.assertEqual(
            normalize_therapy("Group Schema-Focused Psychotherapy in outpatient care", self.taxonomy),
            "Schema Therapy",
        )
        self.assertEqual(
            normalize_therapy("Smartphone-based blended care intervention for BPD", self.taxonomy),
            "Digital & Blended",
        )
        self.assertEqual(
            normalize_outcome_domain(
                "Primary outcome was non-suicidal self-injury and suicide attempts.", self.taxonomy
            ),
            "self_harm_suicidality",
        )
        self.assertEqual(
            classify_study_design(
                "A systematic review and meta-analysis of psychotherapies for BPD", self.taxonomy
            ),
            "Meta-Analysis",
        )

    def test_deterministic_parser_and_incremental_skip(self) -> None:
        abstract = (
            "BACKGROUND: Dialectical behavior therapy is widely studied in borderline personality disorder. "
            "METHODS: We randomly assigned 120 adults with BPD to DBT or treatment as usual (TAU). "
            "RESULTS: DBT significantly reduced non-suicidal self-injury and suicide attempts (p < 0.001)."
        )
        candidate = {
            "study_id": "PMID:999001",
            "source": "pubmed",
            "abstract_hash": "hash_abc123",
            "title": "Dialectical Behavior Therapy vs TAU for BPD Self-Harm",
            "abstract": abstract,
            "year": 2023,
            "country": "Canada",
            "country_iso3": "CAN",
            "study_design": "RCT",
            "therapy_id": "DBT",
            "url": "https://pubmed.ncbi.nlm.nih.gov/999001/",
            "doi": "10.1000/test.999001",
            "cited_by_count": 15,
        }
        parsed = deterministic_clinical_parser(candidate, self.taxonomy)
        self.assertEqual(parsed.therapy_id, "DBT")
        self.assertEqual(parsed.sample_size, 120)
        self.assertEqual(parsed.comparator, "Treatment as Usual (TAU)")
        self.assertEqual(parsed.outcome_domain, "self_harm_suicidality")
        self.assertEqual(parsed.result_direction, "significant_improvement")
        # Verbatim provenance check
        self.assertIn(parsed.evidence_quote, abstract)

        # Verify incremental caching by abstract_hash
        with tempfile.TemporaryDirectory() as tmpdir:
            staging = Path(tmpdir) / "outcomes.jsonl"
            first_run = run_extraction(
                candidates=[candidate],
                output_jsonl_path=staging,
                mode="deterministic",
                taxonomy=self.taxonomy,
            )
            self.assertEqual(len(first_run), 1)
            ts_first = first_run[0]["extracted_at"]

            second_run = run_extraction(
                candidates=[candidate],
                output_jsonl_path=staging,
                mode="deterministic",
                taxonomy=self.taxonomy,
            )
            self.assertEqual(len(second_run), 1)
            self.assertEqual(second_run[0]["extracted_at"], ts_first)

    def test_deterministic_parser_no_difference(self) -> None:
        abstract = (
            "In this randomized trial of 90 patients receiving olanzapine versus placebo, "
            "there was no statistically significant difference in core BPD symptom severity."
        )
        candidate = {
            "study_id": "PMID:999002",
            "source": "pubmed",
            "title": "Olanzapine vs Placebo in BPD",
            "abstract": abstract,
            "study_design": "RCT",
        }
        parsed = deterministic_clinical_parser(candidate, self.taxonomy)
        self.assertEqual(parsed.therapy_id, "Pharmacotherapy")
        self.assertEqual(parsed.result_direction, "no_difference")

    def test_deterministic_parser_active_comparator_equivalence(self) -> None:
        abstract = (
            "In this randomized controlled trial (N = 180) comparing Dialectical Behavior Therapy "
            "versus General Psychiatric Management (GPM), both treatments showed significant "
            "reductions in self-harm and BPD symptom severity with comparable efficacy."
        )
        candidate = {
            "study_id": "PMID:999003",
            "source": "pubmed",
            "title": "DBT vs GPM Randomized Controlled Trial",
            "abstract": abstract,
            "study_design": "RCT",
        }
        parsed = deterministic_clinical_parser(candidate, self.taxonomy)
        self.assertEqual(parsed.therapy_id, "DBT")
        self.assertEqual(parsed.result_direction, "significant_improvement")

    def test_ollama_limit_switches_to_deterministic_without_truncating(self) -> None:
        candidates = [
            {
                "study_id": f"PMID:88800{i}",
                "source": "pubmed",
                "abstract_hash": f"hash_88800{i}",
                "title": f"DBT Trial {i}",
                "abstract": (
                    f"In randomized trial {i} (N = 100), Dialectical Behavior Therapy "
                    "significantly reduced self-harm episodes compared with TAU."
                ),
                "year": 2024,
                "country": "United States",
                "country_iso3": "USA",
                "study_design": "RCT",
                "therapy_id": "DBT",
                "url": f"https://pubmed.ncbi.nlm.nih.gov/88800{i}/",
                "doi": f"10.1000/test.88800{i}",
                "cited_by_count": 10,
            }
            for i in range(3)
        ]
        mock_outcome = ExtractedOutcome(
            therapy_id="DBT",
            comparator="Treatment as Usual (TAU)",
            sample_size=100,
            outcome_domain="self_harm_suicidality",
            result_direction="significant_improvement",
            reported_metric="Significant reduction in self-harm",
            evidence_quote="Dialectical Behavior Therapy significantly reduced self-harm episodes compared with TAU.",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            staging = Path(tmpdir) / "outcomes.jsonl"
            # Seed a stale hash not in current candidates to verify cache pruning
            staging.write_text(
                json.dumps({"abstract_hash": "stale_hash_removed", "study_id": "PMID:OLD"}) + "\n",
                encoding="utf-8",
            )
            with (
                mock.patch("extraction.ollama_extractor.check_ollama_available", return_value=True),
                mock.patch("extraction.ollama_extractor.extract_with_ollama", return_value=mock_outcome) as m_ollama,
            ):
                results = run_extraction(
                    candidates=candidates,
                    output_jsonl_path=staging,
                    mode="auto",
                    ollama_limit=1,
                    max_total=None,
                    taxonomy=self.taxonomy,
                )

            # Exactly 1 Ollama call, ALL 3 candidates extracted (no truncation!), stale hash pruned
            self.assertEqual(m_ollama.call_count, 1)
            self.assertEqual(len(results), 3)
            methods = [r["extraction_method"] for r in results]
            self.assertEqual(methods.count("ollama_qwen"), 1)
            self.assertEqual(methods.count("deterministic_clinical_parser"), 2)
            self.assertNotIn("stale_hash_removed", {r["abstract_hash"] for r in results})

    def test_pubmed_affiliation_country_no_journal_fallback(self) -> None:
        # US state + ZIP affiliation resolves to USA; missing affiliation does NOT fall back to journal_country
        self.assertEqual(resolve_country("McLean Hospital, Belmont, MA 02478.").iso3, "USA")
        self.assertEqual(resolve_country("Department of Psychiatry, Maastricht, Netherlands.").iso3, "NLD")

        pubmed_rows = [
            {
                "pmid": "777001",
                "doi": "10.1000/test.777001",
                "title": "MBT Randomized Controlled Trial",
                "abstract": "This randomized controlled trial evaluated Mentalization-Based Treatment for BPD symptom severity.",
                "publication_year": 2023,
                "publication_types": ["Randomized Controlled Trial"],
                "mesh_terms": ["Borderline Personality Disorder"],
                "affiliations": [],
                "country_hint": None,
                "journal_country": "Netherlands",  # Publisher HQ must NOT be attributed as study country
                "url": "https://pubmed.ncbi.nlm.nih.gov/777001/",
            }
        ]
        unified, _ = unify_and_normalize_records(pubmed_rows, [], [], self.taxonomy)
        self.assertIsNone(unified[0]["country_iso3"])
        self.assertIsNone(unified[0]["country"])


class TestQualityGate(unittest.TestCase):
    """Tests for quote verification and quarantine routing."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.taxonomy = load_clinical_taxonomy()
        cls.valid_therapies = {t["therapy_id"] for t in cls.taxonomy["therapies"]} | {"Other"}
        cls.valid_domains = {d["domain_id"] for d in cls.taxonomy["outcome_domains"]}
        cls.valid_directions = set(cls.taxonomy["result_directions"])

    def test_verify_evidence_quote_literal_and_hallucinated(self) -> None:
        abstract = (
            "In this randomized controlled trial, Dialectical Behavior Therapy was superior to TAU "
            "and significantly reduced self-harm episodes and psychiatric hospitalizations at 12-month follow-up."
        )
        ok_exact, score_exact = verify_evidence_quote(
            "Dialectical Behavior Therapy was superior to TAU and significantly reduced self-harm episodes",
            abstract,
        )
        self.assertTrue(ok_exact)
        self.assertEqual(score_exact, 1.0)

        # Hallucinated quote fabricated by an LLM MUST FAIL
        ok_hallucinated, score_hallucinated = verify_evidence_quote(
            "Patients achieved a 99% cure rate within two weeks of medication monotherapy.",
            abstract,
        )
        self.assertFalse(ok_hallucinated)
        self.assertLess(score_hallucinated, 0.90)

        # Word-swapped claim inverting treatment vs comparator MUST FAIL (C3)
        ok_swapped, _ = verify_evidence_quote(
            "TAU was superior to Dialectical Behavior Therapy",
            abstract,
        )
        self.assertFalse(ok_swapped)

        # Negated claim flipping clinical direction MUST FAIL (C3)
        ok_negated, _ = verify_evidence_quote(
            "Dialectical Behavior Therapy did not significantly reduce self-harm episodes",
            abstract,
        )
        self.assertFalse(ok_negated)

    def test_quality_gate_quarantines_swapped_and_negated_quotes(self) -> None:
        abstract = (
            "In this RCT, DBT was superior to TAU and significantly reduced self-harm episodes."
        )
        swapped = {
            "study_id": "PMID:SWAP1",
            "therapy_id": "DBT",
            "outcome_domain": "self_harm_suicidality",
            "result_direction": "no_difference",
            "sample_size": 100,
            "evidence_quote": "TAU was superior to DBT and significantly reduced self-harm episodes.",
            "original_abstract": abstract,
            "extraction_method": "ollama_qwen",
        }
        negated = {
            "study_id": "PMID:NEG1",
            "therapy_id": "DBT",
            "outcome_domain": "self_harm_suicidality",
            "result_direction": "no_difference",
            "sample_size": 100,
            "evidence_quote": "DBT was not superior to TAU and did not significantly reduce self-harm episodes.",
            "original_abstract": abstract,
            "extraction_method": "ollama_qwen",
        }
        verified, quarantined, _ = apply_quality_gate_batch(
            [swapped, negated], total_candidates=2, taxonomy=self.taxonomy
        )
        self.assertEqual(len(verified), 0)
        self.assertEqual(len(quarantined), 2)
        for rec in quarantined:
            self.assertIn("unverified_evidence_quote", rec["dq_failure_reasons"])

    def test_quality_gate_quarantines_bad_records(self) -> None:
        good_rec = {
            "study_id": "PMID:1",
            "therapy_id": "MBT",
            "outcome_domain": "remission",
            "result_direction": "significant_improvement",
            "sample_size": 134,
            "evidence_quote": "MBT achieved sustained symptomatic remission at 18 months.",
            "original_abstract": "Methods: 134 patients. Results: MBT achieved sustained symptomatic remission at 18 months.",
            "extraction_method": "ollama_qwen",
        }
        bad_hallucinated = {
            "study_id": "PMID:2",
            "therapy_id": "DBT",
            "outcome_domain": "self_harm_suicidality",
            "result_direction": "significant_improvement",
            "sample_size": 9999999,  # Out of bounds
            "evidence_quote": "Completely fabricated sentence never written in the abstract.",
            "original_abstract": "This paper examined emotion regulation in borderline personality disorder.",
            "extraction_method": "ollama_qwen",
        }
        bad_enum = {
            "study_id": "PMID:3",
            "therapy_id": "NON_EXISTENT_THERAPY",
            "outcome_domain": "symptom_severity",
            "result_direction": "miracle_cure",
            "sample_size": 50,
            "evidence_quote": "Symptoms improved slightly over six months of outpatient therapy.",
            "original_abstract": "Results: Symptoms improved slightly over six months of outpatient therapy.",
            "extraction_method": "deterministic_clinical_parser",
        }

        verified, quarantined, metrics = apply_quality_gate_batch(
            [good_rec, bad_hallucinated, bad_enum],
            total_candidates=3,
            taxonomy=self.taxonomy,
        )
        self.assertEqual(len(verified), 1)
        self.assertEqual(len(quarantined), 2)
        self.assertEqual(metrics["quote_verified_count"], 1)
        self.assertEqual(metrics["quarantined_count"], 2)
        self.assertEqual(metrics["ollama_qwen_count"], 2)
        self.assertEqual(metrics["deterministic_parser_count"], 1)

        bad_checked = evaluate_quality_gate(
            bad_hallucinated, self.valid_therapies, self.valid_domains, self.valid_directions
        )
        self.assertFalse(bad_checked["dq_passed"])
        self.assertIn("unverified_evidence_quote", bad_checked["dq_failure_reasons"])
        self.assertTrue(
            any(r.startswith("sample_size_out_of_bounds") for r in bad_checked["dq_failure_reasons"])
        )


class TestGoldExportDataContract(unittest.TestCase):
    """End-to-end Gold JSON contract validation against docs/DATA_CONTRACT.md."""

    def test_gold_payloads_match_data_contract(self) -> None:
        taxonomy = load_clinical_taxonomy()
        benchmarks = load_longitudinal_benchmarks()

        pubmed_rows = [
            {
                "pmid": "11122233",
                "doi": "10.1000/bpd.dbt.2023",
                "title": "Dialectical Behavior Therapy Randomized Controlled Trial in BPD",
                "abstract": (
                    "BACKGROUND: BPD is treatable with structured psychotherapy. "
                    "METHODS: 180 adults were randomly assigned to Dialectical Behavior Therapy or TAU. "
                    "RESULTS: DBT significantly reduced self-harm and suicidal behavior compared with TAU (p < 0.001)."
                ),
                "publication_year": 2023,
                "publication_types": ["Randomized Controlled Trial"],
                "mesh_terms": ["Borderline Personality Disorder"],
                "country_hint": "University of Washington, Seattle, United States",
                "url": "https://pubmed.ncbi.nlm.nih.gov/11122233/",
            }
        ]
        openalex_rows = [
            {
                "openalex_id": "W987654321",
                "doi": "10.1000/bpd.mbt.2022",
                "pmid": None,
                "title": "Mentalization-Based Treatment Meta-Analysis for BPD Remission",
                "publication_year": 2022,
                "work_type": "review",
                "cited_by_count": 78,
                "countries": ["GB", "DK"],
                "concepts": ["Borderline personality disorder", "Mentalization"],
                "abstract": (
                    "This systematic review and meta-analysis pooled 18 clinical trials (N = 1420) of "
                    "Mentalization-Based Treatment. MBT significantly improved symptomatic remission and recovery."
                ),
                "url": "https://doi.org/10.1000/bpd.mbt.2022",
            }
        ]
        ct_rows = [
            {
                "nct_id": "NCT09998888",
                "title": "Schema Therapy Clinical Trial in Brazil and Netherlands",
                "overall_status": "RECRUITING",
                "study_type": "INTERVENTIONAL",
                "allocation": "RANDOMIZED",
                "start_year": 2024,
                "enrollment": 160,
                "intervention_names": ["Schema Therapy"],
                "primary_outcome_measures": ["BPD Symptom Severity (BPDSI)"],
                "countries": ["Brazil", "Netherlands"],
                "brief_summary": (
                    "This randomized clinical trial will evaluate group Schema Therapy for reducing "
                    "borderline personality disorder symptom severity across outpatient clinics."
                ),
                "url": "https://clinicaltrials.gov/study/NCT09998888",
            }
        ]
        who_rows = [
            {
                "iso3": "BRA",
                "country_name": "Brazil",
                "who_region": "Americas",
                "indicator_code": "MH_6",
                "year": 2017,
                "value": 3.68,
            },
            {
                "iso3": "BRA",
                "country_name": "Brazil",
                "who_region": "Americas",
                "indicator_code": "MH_7",
                "year": 2017,
                "value": 2.15,
            },
            {
                "iso3": "BRA",
                "country_name": "Brazil",
                "who_region": "Americas",
                "indicator_code": "MH_8",
                "year": 2017,
                "value": 12.40,
            },
            {
                "iso3": "USA",
                "country_name": "United States of America",
                "who_region": "Americas",
                "indicator_code": "MH_6",
                "year": 2017,
                "value": 10.54,
            },
            {
                "iso3": "ZZZ",
                "country_name": "Unknown Territory",
                "who_region": "Other",
                "indicator_code": "MH_6",
                "year": 2017,
                "value": 1.0,
            },
        ]

        unified, candidates = unify_and_normalize_records(
            pubmed_rows, openalex_rows, ct_rows, taxonomy
        )
        who_pivoted = pivot_who_mental_health(who_rows)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            raw_outcomes = run_extraction(
                candidates,
                output_jsonl_path=tmp / "raw_outcomes.jsonl",
                mode="deterministic",
                taxonomy=taxonomy,
            )
            verified, quarantined, dq_metrics = apply_quality_gate_batch(
                raw_outcomes, total_candidates=len(candidates), taxonomy=taxonomy
            )
            self.assertEqual(len(quarantined), 0)
            # Only published studies (PubMed + OpenAlex) enter efficacy extraction;
            # recruiting ClinicalTrials protocols without results stay tracked in global_clinical_trials.
            self.assertEqual(len(verified), 2)

            payloads = build_gold_payloads(
                publications=unified,
                verified_outcomes=verified,
                clinical_trials=ct_rows,
                who_access=who_pivoted,
                dq_metrics=dq_metrics,
                taxonomy=taxonomy,
                benchmarks=benchmarks,
                sources_manifest=[
                    {
                        "id": "pubmed",
                        "name": "NCBI PubMed E-utilities",
                        "url": "https://pubmed.ncbi.nlm.nih.gov",
                        "records_ingested": 1,
                        "last_fetched": "2026-12-29T00:00:00Z",
                    }
                ],
            )
            written = export_gold_json_files(payloads, output_dir=tmp / "gold_json")
            self.assertEqual(len(written), 7)

            # Validate exact 7 filenames
            expected_files = {
                "metadata.json",
                "overview_kpis.json",
                "therapy_efficacy.json",
                "evidence_timeline.json",
                "global_landscape.json",
                "longitudinal_benchmarks.json",
                "study_explorer.json",
            }
            self.assertEqual({p.name for p in written}, expected_files)

            # Validate overview_kpis dynamic benchmark values & verified DOI
            kpis = json.loads((tmp / "gold_json" / "overview_kpis.json").read_text(encoding="utf-8"))
            bench_kpi = kpis["longitudinal_remission_benchmark"]
            self.assertEqual(bench_kpi["two_year_remission_pct"], 34.5)
            self.assertEqual(bench_kpi["six_year_remission_pct"], 68.6)
            self.assertEqual(bench_kpi["ten_year_remission_pct"], 93.0)
            self.assertEqual(bench_kpi["doi"], "10.1176/appi.ajp.2011.11101550")
            self.assertEqual(kpis["active_recruiting_trials"], 1)

            # Validate therapy_efficacy schema & aligned decisive positive_rate_pct (M5)
            te = json.loads((tmp / "gold_json" / "therapy_efficacy.json").read_text(encoding="utf-8"))
            self.assertIn("therapies", te)
            self.assertIn("outcome_domains", te)
            dbt_entry = next(t for t in te["therapies"] if t["therapy_id"] == "DBT")
            self.assertEqual(dbt_entry["total_studies"], 1)
            self.assertEqual(dbt_entry["rct_count"], 1)
            self.assertEqual(dbt_entry["positive_rate_pct"], 100.0)

            # Validate global_landscape includes nurses_per_100k (M4) and empty iso2 for unknown ISO3 (M8)
            landscape = json.loads((tmp / "gold_json" / "global_landscape.json").read_text(encoding="utf-8"))
            bra = next(c for c in landscape["countries"] if c["iso3"] == "BRA")
            self.assertEqual(bra["psychiatrists_per_100k"], 3.68)
            self.assertEqual(bra["nurses_per_100k"], 2.15)
            self.assertEqual(bra["psychologists_per_100k"], 12.4)
            self.assertEqual(bra["mental_health_workforce_per_100k"], 18.23)
            zzz = next(c for c in landscape["countries"] if c["iso3"] == "ZZZ")
            self.assertEqual(zzz["iso2"], "")

            # Validate study_explorer schema & quote_verified=True
            explorer = json.loads((tmp / "gold_json" / "study_explorer.json").read_text(encoding="utf-8"))
            self.assertEqual(len(explorer["studies"]), 2)
            for s in explorer["studies"]:
                self.assertTrue(s["quote_verified"])
                for key in (
                    "id",
                    "source",
                    "title",
                    "year",
                    "study_design",
                    "therapy_id",
                    "outcome_domain",
                    "result_direction",
                    "reported_metric",
                    "evidence_quote",
                    "quote_verified",
                    "extraction_method",
                    "url",
                ):
                    self.assertIn(key, s)

    def test_positive_rate_pct_aligned_on_decisive_denominator(self) -> None:
        taxonomy = load_clinical_taxonomy()
        benchmarks = load_longitudinal_benchmarks()
        verified = [
            {
                "study_id": "PMID:1",
                "source": "pubmed",
                "title": "DBT positive",
                "year": 2023,
                "country": "Canada",
                "study_design": "RCT",
                "therapy_id": "DBT",
                "comparator": "TAU",
                "sample_size": 100,
                "outcome_domain": "self_harm_suicidality",
                "result_direction": "significant_improvement",
                "reported_metric": "Significant improvement",
                "evidence_quote": "DBT significantly reduced self-harm.",
                "quote_verified": True,
                "extraction_method": "deterministic_clinical_parser",
                "url": "https://pubmed.ncbi.nlm.nih.gov/1/",
                "doi": None,
                "cited_by_count": 5,
            },
            {
                "study_id": "PMID:2",
                "source": "pubmed",
                "title": "DBT null",
                "year": 2023,
                "country": "Canada",
                "study_design": "RCT",
                "therapy_id": "DBT",
                "comparator": "TAU",
                "sample_size": 100,
                "outcome_domain": "self_harm_suicidality",
                "result_direction": "no_difference",
                "reported_metric": "No difference",
                "evidence_quote": "No significant difference between groups.",
                "quote_verified": True,
                "extraction_method": "deterministic_clinical_parser",
                "url": "https://pubmed.ncbi.nlm.nih.gov/2/",
                "doi": None,
                "cited_by_count": 2,
            },
            {
                "study_id": "PMID:3",
                "source": "pubmed",
                "title": "DBT inconclusive",
                "year": 2023,
                "country": "Canada",
                "study_design": "RCT",
                "therapy_id": "DBT",
                "comparator": "TAU",
                "sample_size": 100,
                "outcome_domain": "self_harm_suicidality",
                "result_direction": "inconclusive",
                "reported_metric": "Inconclusive",
                "evidence_quote": "Results were inconclusive for secondary endpoints.",
                "quote_verified": True,
                "extraction_method": "deterministic_clinical_parser",
                "url": "https://pubmed.ncbi.nlm.nih.gov/3/",
                "doi": None,
                "cited_by_count": 1,
            },
        ]
        payloads = build_gold_payloads(
            publications=[],
            verified_outcomes=verified,
            clinical_trials=[],
            who_access=[],
            dq_metrics={},
            taxonomy=taxonomy,
            benchmarks=benchmarks,
            sources_manifest=[],
        )
        # 1 positive / 2 decisive (excluding 1 inconclusive) = 50.0% in BOTH overview_kpis and therapy_efficacy
        dbt = next(t for t in payloads["therapy_efficacy.json"]["therapies"] if t["therapy_id"] == "DBT")
        self.assertEqual(dbt["total_studies"], 3)
        self.assertEqual(dbt["directions"]["inconclusive"], 1)
        self.assertEqual(dbt["positive_rate_pct"], 50.0)
        self.assertEqual(payloads["overview_kpis.json"]["positive_evidence_share_pct"], 50.0)


if __name__ == "__main__":
    unittest.main()
