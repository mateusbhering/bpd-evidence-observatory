import React, { useEffect, useMemo, useState } from 'react';
import type { EChartsCoreOption } from 'echarts';
import { ChevronDown, ChevronUp, Info } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { translateTherapy } from '../i18n/translations';
import type { DatasetSlice, TherapyEfficacyData, TherapyEfficacyItem } from '../types/data';
import { escapeHtml, formatNumber, formatPercent } from '../utils/formatters';
import { EChartBox } from './ui/EChartBox';
import { EditorialChartCard } from './ui/EditorialChartCard';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface TherapyEfficacySectionProps {
  slice: DatasetSlice<TherapyEfficacyData>;
}

interface ComputedTherapyRow {
  therapy: TherapyEfficacyItem;
  label: string;
  total: number;
  significant: number;
  partial: number;
  noDiff: number;
  inconclusive: number;
  positivePct: number;
}

const DIRECTION_COLORS = {
  significant_improvement: '#1F6F68',
  partial_improvement: '#68A89D',
  no_difference: '#C9C3B8',
  inconclusive: '#DFC6A8',
};

export const TherapyEfficacySection: React.FC<TherapyEfficacySectionProps> = ({ slice }) => {
  const { lang, t } = useLanguage();
  const [mode, setMode] = useState<'pct' | 'count'>('pct');
  const [selectedDomain, setSelectedDomain] = useState<string>('all');
  const [showProfiles, setShowProfiles] = useState<boolean>(false);
  const [isMobile, setIsMobile] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth < 640 : false
  );

  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return;
    const mq = window.matchMedia('(max-width: 639px)');
    const onChange = (e: MediaQueryListEvent) => setIsMobile(e.matches);
    setIsMobile(mq.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  const data = slice.data;

  const domainLabel = useMemo(() => {
    if (selectedDomain === 'all' || !data) return t.treatments.domainAll;
    const found = data.outcome_domains.find((d) => d.domain_id === selectedDomain);
    if (!found) return selectedDomain;
    return lang === 'pt' ? found.label_pt : found.label_en;
  }, [selectedDomain, data, lang, t]);

  const rows: ComputedTherapyRow[] = useMemo(() => {
    if (!data?.therapies?.length) return [];

    const computed = data.therapies
      .map((therapy) => {
        const label = lang === 'pt' ? therapy.name_pt : therapy.name_en;
        if (selectedDomain === 'all') {
          const sig = therapy.directions?.significant_improvement ?? 0;
          const par = therapy.directions?.partial_improvement ?? 0;
          const noD = therapy.directions?.no_difference ?? 0;
          const inc = therapy.directions?.inconclusive ?? 0;
          const sum = sig + par + noD + inc;
          const total = sum > 0 ? sum : therapy.total_studies;
          const conclusive = sig + par + noD;
          const positivePct =
            typeof therapy.positive_rate_pct === 'number'
              ? therapy.positive_rate_pct
              : conclusive > 0
                ? ((sig + par) / conclusive) * 100
                : 0;
          return {
            therapy,
            label,
            total,
            significant: sig,
            partial: par,
            noDiff: noD,
            inconclusive: inc,
            positivePct,
          };
        }

        const dom = therapy.by_outcome_domain?.find((d) => d.domain_id === selectedDomain);
        const sig = dom?.significant_improvement ?? 0;
        const par = dom?.partial_improvement ?? 0;
        const noD = dom?.no_difference ?? 0;
        const inc = dom?.inconclusive ?? 0;
        const total = dom?.total ?? sig + par + noD + inc;
        const conclusive = sig + par + noD;
        const positivePct = conclusive > 0 ? ((sig + par) / conclusive) * 100 : 0;

        return {
          therapy,
          label,
          total,
          significant: sig,
          partial: par,
          noDiff: noD,
          inconclusive: inc,
          positivePct,
        };
      })
      .filter((r) => r.total > 0);

    // Sort descending by total studies (keep pharmacotherapy gracefully sorted by volume/positive)
    computed.sort((a, b) => b.total - a.total || b.positivePct - a.positivePct);
    return computed;
  }, [data, lang, selectedDomain]);

  const chartOption: EChartsCoreOption = useMemo(() => {
    // Reverse for horizontal bar so top row has highest total
    const ordered = [...rows].reverse();
    const categories = ordered.map((r) =>
      isMobile ? translateTherapy(r.therapy.therapy_id, lang) : r.label
    );

    const makeSeriesData = (
      getter: (r: ComputedTherapyRow) => number
    ) =>
      ordered.map((r) => {
        const raw = getter(r);
        if (mode === 'pct') {
          return r.total > 0 ? Number(((raw / r.total) * 100).toFixed(1)) : 0;
        }
        return raw;
      });

    return {
      animationDuration: 550,
      animationEasing: 'cubicOut',
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(31, 111, 104, 0.05)' } },
        backgroundColor: '#FFFDF9',
        borderColor: '#E5E0D8',
        borderWidth: 1,
        padding: [12, 14],
        textStyle: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [];
          if (!list.length) return '';
          const idx = (list[0] as { dataIndex?: number }).dataIndex ?? 0;
          const row = ordered[idx];
          if (!row) return '';
          const pct = (v: number) =>
            row.total > 0 ? formatPercent((v / row.total) * 100, lang, 1) : '0%';
          const items = [
            {
              color: DIRECTION_COLORS.significant_improvement,
              name: t.treatments.directions.significant_improvement,
              val: row.significant,
            },
            {
              color: DIRECTION_COLORS.partial_improvement,
              name: t.treatments.directions.partial_improvement,
              val: row.partial,
            },
            {
              color: DIRECTION_COLORS.no_difference,
              name: t.treatments.directions.no_difference,
              val: row.noDiff,
            },
            {
              color: DIRECTION_COLORS.inconclusive,
              name: t.treatments.directions.inconclusive,
              val: row.inconclusive,
            },
          ];

          return `
            <div style="min-width: 240px;">
              <div style="font-family: 'Fraunces', serif; font-weight: 600; font-size: 14px; color: #1C2526; margin-bottom: 4px;">
                ${escapeHtml(row.label)}
              </div>
              <div style="font-size: 11px; color: #556266; margin-bottom: 8px;">
                ${escapeHtml(formatNumber(row.total, lang))} ${escapeHtml(t.treatments.stats.studies)} ·
                <strong style="color: #1F6F68;">${escapeHtml(formatPercent(row.positivePct, lang, 1))}</strong> ${escapeHtml(t.treatments.stats.positiveRate)}
              </div>
              <div style="border-top: 1px solid #E5E0D8; padding-top: 6px; display: flex; flex-direction: column; gap: 4px;">
                ${items
                  .map(
                    (it) => `
                  <div style="display: flex; justify-content: space-between; align-items: center; gap: 16px;">
                    <span style="display: inline-flex; align-items: center; gap: 6px; color: #556266;">
                      <span style="width: 9px; height: 9px; border-radius: 2px; background: ${it.color}; display: inline-block;"></span>
                      ${escapeHtml(it.name)}
                    </span>
                    <span style="font-family: 'JetBrains Mono', monospace; font-weight: 600; color: #1C2526;">
                      ${escapeHtml(formatNumber(it.val, lang))} <span style="font-weight: 400; color: #556266;">(${escapeHtml(pct(it.val))})</span>
                    </span>
                  </div>`
                  )
                  .join('')}
              </div>
              <div style="margin-top: 8px; padding-top: 6px; border-top: 1px solid #E5E0D8; font-size: 11px; color: #556266;">
                ${escapeHtml(formatNumber(row.therapy.rct_count, lang))} ${escapeHtml(t.treatments.stats.rcts)} ·
                ${escapeHtml(formatNumber(row.therapy.meta_analysis_count, lang))} ${escapeHtml(t.treatments.stats.metaAnalyses)} ·
                ${escapeHtml(formatNumber(row.therapy.clinical_trials_count, lang))} ${escapeHtml(t.treatments.stats.trials)}
              </div>
            </div>
          `;
        },
      },
      legend: {
        top: 0,
        left: 0,
        itemWidth: 12,
        itemHeight: 12,
        itemGap: 18,
        icon: 'roundRect',
        textStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
      },
      grid: {
        left: 16,
        right: 44,
        top: 44,
        bottom: 24,
        containLabel: true,
      },
      xAxis: {
        type: 'value',
        max: mode === 'pct' ? 100 : undefined,
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
          formatter: (v: number) => (mode === 'pct' ? `${v}%` : formatNumber(v, lang)),
        },
        splitLine: {
          lineStyle: { color: '#E5E0D8', type: 'dashed' },
        },
      },
      yAxis: {
        type: 'category',
        data: categories,
        axisLine: { lineStyle: { color: '#E5E0D8' } },
        axisTick: { show: false },
        axisLabel: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: isMobile ? 11.5 : 12.5,
          fontWeight: 500,
          width: isMobile ? 112 : 210,
          overflow: 'truncate',
        },
      },
      series: [
        {
          name: t.treatments.directions.significant_improvement,
          type: 'bar',
          stack: 'efficacy',
          barMaxWidth: 28,
          itemStyle: { color: DIRECTION_COLORS.significant_improvement, borderRadius: [3, 0, 0, 3] },
          data: makeSeriesData((r) => r.significant),
          label: {
            show: mode === 'pct',
            position: 'inside',
            color: '#FAF8F5',
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: 10.5,
            fontWeight: 600,
            formatter: (p: { value?: number }) =>
              typeof p.value === 'number' && p.value >= 14 ? `${Math.round(p.value)}%` : '',
          },
        },
        {
          name: t.treatments.directions.partial_improvement,
          type: 'bar',
          stack: 'efficacy',
          barMaxWidth: 28,
          itemStyle: { color: DIRECTION_COLORS.partial_improvement },
          data: makeSeriesData((r) => r.partial),
        },
        {
          name: t.treatments.directions.no_difference,
          type: 'bar',
          stack: 'efficacy',
          barMaxWidth: 28,
          itemStyle: { color: DIRECTION_COLORS.no_difference },
          data: makeSeriesData((r) => r.noDiff),
        },
        {
          name: t.treatments.directions.inconclusive,
          type: 'bar',
          stack: 'efficacy',
          barMaxWidth: 28,
          itemStyle: { color: DIRECTION_COLORS.inconclusive, borderRadius: [0, 3, 3, 0] },
          data: makeSeriesData((r) => r.inconclusive),
          label: {
            show: true,
            position: 'right',
            distance: 8,
            color: '#556266',
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: 11,
            formatter: (p: { dataIndex?: number }) => {
              const row = ordered[p.dataIndex ?? 0];
              if (!row) return '';
              return `n=${formatNumber(row.total, lang)}`;
            },
          },
        },
      ],
    };
  }, [rows, mode, lang, t, isMobile]);

  const activeBadge =
    selectedDomain === 'all'
      ? mode === 'pct'
        ? t.treatments.modePct
        : t.treatments.modeCount
      : `${domainLabel} · ${mode === 'pct' ? t.treatments.modePct : t.treatments.modeCount}`;

  const chartHeight = Math.max(320, rows.length * 48 + 90);

  return (
    <section id="treatments" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
      <SectionHeader
        sectionNum={t.treatments.sectionNum}
        title={t.treatments.title}
        lede={t.treatments.lede}
      />

      {slice.loading ? (
        <StateCard variant="loading" heightClass="min-h-[420px]" />
      ) : slice.error || !data ? (
        <StateCard variant="error" detail={slice.error} heightClass="min-h-[340px]" />
      ) : (
        <div className="space-y-6">
          <EditorialChartCard
            eyebrow={t.treatments.figureEyebrow}
            title={t.treatments.chartTitle}
            subtitle={t.treatments.chartSubtitle}
            activeContextBadge={activeBadge}
            sourceCaption={t.treatments.sourceCaption}
            exportFilename={`tpb-eficacia-tratamentos-${selectedDomain}-${mode}-${lang}`}
            controls={
              <>
                {/* Outcome Domain Filter Chips */}
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="mr-1 text-xs font-semibold text-[#556266]">
                    {t.treatments.domainFilterLabel}
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedDomain('all')}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-all ${
                      selectedDomain === 'all'
                        ? 'border-[#1F6F68] bg-[#1F6F68] text-[#FAF8F5]'
                        : 'border-[#E5E0D8] bg-[#FAF8F5] text-[#556266] hover:border-[#1F6F68]/40 hover:text-[#1C2526]'
                    }`}
                  >
                    {t.treatments.domainAll}
                  </button>
                  {data.outcome_domains.map((domain) => {
                    const active = selectedDomain === domain.domain_id;
                    return (
                      <button
                        key={domain.domain_id}
                        type="button"
                        onClick={() => setSelectedDomain(domain.domain_id)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium transition-all ${
                          active
                            ? 'border-[#1F6F68] bg-[#1F6F68] text-[#FAF8F5]'
                            : 'border-[#E5E0D8] bg-[#FAF8F5] text-[#556266] hover:border-[#1F6F68]/40 hover:text-[#1C2526]'
                        }`}
                      >
                        {lang === 'pt' ? domain.label_pt : domain.label_en}
                      </button>
                    );
                  })}
                </div>

                {/* Proportion (%) vs Study Count Toggle */}
                <div className="inline-flex shrink-0 items-center rounded-lg border border-[#E5E0D8] bg-[#F2EFE9] p-0.5 text-xs">
                  <button
                    type="button"
                    onClick={() => setMode('pct')}
                    className={`rounded-md px-3 py-1 font-semibold transition-all ${
                      mode === 'pct'
                        ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                        : 'text-[#556266] hover:text-[#1C2526]'
                    }`}
                  >
                    {t.treatments.modePct}
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode('count')}
                    className={`rounded-md px-3 py-1 font-semibold transition-all ${
                      mode === 'count'
                        ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                        : 'text-[#556266] hover:text-[#1C2526]'
                    }`}
                  >
                    {t.treatments.modeCount}
                  </button>
                </div>
              </>
            }
          >
            {rows.length === 0 ? (
              <StateCard variant="empty" heightClass="min-h-[240px]" />
            ) : (
              <EChartBox
                option={chartOption}
                style={{ height: `${chartHeight}px` }}
                ariaLabel={t.treatments.chartTitle}
              />
            )}
          </EditorialChartCard>

          {/* Expandable Modality Profiles */}
          <div>
            <button
              type="button"
              onClick={() => setShowProfiles((prev) => !prev)}
              className="inline-flex items-center gap-2 rounded-lg border border-[#E5E0D8] bg-[#FFFDF9] px-4 py-2 text-xs font-semibold text-[#1C2526] transition-colors hover:border-[#1F6F68]/40 hover:text-[#1F6F68]"
            >
              {showProfiles ? (
                <ChevronUp className="h-4 w-4 text-[#1F6F68]" />
              ) : (
                <ChevronDown className="h-4 w-4 text-[#1F6F68]" />
              )}
              <span>
                {showProfiles ? t.treatments.cardsToggleHide : t.treatments.cardsToggleShow} (
                {data.therapies.length})
              </span>
            </button>

            {showProfiles && (
              <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {data.therapies.map((therapy) => {
                  const categoryLabel =
                    therapy.category === 'pharmacotherapy'
                      ? t.treatments.categoryLabels.pharmacotherapy
                      : therapy.category === 'digital'
                        ? t.treatments.categoryLabels.digital
                        : therapy.category === 'generalist'
                          ? t.treatments.categoryLabels.generalist
                          : t.treatments.categoryLabels.psychotherapy;

                  return (
                    <div
                      key={therapy.therapy_id}
                      className="flex flex-col justify-between rounded-xl border border-[#E5E0D8] bg-[#FFFDF9] p-5"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-[#1F6F68]">
                            {therapy.therapy_id}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              therapy.category === 'pharmacotherapy'
                                ? 'bg-[#FBF0E9] text-[#D97742]'
                                : 'bg-[#E7F2F0] text-[#1F6F68]'
                            }`}
                          >
                            {categoryLabel}
                          </span>
                        </div>
                        <h4 className="mt-2 font-serif text-base font-semibold text-[#1C2526]">
                          {lang === 'pt' ? therapy.name_pt : therapy.name_en}
                        </h4>
                        <p className="mt-1.5 text-xs leading-relaxed text-[#556266]">
                          {lang === 'pt' ? therapy.description_pt : therapy.description_en}
                        </p>
                      </div>

                      <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-[#E5E0D8]/80 pt-3 font-mono text-[11px] text-[#556266]">
                        <span className="font-semibold text-[#1F6F68]">
                          {formatPercent(therapy.positive_rate_pct, lang, 1)} +
                        </span>
                        <span>
                          {formatNumber(therapy.total_studies, lang)} {t.treatments.stats.studies}
                        </span>
                        <span>
                          {formatNumber(therapy.rct_count, lang)} {t.treatments.stats.rcts}
                        </span>
                        <span>
                          {formatNumber(therapy.meta_analysis_count, lang)}{' '}
                          {t.treatments.stats.metaAnalyses}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Clinical Note Callout */}
          <aside className="flex gap-4 rounded-2xl border border-[#1F6F68]/20 bg-[#E7F2F0]/45 p-5 sm:p-6">
            <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#1F6F68]/10 text-[#1F6F68]">
              <Info className="h-5 w-5" />
            </div>
            <div>
              <h4 className="font-serif text-base font-semibold text-[#1C2526]">
                {t.treatments.clinicalNoteTitle}
              </h4>
              <p className="mt-1.5 text-sm leading-relaxed text-[#556266]">
                {t.treatments.clinicalNoteBody}
              </p>
            </div>
          </aside>
        </div>
      )}
    </section>
  );
};
