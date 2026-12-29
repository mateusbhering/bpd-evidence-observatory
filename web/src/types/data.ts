export type Language = 'pt' | 'en';

export type ResultDirection =
  | 'significant_improvement'
  | 'partial_improvement'
  | 'no_difference'
  | 'inconclusive';

/* 1. metadata.json */
export interface MetadataSource {
  id: string;
  name: string;
  url: string;
  records_ingested: number;
  last_fetched: string;
}

export interface QualityGateMetrics {
  total_candidates: number;
  extracted_records: number;
  quote_verified_count: number;
  quarantined_count: number;
  pass_rate_pct: number;
  extraction_methods: Record<string, number>;
}

export interface MetadataData {
  generated_at: string;
  pipeline_version: string;
  stack: {
    orchestrator: string;
    compute: string;
    extractor: string;
  };
  sources: MetadataSource[];
  quality_gate: QualityGateMetrics;
}

/* 2. overview_kpis.json */
export interface LongitudinalRemissionBenchmarkKpi {
  ten_year_remission_pct: number;
  two_year_remission_pct: number;
  six_year_remission_pct: number;
  source_label: string;
  doi?: string | null;
}

export interface OverviewKpisData {
  total_publications_analyzed: number;
  high_evidence_studies: number;
  global_clinical_trials: number;
  countries_with_research: number;
  therapies_evaluated: number;
  positive_evidence_share_pct: number;
  active_recruiting_trials: number;
  longitudinal_remission_benchmark: LongitudinalRemissionBenchmarkKpi;
}

/* 3. therapy_efficacy.json */
export interface DirectionCounts {
  significant_improvement: number;
  partial_improvement: number;
  no_difference: number;
  inconclusive: number;
}

export interface TherapyOutcomeDomainBreakdown {
  domain_id: string;
  label_en: string;
  label_pt: string;
  total: number;
  significant_improvement: number;
  partial_improvement: number;
  no_difference: number;
  inconclusive: number;
}

export interface TherapyEfficacyItem {
  therapy_id: string;
  name_en: string;
  name_pt: string;
  category: 'psychotherapy' | 'pharmacotherapy' | 'digital' | 'generalist' | string;
  description_en: string;
  description_pt: string;
  total_studies: number;
  rct_count: number;
  meta_analysis_count: number;
  clinical_trials_count: number;
  directions: DirectionCounts;
  positive_rate_pct: number;
  by_outcome_domain: TherapyOutcomeDomainBreakdown[];
}

export interface OutcomeDomainOption {
  domain_id: string;
  label_en: string;
  label_pt: string;
}

export interface TherapyEfficacyData {
  therapies: TherapyEfficacyItem[];
  outcome_domains: OutcomeDomainOption[];
}

/* 4. evidence_timeline.json */
export interface TimelineYearPoint {
  year: number;
  total_publications: number;
  high_evidence_studies: number;
  clinical_trials_started: number;
  remission_recovery_mentions: number;
  by_therapy?: Record<string, number>;
}

export interface EvidenceTimelineData {
  yearly: TimelineYearPoint[];
}

/* 5. global_landscape.json */
export interface CountryLandscapeItem {
  iso3: string;
  iso2: string;
  name_en: string;
  name_pt: string;
  region: string;
  clinical_trials_count: number;
  recruiting_trials_count: number;
  publications_count: number;
  psychiatrists_per_100k: number | null;
  psychologists_per_100k: number | null;
  nurses_per_100k?: number | null;
  mental_health_workforce_per_100k: number | null;
  who_data_year: number | null;
}

export type GlobalCountry = CountryLandscapeItem;

export interface RegionSummaryItem {
  region: string;
  trials: number;
  publications: number;
}

export interface GlobalLandscapeData {
  countries: CountryLandscapeItem[];
  summary: {
    total_countries_with_trials: number;
    top_regions: RegionSummaryItem[];
  };
}

/* 6. longitudinal_benchmarks.json */
export interface RemissionTrajectoryPoint {
  years_followup: number;
  remission_pct: number;
  cohort: string;
  citation: string;
  doi?: string | null;
  note_en: string;
  note_pt: string;
}

export interface LandmarkReviewItem {
  id: string;
  title: string;
  authors: string;
  journal: string;
  year: number;
  studies_included?: number | null;
  participants_included?: number | null;
  doi?: string | null;
  key_finding_en: string;
  key_finding_pt: string;
}

export interface LongitudinalBenchmarksData {
  remission_trajectory: RemissionTrajectoryPoint[];
  landmark_reviews: LandmarkReviewItem[];
}

/* 7. study_explorer.json */
export interface AuditedStudyItem {
  id: string;
  source: string;
  title: string;
  year: number | null;
  country: string | null;
  study_design: string;
  therapy_id: string;
  comparator?: string | null;
  sample_size?: number | null;
  outcome_domain: string;
  result_direction: ResultDirection | string;
  reported_metric?: string | null;
  evidence_quote?: string | null;
  quote_verified: boolean;
  extraction_method: string;
  url?: string | null;
  doi?: string | null;
}

export interface StudyExplorerData {
  studies: AuditedStudyItem[];
}

/* Combined Observatory State */
export interface DatasetSlice<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
}

export interface ObservatoryDataState {
  metadata: DatasetSlice<MetadataData>;
  overviewKpis: DatasetSlice<OverviewKpisData>;
  therapyEfficacy: DatasetSlice<TherapyEfficacyData>;
  evidenceTimeline: DatasetSlice<EvidenceTimelineData>;
  globalLandscape: DatasetSlice<GlobalLandscapeData>;
  longitudinalBenchmarks: DatasetSlice<LongitudinalBenchmarksData>;
  studyExplorer: DatasetSlice<StudyExplorerData>;
}
