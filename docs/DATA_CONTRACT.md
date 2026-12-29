# Data Contract — Global BPD Evidence & Hope Observatory

This contract defines the exact JSON files exported by the PySpark Gold layer (`pipeline/src/spark/gold_aggregate.py`) into `web/public/data/` and consumed by the React editorial frontend (`web/src/`).

All files MUST be valid UTF-8 JSON, deterministic, and strictly match these schemas.

---

## 1. `web/public/data/metadata.json`
Pipeline provenance, freshness, and Data Quality Gate metrics.

```json
{
  "generated_at": "2026-12-29T20:00:00Z",
  "pipeline_version": "1.0.0",
  "stack": {
    "orchestrator": "Apache Airflow",
    "compute": "PySpark + Delta Lake",
    "extractor": "Ollama (qwen2.5:7b) + Deterministic Clinical Parser"
  },
  "sources": [
    {
      "id": "clinicaltrials",
      "name": "ClinicalTrials.gov API v2",
      "url": "https://clinicaltrials.gov",
      "records_ingested": 650,
      "last_fetched": "2026-12-29T19:55:00Z"
    }
  ],
  "quality_gate": {
    "total_candidates": 850,
    "extracted_records": 850,
    "quote_verified_count": 812,
    "quarantined_count": 38,
    "pass_rate_pct": 95.5,
    "extraction_methods": {
      "ollama_qwen": 0,
      "deterministic_clinical_parser": 850
    }
  }
}
```

---

## 2. `web/public/data/overview_kpis.json`
Top-level hero metrics for the editorial header.

```json
{
  "total_publications_analyzed": 4200,
  "high_evidence_studies": 812,
  "global_clinical_trials": 640,
  "countries_with_research": 54,
  "therapies_evaluated": 8,
  "positive_evidence_share_pct": 78.4,
  "active_recruiting_trials": 82,
  "longitudinal_remission_benchmark": {
    "ten_year_remission_pct": 93.0,
    "two_year_remission_pct": 34.5,
    "six_year_remission_pct": 68.6,
    "source_label": "McLean Study of Adult Development (Zanarini et al., Am J Psychiatry, 2003–2012)",
    "doi": "10.1176/appi.ajp.2011.11101550"
  }
}
```

---

## 3. `web/public/data/therapy_efficacy.json`
Aggregated evidence by normalized therapy and outcome domain (strictly counting audited studies — never fabricating pooled meta-analytic percentages).

```json
{
  "therapies": [
    {
      "therapy_id": "DBT",
      "name_en": "Dialectical Behavior Therapy (DBT)",
      "name_pt": "Terapia Comportamental Dialética (DBT)",
      "category": "psychotherapy",
      "description_en": "Skills-based psychotherapy targeting emotion regulation, distress tolerance, and interpersonal effectiveness.",
      "description_pt": "Psicoterapia estruturada focada em regulação emocional, tolerância ao mal-estar e efetividade interpessoal.",
      "total_studies": 245,
      "rct_count": 98,
      "meta_analysis_count": 32,
      "clinical_trials_count": 142,
      "directions": {
        "significant_improvement": 178,
        "partial_improvement": 36,
        "no_difference": 19,
        "inconclusive": 12
      },
      "positive_rate_pct": 87.3,
      "by_outcome_domain": [
        {
          "domain_id": "self_harm_suicidality",
          "label_en": "Self-Harm & Suicidality",
          "label_pt": "Autoagressão e Suicidalidade",
          "total": 92,
          "significant_improvement": 74,
          "partial_improvement": 11,
          "no_difference": 5,
          "inconclusive": 2
        }
      ]
    }
  ],
  "outcome_domains": [
    {
      "domain_id": "remission",
      "label_en": "Symptom Remission & Recovery",
      "label_pt": "Remissão e Recuperação"
    }
  ]
}
```

---

## 4. `web/public/data/evidence_timeline.json`
Yearly evolution of global BPD publications, clinical trials, and remission/recovery focus.

