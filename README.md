<p align="center">
  <img src="assets/icon.svg" width="64" height="64" alt="BPD Evidence Observatory Icon">
</p>

<h1 align="center">BPD Evidence Observatory — Global Clinical Evidence &amp; Recovery Lakehouse</h1>

<p align="center">
  <strong>An open, auditable biomedical lakehouse and editorial science-communication dashboard tracking global clinical evidence, structured psychotherapies, and longitudinal recovery trajectories in Borderline Personality Disorder (BPD).</strong>
</p>

<p align="center">
  <a href="https://bpd-evidence-observatory.vercel.app"><strong>Live Interactive Dashboard</strong></a> ·
  <a href="https://github.com/mateusbhering/bpd-evidence-observatory"><strong>GitHub Repository</strong></a> ·
  <a href="docs/CLINICAL_METHODOLOGY.md"><strong>Clinical Methodology</strong></a> ·
  <a href="docs/DATA_CONTRACT.md"><strong>Gold Data Contract</strong></a>
</p>

---

### Live Dashboard Highlights

- **URL:** [https://bpd-evidence-observatory.vercel.app](https://bpd-evidence-observatory.vercel.app)
- **Bilingual Interface (`EN` / `PT-BR`):** Instant full-dashboard toggle between English and Brazilian Portuguese across all charts, clinical descriptions, longitudinal benchmarks, and caveats.
- **High-DPI Editorial Cards (`Download PNG`):** Publication-ready chart cards with built-in high-resolution PNG export for educators, clinicians, researchers, and public science communication.
- **Auditable Evidence Explorer:** Filterable catalog of quote-verified clinical studies with verbatim abstract quotes, extraction provenance (`ollama_qwen` vs. `deterministic_clinical_parser`), and direct PubMed / DOI / ClinicalTrials.gov links.

---

## 1. Why This Project Exists: Evidence-Based Hope

For decades, Borderline Personality Disorder (BPD) carried pervasive clinical and societal stigma as an "untreatable" or permanently disabling diagnosis. Over the past 25 years, large-scale prospective longitudinal cohorts and randomized controlled trials (RCTs) have decisively overturned that pessimism:

- **Symptomatic Remission Is Common and Durable:** In the **McLean Study of Adult Development (MSAD)**, cumulative symptomatic remission rose from **34.5% at 2 years** and **68.6% at 6 years** to **93.0% (≥2-year remission) at 10 years** and **99.0% (≥2-year remission; 78% ≥8-year remission) at 16 years** (Zanarini et al., 2003, 2010, 2012). Independently, the **Collaborative Longitudinal Personality Disorders Study (CLPS)** observed **85% remission (≥12 months)** over 10 years with a **12% relapse rate** (Gunderson et al., 2011).
- **Honest Distinction Between Remission and Functional Recovery:** Scientific rigor requires distinguishing *symptomatic remission* (no longer meeting diagnostic thresholds) from *psychosocial / functional recovery* (sustained remission alongside good social and vocational functioning). In MSAD, sustained functional recovery reached **50% at 10 years** and **40%–60% at 16 years**, underscoring that while acute crises often resolve, sustained psychosocial and vocational support remains vital.
- **Structured Psychotherapies Are First-Line; Pharmacotherapy Is Adjunctive:** Across international guidelines (**NICE CG78**, **APA 2024**) and Cochrane Reviews (**Storebø et al., 2020**; **Stoffers-Winterling et al., 2022**), manualized structured psychotherapies (such as DBT, MBT, Schema Therapy, TFP, STEPPS, and structured generalist models like GPM/SCM) are the first-line treatment for BPD. No medication is a first-line cure for core BPD; pharmacotherapy is strictly adjunctive for co-occurring psychiatric conditions or carefully monitored, time-limited symptom targeting.

This observatory combines reproducible open biomedical data engineering with strict clinical guardrails to make that global evidence accessible, verifiable, and non-stigmatizing.

---

## 2. Architecture & Medallion Lakehouse

The pipeline follows a **Medallion Architecture** orchestrated by **Apache Airflow**, executed with **PySpark + Delta Lake**, enriched via a hybrid **local Ollama (`qwen2.5:7b`) + deterministic clinical parser**, and protected by an **order-preserving verbatim quote-verification Quality Gate** before exporting static JSON contracts to the React + Apache ECharts frontend.

```mermaid
flowchart TD
    subgraph Sources["Open Biomedical & Global Health APIs"]
        CT["ClinicalTrials.gov API v2"]
        OA["OpenAlex Scientific Works API"]
        PM["NCBI PubMed E-utilities"]
        WHO["WHO Global Health Observatory (GHO) API"]
    end

    DAG["Apache Airflow DAG (bpd_global_evidence_lakehouse)"]

    subgraph Bronze["Bronze Layer (Delta Lake)"]
        BR["Raw Partitioned Ingestion Tables (JSON/Parquet + Provenance Metadata)"]
    end

    subgraph Silver["Silver Layer (PySpark + Delta Lake)"]
        DEDUP["Deduplication & Clinical Taxonomy Filter (9 Modalities, 7 Outcome Domains)"]
        EXT["Hybrid Structured Extractor (Local Ollama qwen2.5:7b + Deterministic Clinical Parser)"]
        QG["Order-Preserving Quote Verification Quality Gate (Verbatim Abstract Substring Check)"]
        QUAR["Quarantine Table (Failed Quote / Schema Validation)"]
    end

    subgraph Gold["Gold Layer (PySpark + Delta Lake -> Static JSON Contract)"]
        GA["Curated Clinical Aggregations (KPIs, Therapy Efficacy, Timeline, Global Landscape, Benchmarks, Study Explorer)"]
        JSON["web/public/data/*.json (UTF-8 Deterministic Contract)"]
    end

    subgraph Web["Editorial Science Frontend (Vercel)"]
        UI["React 18 + TypeScript + Tailwind CSS + Apache ECharts (EN / PT-BR + High-DPI PNG Export)"]
    end

    CT --> DAG
    OA --> DAG
    PM --> DAG
    WHO --> DAG
    DAG --> BR
    BR --> DEDUP
    DEDUP --> EXT
    EXT --> QG
    QG -- "Verified (99.9%)" --> GA
    QG -- "Quarantined (0.1%)" --> QUAR
    GA --> JSON
    JSON --> UI
```

---

## 3. Live Dataset & Quality Gate Snapshot

All metrics below are directly audited from the exported Gold JSON contract (`web/public/data/metadata.json`, `overview_kpis.json`, `global_landscape.json`, and `study_explorer.json`, pipeline `v1.0.0`, generated `2026-12-29T23:44:47Z`):

| Metric | Audited Value | Provenance / Scope |
| :--- | :---: | :--- |
| **Raw Records Ingested (Bronze)** | **2,566** | ClinicalTrials.gov (`293`) + OpenAlex (`1,100`) + PubMed (`800`) + WHO GHO (`373`) |
| **Deduplicated Publications Analyzed** | **1,795** | OpenAlex + PubMed Silver corpus (`2000–2027` timeline) |
| **High-Evidence Clinical Studies (Verified)** | **769** | Meta-Analyses, RCTs, Longitudinal Cohorts & Interventional Trials passing Quality Gate |
| **Global Registered Clinical Trials** | **293** | ClinicalTrials.gov API v2 (`36` countries hosting trials) |
| **Active Recruiting Trials** | **62** | Actively recruiting interventional BPD studies worldwide |
| **Countries with BPD Research** | **70** | Countries with publications or clinical trials (`166` total countries mapped) |
| **WHO Workforce Coverage** | **154** | Countries with WHO GHO mental health workforce metrics (psychiatrists, psychologists, nurses per 100k) |
| **Therapies Evaluated** | **9** | 8 psychotherapy / generalist / digital modalities + Adjunctive Pharmacotherapy |
| **Structured Extraction Breakdown** | **32 / 738** | `32` via local **Ollama (`qwen2.5:7b`)** + `738` via **Deterministic Clinical Parser** (`770` candidates) |
| **Quality Gate Pass Rate** | **99.9%** | **`769` quote-verified** (`quote_verified: true`) · **`1` quarantined** (`0.1%`) |
| **Explorer Catalog Exported** | **300** | Top 300 verified studies (`100%` quote-verified; `236` RCTs, `34` Meta-Analyses, `17` Cohorts, `13` Trials) |

> **Methodological Note on Positive Evidence Share (`90.7%`):** Across therapy-tagged abstracts with a decisive directional conclusion (`significant_improvement` or `partial_improvement` vs. `no_difference`, excluding `inconclusive` or protocol-only abstracts), `90.7%` reported improvement. In accordance with [`docs/CLINICAL_METHODOLOGY.md`](docs/CLINICAL_METHODOLOGY.md), this observatory **never** fabricates naive pooled meta-analytic effect sizes across heterogeneous trials; quantitative effect estimates are cited strictly from peer-reviewed systematic reviews.

---

## 4. Key Clinical Findings & Tracked Therapies

The Silver clinical taxonomy normalizes interventions into **9 evidence-tracked modalities** across **7 clinical outcome domains** (*Symptom Remission & Recovery*, *Self-Harm & Suicidality*, *Overall BPD Symptom Severity*, *Emotion Regulation & Impulsivity*, *Interpersonal & Psychosocial Functioning*, *Quality of Life & Depression/Anxiety*, and *Hospitalization & Crisis Utilization*):

| Modality | Role | Audited Studies (`RCT` / `MA` / `Trials`) | Decisive Positive Rate* | Clinical Synthesis & Guideline Context |
| :--- | :--- | :---: | :---: | :--- |
| **DBT** *(Dialectical Behavior Therapy)* | First-line Psychotherapy | **169** (`102` / `16` / `65`) | **91.2%** (`62/68`) | Largest RCT and meta-analytic base for reducing self-harm, suicidality, anger, and BPD severity (Storebø et al., 2020; Cristea et al., 2017). |
| **Pharmacotherapy** *(Adjunctive)* | **Adjunctive Only** | **127** (`85` / `16` / `45`) | **89.1%** (`49/55`) | High publication volume often reflects short-term symptom-targeted trials; **NICE CG78**, **APA 2024**, and **Cochrane 2022** confirm no medication is a first-line cure for core BPD. |
| **MBT** *(Mentalization-Based Treatment)* | First-line Psychotherapy | **53** (`34` / `5` / `16`) | **66.7%** (`12/18`) | Strong evidence for self-harm and hospitalization reduction; lower decisive-superiority ratio reflects frequent active-comparator RCTs (e.g., vs. SCM/DBT) where both structured arms improve. |
| **CBT & ACT** *(incl. ERGT, CAT)* | Structured Psychotherapy | **38** (`35` / `0` / `12`) | **100.0%** (`14/14`) | Evidence-based cognitive, acceptance, and emotion-regulation adaptations targeting impulsivity, self-harm, and co-occurring mood/anxiety symptoms. |
| **GPM** *(Good Psychiatric Management / SCM)* | Structured Generalist Care | **23** (`23` / `0` / `4`) | **100.0%** (`7/7`) | Scalable, evidence-based generalist models achieving outcomes comparable to specialty therapies in head-to-head trials, expanding access beyond tertiary centers. |
| **TFP** *(Transference-Focused Psychotherapy)* | First-line Psychotherapy | **19** (`18` / `0` / `2`) | **100.0%** (`4/4`) | Manualized psychodynamic therapy improving identity cohesion, reflective functioning, anger, and interpersonal stability. |
| **Schema Therapy** | First-line Psychotherapy | **17** (`12` / `0` / `6`) | **80.0%** (`4/5`) | Integrative cognitive-experiential-attachment model associated with strong symptom reduction, quality-of-life gains, and high treatment retention. |
| **STEPPS** | Structured Group Adjunct | **9** (`7` / `0` / `2`) | **100.0%** (`5/5`) | 20-week manualized group program engaging the individual's support network alongside structured emotion-management skills. |
| **Digital & Blended Interventions** | Emerging / Access-Expanding | **8** (`3` / `3` / `5`) | **83.3%** (`5/6`) | Internet-delivered, smartphone, and blended interventions showing small-to-moderate adjunctive symptom benefits and expanding geographic reach. |

<sub>*Decisive Positive Rate = (`significant_improvement` + `partial_improvement`) / (`significant_improvement` + `partial_improvement` + `no_difference`). Protocol registrations and abstracts without explicit directional results are classified conservatively as `inconclusive` rather than extrapolated.</sub>

### Global Equity Observation (WHO GHO × Clinical Research)
Cross-referencing ClinicalTrials.gov and OpenAlex/PubMed against WHO GHO mental health workforce metrics highlights a steep global evidence gap: **Europe (`177` trials, `1,088` publications)** and the **Americas (`115` trials, `828` publications)** account for the vast majority of clinical research, whereas **Africa (`0` registered trials, `8` publications)** and **South-East Asia (`1` trial, `40` publications)** remain severely underrepresented—reinforcing the need for scalable generalist (**GPM/SCM**) and **digital/blended** care models.

---

## 5. 100% Local Reproducibility & Quick Start

Everything in this repository—from live biomedical API ingestion to PySpark Delta Lake transformations, local LLM extraction, unit tests, and the React dashboard—can be reproduced locally.

### Prerequisites
- **Docker & Docker Compose** (for the full Apache Airflow + PySpark + Delta Lake + PostgreSQL stack)
- **Ollama** (optional, for local LLM clinical extraction; falls back cleanly to the deterministic clinical parser if unavailable)
- **Python 3.10+** and **Node.js 20+ / npm** (for local execution and frontend development)

### A. Full Dockerized Stack (Apache Airflow + PySpark + Delta Lake)

```bash
# 1. Build and start PostgreSQL + Airflow Webserver (http://localhost:8080) & Scheduler
make up

# 2. Trigger the end-to-end Medallion DAG (bpd_global_evidence_lakehouse)
make trigger-dag

# 3. Monitor scheduler & webserver logs
make logs

# 4. Run the full PySpark + Delta Lake test suite inside Docker
make test-docker

# Optional: Run the PySpark pipeline directly inside the Airflow container (without waiting for DAG schedule)
make run-docker

# Stop the local stack
make down
```
Default Airflow UI credentials for local development: `airflow` / `airflow` at `http://localhost:8080`.

### B. Local Ollama (`qwen2.5:3b` / `qwen2.5:7b`) + Local Pipeline Run

```bash
# 1. Pull a local Qwen model (qwen2.5:3b for lighter laptops or qwen2.5:7b used in the audited snapshot)
ollama pull qwen2.5:3b
# or: ollama pull qwen2.5:7b

# 2. Run the end-to-end pipeline locally (auto-detects Spark or Python engine + local Ollama)
OLLAMA_MODEL=qwen2.5:3b make run-local

# 3. Run unit tests locally
make test
```
In Docker (`docker-compose.yml`), Airflow automatically reaches a host-running Ollama server via `OLLAMA_HOST=http://host.docker.internal:11434` (default `OLLAMA_MODEL=qwen2.5:7b`).

### C. Frontend Development & Vercel Deployment

```bash
# Install web dependencies (first time only)
cd web && npm install && cd ..

# Start local Vite dev server
make web-dev

# Type-check & build production static bundle
make web-build

# Deploy static web bundle to Vercel
make deploy-vercel
```

### Key Documentation
- [`docs/CLINICAL_METHODOLOGY.md`](docs/CLINICAL_METHODOLOGY.md) — Clinical framing, evidence hierarchy, remission vs. functional recovery definitions, and pharmacotherapy guardrails.
- [`docs/DATA_CONTRACT.md`](docs/DATA_CONTRACT.md) — Exact JSON schemas exported by the PySpark Gold layer to `web/public/data/`.

---

## 6. AI-Assisted Multi-Agent Engineering

This project was designed, implemented, reviewed, and audited transparently using **orchestrated AI engineering agents under human direction and final verification**:

- **Data Engineer Agent:** Built the Apache Airflow DAG, biomedical API connectors (ClinicalTrials.gov, OpenAlex, PubMed, WHO GHO), PySpark + Delta Lake Medallion layers, hybrid Ollama/deterministic extractor, and Gold JSON exporters.
- **Frontend & Data Visualization Engineer Agent:** Built the React + TypeScript + Apache ECharts editorial dashboard, `EN` / `PT-BR` localization, responsive cards, and high-DPI PNG export workflow.
- **Clinical Psychology & Medical Literature Reviewer Agent:** Authored the clinical taxonomy, verified longitudinal cohort benchmarks and Cochrane/JAMA DOIs, enforced non-stigmatizing framing, and audited exported Gold datasets.
- **Principal Code Reviewer Agent:** Audited data-contract consistency, container reproducibility, test coverage, and security/reliability hygiene.

**Technical & Clinical Guardrails Enforced:**
1. **Automated Unit Tests (`pytest`):** Verified taxonomy normalization, quote-verification logic, schema conformance, and Spark/Python parity (`make test` / `make test-docker`).
2. **Deterministic Order-Preserving Quote-Verification Quality Gate:** Every LLM-extracted or parser-extracted record must contain a verbatim substring verified in order against the original source abstract (`quote_verified: true`); non-compliant records are quarantined (`99.9%` pass rate, `1` quarantined).
3. **Peer-Reviewed Anchor Verification:** All longitudinal remission benchmarks, Cochrane/JAMA meta-analytic summaries, and clinical guideline statements are strictly anchored to verified peer-reviewed DOIs—zero synthetic statistics or invented citations.

---

## 7. Peer-Reviewed Medical Literature References

1. **Zanarini MC, Frankenburg FR, Hennen J, Silk KR.** (2003). The Longitudinal Course of Borderline Psychopathology: 6-Year Prospective Follow-Up of the Phenomenology of Borderline Personality Disorder. *American Journal of Psychiatry*, 160(2), 274–283. DOI: [`10.1176/appi.ajp.160.2.274`](https://doi.org/10.1176/appi.ajp.160.2.274)
2. **Zanarini MC, Frankenburg FR, Reich DB, Fitzmaurice G.** (2010). Time to Attainment of Recovery From Borderline Personality Disorder and Stability of Recovery: A 10-Year Prospective Follow-Up Study. *American Journal of Psychiatry*, 167(6), 663–667. DOI: [`10.1176/appi.ajp.2009.09081130`](https://doi.org/10.1176/appi.ajp.2009.09081130)
3. **Zanarini MC, Frankenburg FR, Reich DB, Fitzmaurice G.** (2012). Attainment and Stability of Sustained Symptomatic Remission and Recovery Among Patients With Borderline Personality Disorder and Axis II Comparison Subjects: A 16-Year Prospective Follow-Up Study. *American Journal of Psychiatry*, 169(5), 476–483. DOI: [`10.1176/appi.ajp.2011.11101550`](https://doi.org/10.1176/appi.ajp.2011.11101550)
4. **Gunderson JG, Stout RL, McGlashan TH, Shea MT, Morey LC, Grilo CM, et al.** (2011). Ten-Year Course of Borderline Personality Disorder: Psychopathology and Function From the Collaborative Longitudinal Personality Disorders Study. *Archives of General Psychiatry*, 68(8), 827–837. DOI: [`10.1001/archgenpsychiatry.2011.37`](https://doi.org/10.1001/archgenpsychiatry.2011.37)
5. **Cristea IA, Gentili C, Cotet CD, Palomba D, Barbui C, Cuijpers P.** (2017). Efficacy of Psychotherapies for Borderline Personality Disorder: A Systematic Review and Meta-analysis. *JAMA Psychiatry*, 74(4), 319–328. DOI: [`10.1001/jamapsychiatry.2016.4287`](https://doi.org/10.1001/jamapsychiatry.2016.4287)
6. **Storebø OJ, Stoffers-Winterling JM, Völlm BA, Kongerslev MT, Mattivi JT, Jørgensen MS, et al.** (2020). Psychological therapies for people with borderline personality disorder. *Cochrane Database of Systematic Reviews*, Issue 5, Art. No.: CD012955. DOI: [`10.1002/14651858.CD012955.pub2`](https://doi.org/10.1002/14651858.CD012955.pub2)
7. **Stoffers-Winterling JM, Storebø OJ, Pereira Ribeiro J, Kongerslev MT, Völlm BA, Mattivi JT, et al.** (2022). Pharmacological interventions for people with borderline personality disorder. *Cochrane Database of Systematic Reviews*, Issue 11, Art. No.: CD012956. DOI: [`10.1002/14651858.CD012956.pub2`](https://doi.org/10.1002/14651858.CD012956.pub2)
8. **National Institute for Health and Care Excellence (NICE).** (2009). *Borderline personality disorder: recognition and management* (Clinical Guideline CG78). London: NICE. Available at: [https://www.nice.org.uk/guidance/cg78](https://www.nice.org.uk/guidance/cg78)
9. **American Psychiatric Association (APA).** (2024). *The American Psychiatric Association Practice Guideline for the Treatment of Patients With Borderline Personality Disorder* (Executive Summary). *American Journal of Psychiatry*, 181(11). DOI: [`10.1176/appi.ajp.24181010`](https://doi.org/10.1176/appi.ajp.24181010) (Full Guideline Book DOI: [`10.1176/appi.books.9780890428009`](https://doi.org/10.1176/appi.books.9780890428009))

---

## 8. Medical Disclaimer & Crisis Resources

> **Informational & Educational Purposes Only:** The BPD Evidence Observatory synthesizes open biomedical metadata, clinical trial registries, and peer-reviewed psychiatric literature solely for public science communication and research transparency. **It does not provide medical advice, psychiatric diagnosis, or individualized treatment recommendations.** Clinical decisions—including psychotherapy selection and any adjunctive pharmacotherapy—should always be made with a qualified mental health professional.

**If you or someone you know is in emotional distress, experiencing suicidal thoughts, or in immediate crisis, please reach out for free, confidential support:**

- **United States & Canada:** Call or text **988** (*988 Suicide & Crisis Lifeline*, 24/7)
- **Brazil:** Call **188** or chat at [cvv.org.br](https://www.cvv.org.br) (*CVV — Centro de Valorização da Vida*, 24/7)
- **United Kingdom:** Call **111** (NHS Mental Health) or **116 123** (*Samaritans*, 24/7)
- **International Directory:** Find free, confidential crisis helplines in your country at **[findahelpline.com](https://findahelpline.com/)**
