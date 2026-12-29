import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowUpRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Quote,
  RotateCcw,
  Search,
  ShieldCheck,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { translateDesign, translateDomain, translateTherapy } from '../i18n/translations';
import type { AuditedStudyItem, DatasetSlice, StudyExplorerData } from '../types/data';
import { buildDoiUrl, formatNumber, safeExternalUrl } from '../utils/formatters';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface StudyExplorerSectionProps {
  slice: DatasetSlice<StudyExplorerData>;
}

const PAGE_SIZE = 10;

function getDirectionStyle(direction: string): { bg: string; text: string; border: string } {
  switch (direction) {
    case 'significant_improvement':
      return {
        bg: 'bg-[#E7F2F0]',
        text: 'text-[#1F6F68]',
        border: 'border-[#1F6F68]/25',
      };
    case 'partial_improvement':
      return {
        bg: 'bg-[#EFF7F5]',
        text: 'text-[#2C7E75]',
        border: 'border-[#68A89D]/35',
      };
    case 'no_difference':
      return {
        bg: 'bg-[#F2EFE9]',
        text: 'text-[#556266]',
        border: 'border-[#C9C3B8]',
      };
    default:
      return {
        bg: 'bg-[#FBF0E9]',
        text: 'text-[#B55C2D]',
        border: 'border-[#D97742]/30',
      };
  }
}