```json
{
  "yearly": [
    {
      "year": 2015,
      "total_publications": 310,
      "high_evidence_studies": 48,
      "clinical_trials_started": 29,
      "remission_recovery_mentions": 64,
      "by_therapy": {
        "DBT": 18,
        "MBT": 9,
        "Schema Therapy": 6,
        "TFP": 4,
        "GPM": 3,
        "Other": 8
      }
    }
  ]
}
```

---

## 5. `web/public/data/global_landscape.json`
Country-level clinical trials, research publications, and WHO mental health workforce access per 100k population.

```json
{
  "countries": [
    {
      "iso3": "USA",
      "iso2": "US",
      "name_en": "United States",
      "name_pt": "Estados Unidos",
      "region": "Americas",
      "clinical_trials_count": 215,
      "recruiting_trials_count": 32,
      "publications_count": 1420,
      "psychiatrists_per_100k": 10.54,
      "psychologists_per_100k": 29.86,
      "nurses_per_100k": 4.28,
      "mental_health_workforce_per_100k": 44.68,
      "who_data_year": 2017
    }
  ],
  "summary": {
    "total_countries_with_trials": 46,
    "top_regions": [
      { "region": "Europe", "trials": 240, "publications": 1850 }
    ]
  }
}
```

---

## 6. `web/public/data/longitudinal_benchmarks.json`
Curated, peer-reviewed landmark longitudinal cohorts and Cochrane/JAMA meta-analyses providing grounded clinical context on remission & recovery trajectories (authored & verified by the Medical Literature Reviewer).

```json
{
  "remission_trajectory": [
    {
      "years_followup": 2,
      "remission_pct": 34.5,
      "cohort": "McLean Study of Adult Development (MSAD)",
      "citation": "Zanarini et al., Am J Psychiatry, 2003/2012",
      "doi": "10.1176/appi.ajp.2011.11101550",
      "note_en": "Symptomatic remission sustained for at least 2 years.",
      "note_pt": "Remissão sintomática sustentada por pelo menos 2 anos."
    }
  ],
  "landmark_reviews": [
    {
      "id": "cochrane-2020",
      "title": "Psychological therapies for people with borderline personality disorder",
      "authors": "Storebø OJ, Stoffers-Winterling JM, Völlm BA, et al.",
      "journal": "Cochrane Database of Systematic Reviews",
      "year": 2020,
      "studies_included": 75,
      "participants_included": 4507,
      "doi": "10.1002/14651858.CD012955.pub2",
      "key_finding_en": "Psychotherapies (especially DBT and MBT) showed clinically relevant reductions in BPD severity and self-harm compared to treatment as usual.",
      "key_finding_pt": "Psicoterapias estruturadas (especialmente DBT e MBT) mostraram reduções clinicamente relevantes na gravidade do TPB e em autoagressão comparadas ao tratamento usual."
    }
  ]
}
```

---

## 7. `web/public/data/study_explorer.json`
Audited catalog of high-evidence studies (capped to top 300 most relevant/recent verified studies to keep static bundle fast) for the interactive Evidence Explorer.

```json
{
  "studies": [
    {
      "id": "PMID:12345678",
      "source": "pubmed",
      "title": "Dialectical Behavior Therapy vs General Psychiatric Management...",
      "year": 2022,
      "country": "Canada",
      "study_design": "RCT",
      "therapy_id": "DBT",
      "comparator": "GPM",
      "sample_size": 180,
      "outcome_domain": "self_harm_suicidality",
      "result_direction": "significant_improvement",
      "reported_metric": "Significant reduction in suicidal and self-harm episodes",
      "evidence_quote": "Literal substring verified from the original abstract...",
      "quote_verified": true,
      "extraction_method": "ollama_qwen",
      "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
      "doi": "10.1176/appi.ajp.2009.09010039"
    }
  ]
}
```
