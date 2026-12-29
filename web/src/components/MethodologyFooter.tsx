import React from 'react';
import {
  ArrowUpRight,
  Database,
  HeartPulse,
  Layers,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import type { DatasetSlice, MetadataData } from '../types/data';
import { formatDateTime, formatNumber, formatPercent, safeExternalUrl } from '../utils/formatters';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface MethodologyFooterProps {
  slice: DatasetSlice<MetadataData>;
}

export const MethodologyFooter: React.FC<MethodologyFooterProps> = ({ slice }) => {
  const { lang, t } = useLanguage();
  const meta = slice.data;

  const formatExtractionMethodName = (key: string): string => {
    const dict = t.explorer.extractionMethods as Record<string, string>;
    return dict[key] || key.replace(/_/g, ' ');
  };

  return (
    <footer
      id="methodology"
      className="border-t border-[#E5E0D8] bg-[#F2EFE9]/80 pb-16 pt-16 sm:pb-20 sm:pt-20"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <SectionHeader
          sectionNum={t.methodology.sectionNum}
          title={t.methodology.title}
          lede={t.methodology.lede}
        />

        {slice.loading ? (
          <StateCard variant="loading" heightClass="min-h-[260px]" />
        ) : slice.error || !meta ? (
          <StateCard variant="error" detail={slice.error} heightClass="min-h-[220px]" />
        ) : (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Column 1: Pipeline Stack & Provenance */}
            <div className="rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
              <div className="flex items-center gap-2 text-[#1F6F68]">
                <Layers className="h-4 w-4" />
                <h3 className="font-serif text-lg font-semibold text-[#1C2526]">
                  {t.methodology.architectureTitle}
                </h3>
              </div>

              <dl className="mt-5 space-y-3.5 text-sm">
                <div className="border-b border-[#E5E0D8]/70 pb-2.5">
                  <dt className="font-mono text-[11px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.orchestrator}
                  </dt>
                  <dd className="mt-0.5 font-medium text-[#1C2526]">
                    {meta.stack.orchestrator}
                  </dd>
                </div>
                <div className="border-b border-[#E5E0D8]/70 pb-2.5">
                  <dt className="font-mono text-[11px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.compute}
                  </dt>
                  <dd className="mt-0.5 font-medium text-[#1C2526]">{meta.stack.compute}</dd>
                </div>
                <div className="border-b border-[#E5E0D8]/70 pb-2.5">
                  <dt className="font-mono text-[11px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.extractor}
                  </dt>
                  <dd className="mt-0.5 font-medium text-[#1C2526]">{meta.stack.extractor}</dd>
                </div>
                <div className="flex items-center justify-between pt-1 font-mono text-xs text-[#556266]">
                  <span>
                    {t.methodology.pipelineVersion}:{' '}
                    <strong className="text-[#1C2526]">v{meta.pipeline_version}</strong>
                  </span>
                </div>
                <div className="font-mono text-[11px] text-[#556266]">
                  {t.methodology.lastGenerated}: {formatDateTime(meta.generated_at, lang)}
                </div>
              </dl>
            </div>

            {/* Column 2: Integrated Scientific Sources */}
            <div className="rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
              <div className="flex items-center gap-2 text-[#1F6F68]">
                <Database className="h-4 w-4" />
                <h3 className="font-serif text-lg font-semibold text-[#1C2526]">
                  {t.methodology.sourcesTitle}
                </h3>
              </div>

              <ul className="mt-5 space-y-3">
                {meta.sources.map((src) => {
                  const safeUrl = safeExternalUrl(src.url);
                  return (
                    <li
                      key={src.id}
                      className="rounded-xl border border-[#E5E0D8]/90 bg-[#FAF8F5] px-3.5 py-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        {safeUrl ? (
                          <a
                            href={safeUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-sm font-semibold text-[#1C2526] transition-colors hover:text-[#1F6F68]"
                          >
                            <span>{src.name}</span>
                            <ArrowUpRight className="h-3.5 w-3.5 text-[#1F6F68]" />
                          </a>
                        ) : (
                          <span className="text-sm font-semibold text-[#1C2526]">{src.name}</span>
                        )}
                        <span className="shrink-0 rounded-md bg-[#E7F2F0] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#1F6F68]">
                          {formatNumber(src.records_ingested, lang)}
                        </span>
                      </div>
                      <p className="mt-1 font-mono text-[10.5px] text-[#556266]">
                        {formatNumber(src.records_ingested, lang)} {t.methodology.recordsIngested}
                      </p>
                    </li>
                  );
                })}
              </ul>
            </div>

            {/* Column 3: Data Quality Gate Scorecard */}
            <div className="rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial">
              <div className="flex items-center gap-2 text-[#1F6F68]">
                <ShieldCheck className="h-4 w-4" />
                <h3 className="font-serif text-lg font-semibold text-[#1C2526]">
                  {t.methodology.qualityGateTitle}
                </h3>
              </div>

              {/* Pass Rate Bar */}
              <div className="mt-5 rounded-xl border border-[#1F6F68]/20 bg-[#E7F2F0]/45 p-4">
                <div className="flex items-baseline justify-between">
                  <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[#1F6F68]">
                    {t.methodology.passRate}
                  </span>
                  <span className="tabular-nums-strict font-serif text-2xl font-semibold text-[#1F6F68]">
                    {formatPercent(meta.quality_gate.pass_rate_pct, lang, 1)}
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-[#FAF8F5]">
                  <div
                    className="h-full rounded-full bg-[#1F6F68] transition-all"
                    style={{
                      width: `${Math.min(100, Math.max(0, meta.quality_gate.pass_rate_pct))}%`,
                    }}
                  />
                </div>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2.5">
                <div className="rounded-lg border border-[#E5E0D8] bg-[#FAF8F5] p-3">
                  <span className="block font-mono text-[10px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.quoteVerified}
                  </span>
                  <span className="mt-1 block font-mono text-base font-semibold text-[#1F6F68]">
                    {formatNumber(meta.quality_gate.quote_verified_count, lang)}
                  </span>
                </div>
                <div className="rounded-lg border border-[#E5E0D8] bg-[#FAF8F5] p-3">
                  <span className="block font-mono text-[10px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.quarantined}
                  </span>
                  <span className="mt-1 block font-mono text-base font-semibold text-[#D97742]">
                    {formatNumber(meta.quality_gate.quarantined_count, lang)}
                  </span>
                </div>
                <div className="rounded-lg border border-[#E5E0D8] bg-[#FAF8F5] p-3">
                  <span className="block font-mono text-[10px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.totalCandidates}
                  </span>
                  <span className="mt-1 block font-mono text-base font-semibold text-[#1C2526]">
                    {formatNumber(meta.quality_gate.total_candidates, lang)}
                  </span>
                </div>
                <div className="rounded-lg border border-[#E5E0D8] bg-[#FAF8F5] p-3">
                  <span className="block font-mono text-[10px] uppercase tracking-wider text-[#556266]">
                    {t.methodology.extractedRecords}
                  </span>
                  <span className="mt-1 block font-mono text-base font-semibold text-[#1C2526]">
                    {formatNumber(meta.quality_gate.extracted_records, lang)}
                  </span>
                </div>
              </div>

              {meta.quality_gate.extraction_methods &&
                Object.keys(meta.quality_gate.extraction_methods).length > 0 && (
                  <div className="mt-4 border-t border-[#E5E0D8]/80 pt-3.5">
                    <p className="font-mono text-[10.5px] uppercase tracking-wider text-[#556266]">
                      {t.methodology.extractionBreakdown}
                    </p>
                    <div className="mt-2 space-y-1.5">
                      {Object.entries(meta.quality_gate.extraction_methods).map(([key, count]) => (
                        <div
                          key={key}
                          className="flex items-center justify-between text-xs text-[#556266]"
                        >
                          <span>{formatExtractionMethodName(key)}</span>
                          <span className="font-mono font-semibold text-[#1C2526]">
                            {formatNumber(count, lang)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
            </div>
          </div>
        )}

        {/* Prominent Medical Disclaimer & Crisis Support */}
        <div className="mt-8 rounded-2xl border border-[#D97742]/30 bg-[#FFFDF9] p-6 sm:p-7">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#FBF0E9] text-[#D97742]">
              <HeartPulse className="h-5 w-5" />
            </div>
            <div className="space-y-2.5">
              <h3 className="font-serif text-lg font-semibold text-[#1C2526]">
                {t.methodology.disclaimerTitle}
              </h3>
              <p className="text-sm leading-relaxed text-[#556266]">
                {t.methodology.disclaimerBody}
              </p>
              <p className="rounded-xl border border-[#1F6F68]/15 bg-[#E7F2F0]/45 px-4 py-3 text-xs leading-relaxed text-[#1C2526]">
                {t.methodology.crisisSupport}
              </p>
            </div>
          </div>
        </div>

        {/* Dignified AI-Agent Engineering & Literature Review Transparency Note */}
        <div className="mt-5 flex gap-4 rounded-2xl border border-[#E5E0D8] bg-[#FAF8F5] p-5 sm:p-6">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#E7F2F0] text-[#1F6F68]">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h4 className="font-serif text-base font-semibold text-[#1C2526]">
              {t.methodology.aiNoteTitle}
            </h4>
            <p className="mt-1 text-xs leading-relaxed text-[#556266] sm:text-sm">
              {t.methodology.aiNoteBody}
            </p>
          </div>
        </div>

        {/* Minimal Editorial Colophon */}
        <div className="mt-10 flex flex-col items-center justify-between gap-2 border-t border-[#E5E0D8] pt-6 text-xs text-[#556266] sm:flex-row">
          <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#1F6F68]">
            {t.brand.badge}
          </span>
          <span>{t.methodology.colophonTagline}</span>
        </div>
      </div>
    </footer>
  );
};
