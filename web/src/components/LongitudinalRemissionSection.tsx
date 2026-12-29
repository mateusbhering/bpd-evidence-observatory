import React, { useMemo } from 'react';
import type { EChartsCoreOption } from 'echarts';
import { ArrowUpRight, BookMarked, CheckCircle2, Compass } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import type { DatasetSlice, LongitudinalBenchmarksData } from '../types/data';
import { buildDoiUrl, escapeHtml, formatNumber, formatPercent } from '../utils/formatters';
import { EChartBox } from './ui/EChartBox';
import { EditorialChartCard } from './ui/EditorialChartCard';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface LongitudinalRemissionSectionProps {
  slice: DatasetSlice<LongitudinalBenchmarksData>;
}

export const LongitudinalRemissionSection: React.FC<LongitudinalRemissionSectionProps> = ({
  slice,
}) => {
  const { lang, t } = useLanguage();
  const data = slice.data;

  const trajectory = useMemo(() => {
    const raw = data?.remission_trajectory ?? [];
    return [...raw].sort((a, b) => a.years_followup - b.years_followup);
  }, [data]);

  const chartOption: EChartsCoreOption = useMemo(() => {
    const xLabels = trajectory.map((pt) => `${pt.years_followup} ${t.remission.yearsUnit}`);

    return {
      animationDuration: 700,
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#FFFDF9',
        borderColor: '#E5E0D8',
        borderWidth: 1,
        padding: [12, 14],
        textStyle: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
        axisPointer: {
          type: 'line',
          lineStyle: { color: '#1F6F68', width: 1, type: 'dashed' },
        },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [];
          const idx = (list[0] as { dataIndex?: number })?.dataIndex ?? 0;
          const pt = trajectory[idx];
          if (!pt) return '';
          const note = lang === 'pt' ? pt.note_pt : pt.note_en;
          return `
            <div style="max-width: 280px; white-space: normal;">
              <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #1F6F68; text-transform: uppercase;">
                ${escapeHtml(String(pt.years_followup))} ${escapeHtml(t.remission.yearsUnit)}
              </div>
              <div style="font-family: 'Fraunces', serif; font-size: 22px; font-weight: 600; color: #1C2526; margin: 2px 0;">
                ${escapeHtml(formatPercent(pt.remission_pct, lang, 1))}
              </div>
              <div style="font-size: 12px; color: #556266; line-height: 1.45;">
                ${escapeHtml(note)}
              </div>
              <div style="margin-top: 8px; padding-top: 6px; border-top: 1px solid #E5E0D8; font-size: 11px; color: #556266;">
                <strong style="color:#1C2526;">${escapeHtml(pt.cohort)}</strong><br/>
                ${escapeHtml(pt.citation)}
              </div>
            </div>
          `;
        },
      },
      grid: {
        left: 16,
        right: 28,
        top: 38,
        bottom: 42,
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: xLabels,
        name: t.remission.xAxisLabel,
        nameLocation: 'middle',
        nameGap: 28,
        nameTextStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 11.5,
          fontWeight: 500,
        },
        axisLine: { lineStyle: { color: '#E5E0D8' } },
        axisLabel: {
          color: '#1C2526',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11.5,
          fontWeight: 500,
        },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        interval: 20,
        name: t.remission.yAxisLabel,
        nameTextStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 11.5,
          align: 'left',
        },
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
          formatter: '{value}%',
        },
        splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
      },
      series: [
        {
          name: t.remission.symptomaticTitle,
          type: 'line',
          smooth: 0.35,
          symbol: 'circle',
          symbolSize: 10,
          itemStyle: {
            color: '#1F6F68',
            borderColor: '#FFFDF9',
            borderWidth: 2.5,
          },
          lineStyle: {
            width: 3.5,
            color: '#1F6F68',
          },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(31, 111, 104, 0.28)' },
                { offset: 0.75, color: 'rgba(104, 168, 157, 0.08)' },
                { offset: 1, color: 'rgba(31, 111, 104, 0.01)' },
              ],
            },
          },
          label: {
            show: true,
            position: 'top',
            distance: 10,
            color: '#1C2526',
            fontFamily: '"Fraunces", serif',
            fontSize: 13,
            fontWeight: 600,
            formatter: (p: { value?: number }) =>
              typeof p.value === 'number' ? formatPercent(p.value, lang, 0) : '',
          },
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: { color: '#D97742', type: 'dotted', width: 1.5 },
            label: {
              show: true,
              position: 'insideEndTop',
              color: '#D97742',
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: 10.5,
              formatter: '50%',
            },
            data: [{ yAxis: 50 }],
          },
          data: trajectory.map((pt) => pt.remission_pct),
        },
      ],
    };
  }, [trajectory, lang, t]);

  return (
    <section
      id="remission"
      className="border-y border-[#E5E0D8] bg-[#F2EFE9]/55 py-16 sm:py-20"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <SectionHeader
          sectionNum={t.remission.sectionNum}
          title={t.remission.title}
          lede={t.remission.lede}
        />

        {slice.loading ? (
          <StateCard variant="loading" heightClass="min-h-[420px]" />
        ) : slice.error || !data ? (
          <StateCard variant="error" detail={slice.error} heightClass="min-h-[340px]" />
        ) : (
          <div className="space-y-10">
            {/* Editorial Longitudinal Remission Curve Card (with HD PNG Export) */}
            <EditorialChartCard
              eyebrow={t.remission.figureEyebrow}
              title={t.remission.chartTitle}
              subtitle={t.remission.chartSubtitle}
              activeContextBadge="MSAD · Zanarini et al."
              sourceCaption={t.remission.sourceCaption}
              exportFilename={`tpb-curva-remissao-longitudinal-${lang}`}
              footerExtra={
                <div className="rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] p-5">
                  <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#1F6F68]">
                    {t.remission.distinctionTitle}
                  </p>
                  <div className="mt-3 grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="flex gap-3 rounded-lg border border-[#1F6F68]/15 bg-[#E7F2F0]/45 p-3.5">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#1F6F68]" />
                      <div>
                        <h4 className="text-xs font-bold uppercase tracking-wide text-[#1F6F68]">
                          {t.remission.symptomaticTitle}
                        </h4>
                        <p className="mt-1 text-xs leading-relaxed text-[#556266]">
                          {t.remission.symptomaticBody}
                        </p>
                      </div>
                    </div>
                    <div className="flex gap-3 rounded-lg border border-[#D97742]/20 bg-[#FBF0E9]/50 p-3.5">
                      <Compass className="mt-0.5 h-4 w-4 shrink-0 text-[#D97742]" />
                      <div>
                        <h4 className="text-xs font-bold uppercase tracking-wide text-[#D97742]">
                          {t.remission.functionalTitle}
                        </h4>
                        <p className="mt-1 text-xs leading-relaxed text-[#556266]">
                          {t.remission.functionalBody}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              }
            >
              {trajectory.length === 0 ? (
                <StateCard variant="empty" heightClass="min-h-[260px]" />
              ) : (
                <EChartBox
                  option={chartOption}
                  className="h-[340px] sm:h-[380px]"
                  ariaLabel={t.remission.chartTitle}
                />
              )}
            </EditorialChartCard>

            {/* Landmark Reviews Cards */}
            {data.landmark_reviews?.length > 0 && (
              <div>
                <div className="mb-5">
                  <h3 className="font-serif text-2xl font-semibold tracking-tight text-[#1C2526]">
                    {t.remission.reviewsHeading}
                  </h3>
                  <p className="mt-1.5 text-sm text-[#556266]">{t.remission.reviewsSub}</p>
                </div>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {data.landmark_reviews.map((review) => {
                    const doiUrl = buildDoiUrl(review.doi);
                    const finding = lang === 'pt' ? review.key_finding_pt : review.key_finding_en;

                    return (
                      <article
                        key={review.id}
                        className="flex flex-col justify-between rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-6 shadow-editorial transition-all hover:border-[#1F6F68]/35 hover:shadow-editorialHover"
                      >
                        <div>
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-[#1F6F68]">
                              <BookMarked className="h-3.5 w-3.5" />
                              {review.journal}
                            </span>
                            <span className="rounded-full bg-[#F2EFE9] px-2.5 py-0.5 font-mono text-xs font-semibold text-[#1C2526]">
                              {review.year}
                            </span>
                          </div>

                          <h4 className="mt-3 font-serif text-lg font-semibold leading-snug text-[#1C2526]">
                            {review.title}
                          </h4>
                          <p className="mt-1 text-xs text-[#556266]">{review.authors}</p>

                          <p className="mt-3.5 border-l-2 border-[#1F6F68]/45 pl-3.5 text-sm leading-relaxed text-[#1C2526]/90">
                            {finding}
                          </p>
                        </div>

                        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5E0D8]/80 pt-3.5">
                          <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#556266]">
                            {review.studies_included ? (
                              <span className="rounded-md bg-[#FAF8F5] px-2 py-0.5 border border-[#E5E0D8]">
                                {formatNumber(review.studies_included, lang)}{' '}
                                {t.remission.studiesUnit}
                              </span>
                            ) : null}
                            {review.participants_included ? (
                              <span className="rounded-md bg-[#FAF8F5] px-2 py-0.5 border border-[#E5E0D8]">
                                {formatNumber(review.participants_included, lang)}{' '}
                                {t.remission.participantsUnit}
                              </span>
                            ) : null}
                          </div>

                          {doiUrl && (
                            <a
                              href={doiUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 font-mono text-xs font-semibold text-[#1F6F68] transition-colors hover:text-[#16534E]"
                            >
                              <span>{t.remission.openDoi}</span>
                              <ArrowUpRight className="h-3.5 w-3.5" />
                            </a>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
};
