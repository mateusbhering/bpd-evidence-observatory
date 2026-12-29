import React from 'react';
import { ArrowUpRight, BookOpen, FlaskConical, HeartHandshake, Sparkles } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import type { DatasetSlice, MetadataData, OverviewKpisData } from '../types/data';
import { buildDoiUrl, formatDate, formatNumber, formatPercent } from '../utils/formatters';
import { StateCard } from './ui/StateCard';

interface HeroSectionProps {
  kpisSlice: DatasetSlice<OverviewKpisData>;
  metadataSlice: DatasetSlice<MetadataData>;
}

export const HeroSection: React.FC<HeroSectionProps> = ({ kpisSlice, metadataSlice }) => {
  const { lang, t } = useLanguage();
  const kpis = kpisSlice.data;
  const meta = metadataSlice.data;

  const remissionDoiUrl = buildDoiUrl(kpis?.longitudinal_remission_benchmark?.doi);

  return (
    <section
      id="overview"
      className="relative overflow-hidden border-b border-[#E5E0D8] bg-gradient-to-b from-[#FAF8F5] via-[#FAF8F5] to-[#F2EFE9]/75 pb-16 pt-12 sm:pb-20 sm:pt-16"
    >
      {/* Subtle ambient editorial ornament */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-[#1F6F68]/[0.04] blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-24 bottom-0 h-72 w-72 rounded-full bg-[#D97742]/[0.05] blur-3xl"
      />

      <div className="relative mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        {/* Editorial Kicker & Dateline */}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#1F6F68]/20 bg-[#E7F2F0] px-3 py-1 font-mono text-[11px] font-medium uppercase tracking-[0.12em] text-[#1F6F68]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#1F6F68]" />
            {t.hero.eyebrow}
          </span>
          {meta?.generated_at && (
            <span className="font-mono text-xs text-[#556266]">
              {t.brand.updatedLabel} {formatDate(meta.generated_at, lang)}
            </span>
          )}
        </div>

        {/* Hero Headline & Narrative Lede */}
        <div className="mt-6 max-w-4xl">
          <h1 className="font-serif text-4xl font-semibold leading-[1.12] tracking-tight text-[#1C2526] sm:text-5xl lg:text-[54px]">
            {t.hero.headline}
          </h1>
          <p className="mt-6 max-w-3xl text-lg leading-relaxed text-[#556266] sm:text-[19px] sm:leading-[1.65]">
            {t.hero.lede}
          </p>
        </div>

        {/* 4 Editorial KPI Cards */}
        <div className="mt-10 sm:mt-12">
          {kpisSlice.loading ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[0, 1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-44 animate-pulse rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6"
                />
              ))}
            </div>
          ) : kpisSlice.error || !kpis ? (
            <StateCard variant="error" detail={kpisSlice.error} heightClass="min-h-[180px]" />
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {/* KPI 1: Studies Analyzed */}
              <div className="flex flex-col justify-between rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#556266]">
                    {t.hero.kpis.publicationsLabel}
                  </span>
                  <BookOpen className="h-4 w-4 text-[#1F6F68]" />
                </div>
                <div className="mt-4">
                  <p className="tabular-nums-strict font-serif text-4xl font-semibold tracking-tight text-[#1C2526]">
                    {formatNumber(kpis.total_publications_analyzed, lang)}
                  </p>
                  <p className="mt-2 text-xs leading-relaxed text-[#556266]">
                    <span className="font-semibold text-[#1F6F68]">
                      {formatNumber(kpis.high_evidence_studies, lang)}
                    </span>{' '}
                    {t.hero.kpis.publicationsSub}
                  </p>
                </div>
              </div>

              {/* KPI 2: Global Clinical Trials */}
              <div className="flex flex-col justify-between rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#556266]">
                    {t.hero.kpis.trialsLabel}
                  </span>
                  <FlaskConical className="h-4 w-4 text-[#D97742]" />
                </div>
                <div className="mt-4">
                  <p className="tabular-nums-strict font-serif text-4xl font-semibold tracking-tight text-[#1C2526]">
                    {formatNumber(kpis.global_clinical_trials, lang)}
                  </p>
                  <p className="mt-2 text-xs leading-relaxed text-[#556266]">
                    <span className="font-semibold text-[#D97742]">
                      {formatNumber(kpis.active_recruiting_trials, lang)}
                    </span>{' '}
                    {t.hero.kpis.trialsSub.replace(
                      '{countries}',
                      formatNumber(kpis.countries_with_research, lang)
                    )}
                  </p>
                </div>
              </div>

              {/* KPI 3: Positive Evidence Share */}
              <div className="flex flex-col justify-between rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#556266]">
                    {t.hero.kpis.positiveLabel}
                  </span>
                  <Sparkles className="h-4 w-4 text-[#1F6F68]" />
                </div>
                <div className="mt-4">
                  <p className="tabular-nums-strict font-serif text-4xl font-semibold tracking-tight text-[#1F6F68]">
                    {formatPercent(kpis.positive_evidence_share_pct, lang, 1)}
                  </p>
                  <p className="mt-2 text-xs leading-relaxed text-[#556266]">
                    {t.hero.kpis.positiveSub.replace(
                      '{therapies}',
                      formatNumber(kpis.therapies_evaluated, lang)
                    )}
                  </p>
                </div>
              </div>

              {/* KPI 4: 10-Year Remission Benchmark (MSAD) */}
              <div className="flex flex-col justify-between rounded-2xl border border-[#1F6F68]/25 bg-[#E7F2F0]/55 p-6 shadow-editorial">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#1F6F68]">
                    {t.hero.kpis.remissionLabel}
                  </span>
                  <HeartHandshake className="h-4 w-4 text-[#1F6F68]" />
                </div>
                <div className="mt-4">
                  <div className="flex items-baseline gap-2">
                    <p className="tabular-nums-strict font-serif text-4xl font-semibold tracking-tight text-[#1F6F68]">
                      {formatPercent(
                        kpis.longitudinal_remission_benchmark.ten_year_remission_pct,
                        lang,
                        0
                      )}
                    </p>
                    <span className="font-mono text-[11px] text-[#556266]">
                      2{t.hero.kpis.yearShortUnit}:{' '}
                      {formatPercent(
                        kpis.longitudinal_remission_benchmark.two_year_remission_pct,
                        lang,
                        0
                      )}{' '}
                      · 6{t.hero.kpis.yearShortUnit}:{' '}
                      {formatPercent(
                        kpis.longitudinal_remission_benchmark.six_year_remission_pct,
                        lang,
                        0
                      )}
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-[#556266]">
                    {t.hero.kpis.remissionSubPrefix}{' '}
                    {remissionDoiUrl ? (
                      <a
                        href={remissionDoiUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-0.5 font-medium text-[#1F6F68] underline decoration-[#1F6F68]/35 underline-offset-2 hover:decoration-[#1F6F68]"
                      >
                        {kpis.longitudinal_remission_benchmark.source_label}
                        <ArrowUpRight className="h-3 w-3 shrink-0" />
                      </a>
                    ) : (
                      <span className="font-medium text-[#1C2526]">
                        {kpis.longitudinal_remission_benchmark.source_label}
                      </span>
                    )}
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Quiet provenance assurance line */}
        <p className="mt-6 flex items-center gap-2 text-xs text-[#556266]">
          <span className="inline-block h-1.5 w-1.5 shrink-0 rounded-full bg-[#68A89D]" />
          <span>{t.hero.hopefulNote}</span>
        </p>
      </div>
    </section>
  );
};