export const StudyExplorerSection: React.FC<StudyExplorerSectionProps> = ({ slice }) => {
  const { lang, t } = useLanguage();
  const [query, setQuery] = useState('');
  const [therapyFilter, setTherapyFilter] = useState('all');
  const [designFilter, setDesignFilter] = useState('all');
  const [directionFilter, setDirectionFilter] = useState('all');
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [page, setPage] = useState(1);

  const studies = slice.data?.studies ?? [];

  const therapyOptions = useMemo(() => {
    const counts = new Map<string, number>();
    studies.forEach((s) => {
      if (s.therapy_id) counts.set(s.therapy_id, (counts.get(s.therapy_id) ?? 0) + 1);
    });
    return [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([id]) => id);
  }, [studies]);

  const designOptions = useMemo(() => {
    const preferredOrder = [
      'Meta-Analysis',
      'Systematic Review',
      'RCT',
      'Longitudinal Cohort',
      'Interventional Trial',
    ];
    const set = new Set<string>();
    studies.forEach((s) => {
      if (s.study_design) set.add(s.study_design);
    });
    const list = [...set];
    list.sort((a, b) => {
      const ia = preferredOrder.indexOf(a);
      const ib = preferredOrder.indexOf(b);
      if (ia !== -1 && ib !== -1) return ia - ib;
      if (ia !== -1) return -1;
      if (ib !== -1) return 1;
      return a.localeCompare(b);
    });
    return list;
  }, [studies]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return studies.filter((s) => {
      if (therapyFilter !== 'all' && s.therapy_id !== therapyFilter) return false;
      if (designFilter !== 'all' && s.study_design !== designFilter) return false;
      if (directionFilter !== 'all' && s.result_direction !== directionFilter) return false;
      if (verifiedOnly && !s.quote_verified) return false;
      if (!q) return true;

      const haystack = [
        s.title,
        s.therapy_id,
        s.country,
        s.study_design,
        s.comparator,
        s.reported_metric,
        s.evidence_quote,
        s.id,
        s.doi,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();

      return haystack.includes(q);
    });
  }, [studies, query, therapyFilter, designFilter, directionFilter, verifiedOnly]);

  useEffect(() => {
    setPage(1);
  }, [query, therapyFilter, designFilter, directionFilter, verifiedOnly]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const hasActiveFilters =
    query.trim() !== '' ||
    therapyFilter !== 'all' ||
    designFilter !== 'all' ||
    directionFilter !== 'all' ||
    verifiedOnly;

  const resetAll = () => {
    setQuery('');
    setTherapyFilter('all');
    setDesignFilter('all');
    setDirectionFilter('all');
    setVerifiedOnly(false);
    setPage(1);
  };

  const getDirectionLabel = (dir: string): string => {
    const dict = t.treatments.directions as Record<string, string>;
    return dict[dir] || dir.replace(/_/g, ' ');
  };

  const getExtractionLabel = (method: string): string => {
    const dict = t.explorer.extractionMethods as Record<string, string>;
    return dict[method] || method.replace(/_/g, ' ');
  };

  const getSourceBadgeLabel = (source: string): string => {
    const lower = source.toLowerCase();
    if (lower.includes('pubmed')) return 'PubMed';
    if (lower.includes('clinicaltrials')) return 'ClinicalTrials.gov';
    if (lower.includes('openalex')) return 'OpenAlex';
    return source;
  };

  const renderStudyCard = (study: AuditedStudyItem) => {
    const dirStyle = getDirectionStyle(study.result_direction);
    const doiUrl = buildDoiUrl(study.doi);
    const safeSourceUrl = safeExternalUrl(study.url);
    const primaryUrl = safeSourceUrl || doiUrl;

    return (
      <article
        key={study.id}
        className="rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-5 shadow-editorial transition-all hover:border-[#1F6F68]/35 sm:p-6"
      >
        {/* Top Metadata Pills */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded-md bg-[#1F6F68] px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#FAF8F5]">
              {translateTherapy(study.therapy_id, lang)}
            </span>
            <span className="rounded-md border border-[#E5E0D8] bg-[#FAF8F5] px-2.5 py-0.5 text-[11px] font-semibold text-[#1C2526]">
              {translateDesign(study.study_design, lang)}
            </span>
            <span
              className={`rounded-md border px-2.5 py-0.5 text-[11px] font-semibold ${dirStyle.bg} ${dirStyle.text} ${dirStyle.border}`}
            >
              {getDirectionLabel(study.result_direction)}
            </span>
            {study.outcome_domain && (
              <span className="rounded-md bg-[#F2EFE9] px-2.5 py-0.5 text-[11px] font-medium text-[#556266]">
                {translateDomain(study.outcome_domain, lang)}
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#556266]">
            {study.year && <span className="font-semibold text-[#1C2526]">{study.year}</span>}
            {study.country && (
              <>
                <span aria-hidden="true">·</span>
                <span>{study.country}</span>
              </>
            )}
            <span aria-hidden="true">·</span>
            <span className="uppercase">{getSourceBadgeLabel(study.source)}</span>
          </div>
        </div>

        {/* Title */}
        <h3 className="mt-3 font-serif text-lg font-semibold leading-snug text-[#1C2526]">
          {primaryUrl ? (
            <a
              href={primaryUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="transition-colors hover:text-[#1F6F68]"
            >
              {study.title}
            </a>
          ) : (
            study.title
          )}
        </h3>

        {/* Study Details Row */}
        {(study.sample_size || study.comparator || study.reported_metric) && (
          <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[#556266]">
            {study.sample_size ? (
              <span>
                <strong className="text-[#1C2526]">{t.explorer.sampleSizeLabel}</strong>{' '}
                <span className="font-mono">n={formatNumber(study.sample_size, lang)}</span>
              </span>
            ) : null}
            {study.comparator && (
              <span>
                <strong className="text-[#1C2526]">{t.explorer.comparatorLabel}</strong>{' '}
                {study.comparator}
              </span>
            )}
            {study.reported_metric && (
              <span>
                <strong className="text-[#1C2526]">{t.explorer.reportedMetricLabel}</strong>{' '}
                {study.reported_metric}
              </span>
            )}
          </div>
        )}

        {/* Verified Verbatim Quote */}
        {study.evidence_quote && (
          <div className="mt-4 rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] p-4">
            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-[0.1em] text-[#556266]">
                <Quote className="h-3.5 w-3.5 text-[#1F6F68]" />
                {t.explorer.literalQuoteLabel}
              </span>
              {study.quote_verified ? (
                <span className="inline-flex items-center gap-1 rounded-full border border-[#1F6F68]/25 bg-[#E7F2F0] px-2.5 py-0.5 font-mono text-[10.5px] font-semibold text-[#1F6F68]">
                  <CheckCircle2 className="h-3 w-3" />
                  {t.explorer.quoteVerified}
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full border border-[#E5E0D8] bg-[#F2EFE9] px-2.5 py-0.5 font-mono text-[10.5px] font-medium text-[#556266]">
                  {t.explorer.quoteUnverified}
                </span>
              )}
            </div>
            <blockquote className="text-sm italic leading-relaxed text-[#1C2526]/90">
              “{study.evidence_quote}”
            </blockquote>
          </div>
        )}

        {/* Footer Links & Extraction Method */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E0D8]/75 pt-3">
          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#556266]">
            <span className="inline-flex items-center gap-1 rounded-md bg-[#F2EFE9] px-2 py-0.5">
              <Cpu className="h-3 w-3 text-[#1F6F68]" />
              {getExtractionLabel(study.extraction_method)}
            </span>
            <span className="text-[#556266]/80">{study.id}</span>
          </div>

          <div className="flex items-center gap-3">
            {doiUrl && (
              <a
                href={doiUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-mono text-xs font-medium text-[#556266] transition-colors hover:text-[#1F6F68]"
              >
                <span>{t.explorer.openDoi}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </a>
            )}
            {safeSourceUrl && (
              <a
                href={safeSourceUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 rounded-lg border border-[#1F6F68]/25 bg-[#E7F2F0]/60 px-3 py-1 font-mono text-xs font-semibold text-[#1F6F68] transition-colors hover:bg-[#1F6F68] hover:text-[#FAF8F5]"
              >
                <span>{t.explorer.openSource}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </a>
            )}
          </div>
        </div>
      </article>
    );
  };

  return (
    <section id="explorer" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
      <SectionHeader
        sectionNum={t.explorer.sectionNum}
        title={t.explorer.title}
        lede={t.explorer.lede}
      />

      {slice.loading ? (
        <StateCard variant="loading" heightClass="min-h-[380px]" />
      ) : slice.error || !slice.data ? (
        <StateCard variant="error" detail={slice.error} heightClass="min-h-[300px]" />
      ) : (
        <div className="space-y-6">
          {/* Filter & Search Toolbar */}
          <div className="rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-4 shadow-editorial sm:p-5">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
              {/* Search Box */}
              <div className="relative md:col-span-5">
                <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#556266]" />
                <input
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t.explorer.searchPlaceholder}
                  aria-label={t.explorer.searchPlaceholder}
                  className="w-full rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] py-2.5 pl-10 pr-3.5 text-sm text-[#1C2526] placeholder-[#556266]/70 transition-colors focus:border-[#1F6F68] focus:bg-[#FFFDF9] focus:outline-none focus:ring-2 focus:ring-[#1F6F68]/15"
                />
              </div>

              {/* Therapy Select */}
              <div className="md:col-span-2">
                <select
                  value={therapyFilter}
                  onChange={(e) => setTherapyFilter(e.target.value)}
                  aria-label={t.explorer.allTherapies}
                  className="w-full rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] px-3 py-2.5 text-sm text-[#1C2526] focus:border-[#1F6F68] focus:bg-[#FFFDF9] focus:outline-none focus:ring-2 focus:ring-[#1F6F68]/15"
                >
                  <option value="all">{t.explorer.allTherapies}</option>
                  {therapyOptions.map((id) => (
                    <option key={id} value={id}>
                      {translateTherapy(id, lang)}
                    </option>
                  ))}
                </select>
              </div>

              {/* Study Design Select */}
              <div className="md:col-span-3">
                <select
                  value={designFilter}
                  onChange={(e) => setDesignFilter(e.target.value)}
                  aria-label={t.explorer.allDesigns}
                  className="w-full rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] px-3 py-2.5 text-sm text-[#1C2526] focus:border-[#1F6F68] focus:bg-[#FFFDF9] focus:outline-none focus:ring-2 focus:ring-[#1F6F68]/15"
                >
                  <option value="all">{t.explorer.allDesigns}</option>
                  {designOptions.map((des) => (
                    <option key={des} value={des}>
                      {translateDesign(des, lang)}
                    </option>
                  ))}
                </select>
              </div>

              {/* Outcome Direction Select */}
              <div className="md:col-span-2">
                <select
                  value={directionFilter}
                  onChange={(e) => setDirectionFilter(e.target.value)}
                  aria-label={t.explorer.allDirections}
                  className="w-full rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] px-3 py-2.5 text-sm text-[#1C2526] focus:border-[#1F6F68] focus:bg-[#FFFDF9] focus:outline-none focus:ring-2 focus:ring-[#1F6F68]/15"
                >
                  <option value="all">{t.explorer.allDirections}</option>
                  <option value="significant_improvement">
                    {t.treatments.directions.significant_improvement}
                  </option>
                  <option value="partial_improvement">
                    {t.treatments.directions.partial_improvement}
                  </option>
                  <option value="no_difference">
                    {t.treatments.directions.no_difference}
                  </option>
                  <option value="inconclusive">
                    {t.treatments.directions.inconclusive}
                  </option>
                </select>
              </div>
            </div>

            {/* Secondary Controls Row */}
            <div className="mt-3.5 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E0D8]/75 pt-3.5">
              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={() => setVerifiedOnly((v) => !v)}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition-all ${
                    verifiedOnly
                      ? 'border-[#1F6F68] bg-[#1F6F68] text-[#FAF8F5]'
                      : 'border-[#E5E0D8] bg-[#FAF8F5] text-[#556266] hover:border-[#1F6F68]/40 hover:text-[#1C2526]'
                  }`}
                >
                  <ShieldCheck className="h-3.5 w-3.5" />
                  <span>{t.explorer.verifiedOnly}</span>
                </button>

                {hasActiveFilters && (
                  <button
                    type="button"
                    onClick={resetAll}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#D97742] hover:underline"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    <span>{t.explorer.resetFilters}</span>
                  </button>
                )}
              </div>

              <p className="font-mono text-xs text-[#556266]">
                {t.explorer.showingCount
                  .replace('{shown}', formatNumber(filtered.length, lang))
                  .replace('{total}', formatNumber(studies.length, lang))}
              </p>
            </div>
          </div>

          {/* Study Results List */}
          {pageItems.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#C9C3B8] bg-[#F2EFE9]/55 p-10 text-center">
              <h3 className="font-serif text-lg font-semibold text-[#1C2526]">
                {t.explorer.noMatchesTitle}
              </h3>
              <p className="mt-1.5 text-sm text-[#556266]">{t.explorer.noMatchesBody}</p>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={resetAll}
                  className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-[#1F6F68] px-4 py-2 text-xs font-semibold text-[#FAF8F5] hover:bg-[#16534E]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  {t.explorer.resetFilters}
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-4">{pageItems.map(renderStudyCard)}</div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between gap-4 pt-2">
              <button
                type="button"
                disabled={safePage <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E0D8] bg-[#FFFDF9] px-3.5 py-2 text-xs font-semibold text-[#1C2526] transition-colors hover:border-[#1F6F68]/40 hover:text-[#1F6F68] disabled:cursor-not-allowed disabled:opacity-45"
              >
                <ChevronLeft className="h-4 w-4" />
                <span>{t.explorer.prevPage}</span>
              </button>

              <span className="font-mono text-xs text-[#556266]">
                {t.explorer.pageOf
                  .replace('{page}', String(safePage))
                  .replace('{totalPages}', String(totalPages))}
              </span>

              <button
                type="button"
                disabled={safePage >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E0D8] bg-[#FFFDF9] px-3.5 py-2 text-xs font-semibold text-[#1C2526] transition-colors hover:border-[#1F6F68]/40 hover:text-[#1F6F68] disabled:cursor-not-allowed disabled:opacity-45"
              >
                <span>{t.explorer.nextPage}</span>
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
