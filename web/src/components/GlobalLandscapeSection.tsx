import React, { useMemo, useState } from 'react';
import type { EChartsCoreOption } from 'echarts';
import { Globe2 } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { translateRegion } from '../i18n/translations';
import type { CountryLandscapeItem, DatasetSlice, GlobalLandscapeData } from '../types/data';
import { escapeHtml, formatNumber } from '../utils/formatters';
import { EChartBox } from './ui/EChartBox';
import { EditorialChartCard } from './ui/EditorialChartCard';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface GlobalLandscapeSectionProps {
  slice: DatasetSlice<GlobalLandscapeData>;
}

const REGION_COLORS: Record<string, string> = {
  Europe: '#1F6F68',
  Americas: '#D97742',
  'North America': '#D97742',
  'Latin America': '#C46238',
  'Latin America & Caribbean': '#C46238',
  'Western Pacific': '#3D6B82',
  'Asia-Pacific': '#3D6B82',
  Oceania: '#3D6B82',
  Asia: '#68A89D',
  'South-East Asia': '#68A89D',
  'Eastern Mediterranean': '#8B6F5C',
  'Middle East': '#8B6F5C',
  Africa: '#A27B5C',
};

function getRegionColor(region: string): string {
  return REGION_COLORS[region] || '#7B8A8B';
}

export const GlobalLandscapeSection: React.FC<GlobalLandscapeSectionProps> = ({ slice }) => {
  const { lang, t } = useLanguage();
  const [rankingMetric, setRankingMetric] = useState<'trials' | 'recruiting' | 'publications'>(
    'trials'
  );
  const [scatterYMetric, setScatterYMetric] = useState<'trials' | 'publications'>('trials');

  const data = slice.data;

  const topCountries = useMemo(() => {
    if (!data?.countries?.length) return [];
    const metricValue = (c: CountryLandscapeItem) => {
      if (rankingMetric === 'recruiting') return c.recruiting_trials_count ?? 0;
      if (rankingMetric === 'publications') return c.publications_count ?? 0;
      return c.clinical_trials_count ?? 0;
    };
    return [...data.countries]
      .filter((c) => metricValue(c) > 0)
      .sort((a, b) => metricValue(b) - metricValue(a))
      .slice(0, 12);
  }, [data, rankingMetric]);

  const rankingOption: EChartsCoreOption = useMemo(() => {
    const ordered = [...topCountries].reverse();
    const names = ordered.map((c) => (lang === 'pt' ? c.name_pt || c.name_en : c.name_en));

    const series =
      rankingMetric === 'trials'
        ? [
            {
              name: t.global.metricTrials,
              type: 'bar',
              stack: 'trials',
              barMaxWidth: 22,
              itemStyle: { color: '#1F6F68', borderRadius: [3, 0, 0, 3] },
              data: ordered.map((c) =>
                Math.max(0, (c.clinical_trials_count ?? 0) - (c.recruiting_trials_count ?? 0))
              ),
            },
            {
              name: t.global.metricRecruiting,
              type: 'bar',
              stack: 'trials',
              barMaxWidth: 22,
              itemStyle: { color: '#D97742', borderRadius: [0, 3, 3, 0] },
              data: ordered.map((c) => c.recruiting_trials_count ?? 0),
              label: {
                show: true,
                position: 'right',
                distance: 8,
                color: '#1C2526',
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: 11,
                formatter: (p: { dataIndex?: number }) => {
                  const item = ordered[p.dataIndex ?? 0];
                  return item ? formatNumber(item.clinical_trials_count, lang) : '';
                },
              },
            },
          ]
        : [
            {
              name:
                rankingMetric === 'recruiting'
                  ? t.global.metricRecruiting
                  : t.global.metricPublications,
              type: 'bar',
              barMaxWidth: 22,
              itemStyle: {
                color: rankingMetric === 'recruiting' ? '#D97742' : '#68A89D',
                borderRadius: [0, 4, 4, 0],
              },
              data: ordered.map((c) =>
                rankingMetric === 'recruiting'
                  ? c.recruiting_trials_count ?? 0
                  : c.publications_count ?? 0
              ),
              label: {
                show: true,
                position: 'right',
                distance: 8,
                color: '#1C2526',
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: 11,
                formatter: (p: { value?: number }) =>
                  typeof p.value === 'number' ? formatNumber(p.value, lang) : '',
              },
            },
          ];

    return {
      animationDuration: 550,
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(31, 111, 104, 0.05)' } },
        backgroundColor: '#FFFDF9',
        borderColor: '#E5E0D8',
        borderWidth: 1,
        padding: [10, 14],
        textStyle: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [];
          const idx = (list[0] as { dataIndex?: number })?.dataIndex ?? 0;
          const c = ordered[idx];
          if (!c) return '';
          const countryName = lang === 'pt' ? c.name_pt || c.name_en : c.name_en;
          return `
            <div style="min-width: 210px;">
              <div style="font-family: 'Fraunces', serif; font-weight: 600; font-size: 14px; color: #1C2526;">
                ${escapeHtml(countryName)}
              </div>
              <div style="font-size: 11px; color: #556266; margin-bottom: 6px;">
                ${escapeHtml(translateRegion(c.region, lang))}
              </div>
              <div style="display:flex; justify-content:space-between; gap:14px; margin-top:4px;">
                <span style="color:#556266;">${escapeHtml(t.global.tooltip.trials)}</span>
                <strong style="font-family:'JetBrains Mono', monospace;">${escapeHtml(formatNumber(c.clinical_trials_count, lang))}</strong>
              </div>
              <div style="display:flex; justify-content:space-between; gap:14px; margin-top:2px;">
                <span style="color:#D97742;">${escapeHtml(t.global.tooltip.recruiting)}</span>
                <strong style="font-family:'JetBrains Mono', monospace; color:#D97742;">${escapeHtml(formatNumber(c.recruiting_trials_count, lang))}</strong>
              </div>
              <div style="display:flex; justify-content:space-between; gap:14px; margin-top:2px;">
                <span style="color:#556266;">${escapeHtml(t.global.tooltip.publications)}</span>
                <strong style="font-family:'JetBrains Mono', monospace;">${escapeHtml(formatNumber(c.publications_count, lang))}</strong>
              </div>
            </div>
          `;
        },
      },
      legend:
        rankingMetric === 'trials'
          ? {
              top: 0,
              left: 0,
              itemWidth: 12,
              itemHeight: 12,
              icon: 'roundRect',
              textStyle: {
                color: '#556266',
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 12,
              },
            }
          : { show: false },
      grid: {
        left: 12,
        right: 54,
        top: rankingMetric === 'trials' ? 36 : 14,
        bottom: 18,
        containLabel: true,
      },
      xAxis: {
        type: 'value',
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
          formatter: (v: number) => formatNumber(v, lang),
        },
        splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: names,
        axisLine: { lineStyle: { color: '#E5E0D8' } },
        axisTick: { show: false },
        axisLabel: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12.5,
          fontWeight: 500,
        },
      },
      series,
    };
  }, [topCountries, rankingMetric, lang, t]);

  /* Scatter / Bubble Data: WHO Mental Health Workforce vs BPD Clinical Trials / Publications */
  const scatterCountries = useMemo(() => {
    if (!data?.countries?.length) return [];
    return data.countries.filter(
      (c) =>
        c.mental_health_workforce_per_100k !== null &&
        c.mental_health_workforce_per_100k !== undefined &&
        !Number.isNaN(c.mental_health_workforce_per_100k) &&
        ((c.clinical_trials_count ?? 0) > 0 || (c.publications_count ?? 0) > 0)
    );
  }, [data]);

  const scatterOption: EChartsCoreOption = useMemo(() => {
    const regionsMap = new Map<string, CountryLandscapeItem[]>();
    scatterCountries.forEach((c) => {
      const reg = c.region || 'Other';
      const arr = regionsMap.get(reg) ?? [];
      arr.push(c);
      regionsMap.set(reg, arr);
    });

    const maxPubs = Math.max(1, ...scatterCountries.map((c) => c.publications_count || 1));

    const series = [...regionsMap.entries()].map(([region, items]) => {
      const color = getRegionColor(region);
      return {
        name: translateRegion(region, lang),
        type: 'scatter',
        itemStyle: {
          color,
          opacity: 0.82,
          borderColor: '#FFFDF9',
          borderWidth: 1.5,
        },
        emphasis: {
          focus: 'self',
          itemStyle: { opacity: 1, borderColor: '#1C2526', borderWidth: 2 },
        },
        label: {
          show: true,
          position: 'top',
          distance: 4,
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 10.5,
          fontWeight: 500,
          formatter: (p: { data?: { country?: CountryLandscapeItem } }) => {
            const c = p.data?.country;
            if (!c) return '';
            return lang === 'pt' ? c.name_pt || c.name_en : c.name_en;
          },
        },
        labelLayout: {
          hideOverlap: true,
        },
        symbolSize: (val: number[]) => {
          const pubs = val[2] || 1;
          const norm = Math.sqrt(pubs / maxPubs);
          return Math.round(11 + norm * 34);
        },
        data: items.map((c) => ({
          value: [
            Number((c.mental_health_workforce_per_100k ?? 0).toFixed(2)),
            scatterYMetric === 'trials' ? c.clinical_trials_count : c.publications_count,
            c.publications_count,
          ],
          country: c,
        })),
      };
    });

    return {
      animationDuration: 600,
      backgroundColor: 'transparent',
      legend: {
        top: 0,
        left: 0,
        itemWidth: 11,
        itemHeight: 11,
        itemGap: 16,
        textStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
      },
      tooltip: {
        trigger: 'item',
        backgroundColor: '#FFFDF9',
        borderColor: '#E5E0D8',
        borderWidth: 1,
        padding: [12, 14],
        textStyle: {
          color: '#1C2526',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
        formatter: (param: unknown) => {
          const c = (param as { data?: { country?: CountryLandscapeItem } })?.data?.country;
          if (!c) return '';
          const name = lang === 'pt' ? c.name_pt || c.name_en : c.name_en;
          const nursesRow =
            c.nurses_per_100k !== null && c.nurses_per_100k !== undefined
              ? `
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.nurses)}</span>
                  <span style="font-family:'JetBrains Mono', monospace;">
                    ${escapeHtml(formatNumber(c.nurses_per_100k, lang, 2))} ${escapeHtml(t.global.tooltip.per100k)}
                  </span>
                </div>`
              : '';
          return `
            <div style="min-width: 255px;">
              <div style="font-family: 'Fraunces', serif; font-weight: 600; font-size: 14px; color: #1C2526;">
                ${escapeHtml(name)}
              </div>
              <div style="font-size: 11px; color: #556266; margin-bottom: 8px;">
                ${escapeHtml(translateRegion(c.region, lang))}${c.who_data_year ? ` · ${escapeHtml(t.global.tooltip.whoYear)}: ${escapeHtml(String(c.who_data_year))}` : ''}
              </div>
              <div style="border-top: 1px solid #E5E0D8; padding-top: 6px; display:flex; flex-direction:column; gap:3px;">
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.workforce)}</span>
                  <strong style="font-family:'JetBrains Mono', monospace; color:#1F6F68;">
                    ${escapeHtml(formatNumber(c.mental_health_workforce_per_100k, lang, 1))} ${escapeHtml(t.global.tooltip.per100k)}
                  </strong>
                </div>
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.psychiatrists)}</span>
                  <span style="font-family:'JetBrains Mono', monospace;">
                    ${escapeHtml(formatNumber(c.psychiatrists_per_100k, lang, 2))} ${escapeHtml(t.global.tooltip.per100k)}
                  </span>
                </div>
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.psychologists)}</span>
                  <span style="font-family:'JetBrains Mono', monospace;">
                    ${escapeHtml(formatNumber(c.psychologists_per_100k, lang, 2))} ${escapeHtml(t.global.tooltip.per100k)}
                  </span>
                </div>
                ${nursesRow}
              </div>
              <div style="border-top: 1px solid #E5E0D8; margin-top: 6px; padding-top: 6px; display:flex; flex-direction:column; gap:3px;">
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.trials)}</span>
                  <strong style="font-family:'JetBrains Mono', monospace;">${escapeHtml(formatNumber(c.clinical_trials_count, lang))}</strong>
                </div>
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#D97742;">${escapeHtml(t.global.tooltip.recruiting)}</span>
                  <strong style="font-family:'JetBrains Mono', monospace; color:#D97742;">${escapeHtml(formatNumber(c.recruiting_trials_count, lang))}</strong>
                </div>
                <div style="display:flex; justify-content:space-between; gap:14px;">
                  <span style="color:#556266;">${escapeHtml(t.global.tooltip.publications)}</span>
                  <strong style="font-family:'JetBrains Mono', monospace;">${escapeHtml(formatNumber(c.publications_count, lang))}</strong>
                </div>
              </div>
            </div>
          `;
        },
      },
      grid: {
        left: 18,
        right: 26,
        top: 52,
        bottom: 42,
        containLabel: true,
      },
      xAxis: {
        type: 'value',
        name: t.global.scatterXAxis,
        nameLocation: 'middle',
        nameGap: 28,
        nameTextStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 11.5,
          fontWeight: 500,
        },
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
        },
        splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
      },
      yAxis: {
        type: 'value',
        name:
          scatterYMetric === 'trials'
            ? t.global.scatterYTrials
            : t.global.scatterYPublications,
        nameTextStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 11.5,
          fontWeight: 500,
          align: 'left',
        },
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
          formatter: (v: number) => formatNumber(v, lang),
        },
        splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
      },
      series,
    };
  }, [scatterCountries, scatterYMetric, lang, t]);

  const rankingMetricBadge =
    rankingMetric === 'trials'
      ? t.global.metricTrials
      : rankingMetric === 'recruiting'
        ? t.global.metricRecruiting
        : t.global.metricPublications;

  return (
    <section id="global" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
      <SectionHeader
        sectionNum={t.global.sectionNum}
        title={t.global.title}
        lede={t.global.lede}
      />

      {slice.loading ? (
        <StateCard variant="loading" heightClass="min-h-[420px]" />
      ) : slice.error || !data ? (
        <StateCard variant="error" detail={slice.error} heightClass="min-h-[340px]" />
      ) : (
        <div className="space-y-8">
          {/* Card 3A: Top Countries Ranking + Regional Summary */}
          <EditorialChartCard
            eyebrow={t.global.rankingEyebrow}
            title={t.global.rankingTitle}
            subtitle={t.global.rankingSubtitle}
            activeContextBadge={rankingMetricBadge}
            sourceCaption={t.global.rankingSource}
            exportFilename={`tpb-panorama-paises-${rankingMetric}-${lang}`}
            controls={
              <div className="inline-flex flex-wrap items-center gap-1 rounded-lg border border-[#E5E0D8] bg-[#F2EFE9] p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setRankingMetric('trials')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    rankingMetric === 'trials'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.global.metricTrials}
                </button>
                <button
                  type="button"
                  onClick={() => setRankingMetric('recruiting')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    rankingMetric === 'recruiting'
                      ? 'bg-[#FFFDF9] text-[#D97742] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.global.metricRecruiting}
                </button>
                <button
                  type="button"
                  onClick={() => setRankingMetric('publications')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    rankingMetric === 'publications'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.global.metricPublications}
                </button>
              </div>
            }
            footerExtra={
              data.summary?.top_regions?.length ? (
                <div className="rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#556266]">
                      {t.global.regionsHeading}
                    </span>
                    <span className="font-mono text-xs font-medium text-[#1F6F68]">
                      {formatNumber(data.summary.total_countries_with_trials, lang)}{' '}
                      {t.global.countriesWithTrialsLabel}
                    </span>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
                    {data.summary.top_regions.map((reg) => (
                      <div
                        key={reg.region}
                        className="rounded-lg border border-[#E5E0D8]/90 bg-[#FFFDF9] px-3 py-2.5"
                      >
                        <div className="flex items-center gap-1.5">
                          <span
                            className="h-2 w-2 shrink-0 rounded-full"
                            style={{ backgroundColor: getRegionColor(reg.region) }}
                          />
                          <span className="truncate text-xs font-semibold text-[#1C2526]">
                            {translateRegion(reg.region, lang)}
                          </span>
                        </div>
                        <div className="mt-1.5 flex items-baseline justify-between font-mono text-[11px] text-[#556266]">
                          <span>
                            <strong className="text-[#1C2526]">
                              {formatNumber(reg.trials, lang)}
                            </strong>{' '}
                            {t.global.trialsShort}
                          </span>
                          <span>
                            {formatNumber(reg.publications, lang)} {t.global.pubsShort}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : undefined
            }
          >
            {topCountries.length === 0 ? (
              <StateCard variant="empty" heightClass="min-h-[240px]" />
            ) : (
              <EChartBox
                option={rankingOption}
                style={{ height: `${Math.max(320, topCountries.length * 34 + 68)}px` }}
                ariaLabel={t.global.rankingTitle}
              />
            )}
          </EditorialChartCard>

          {/* Card 3B: WHO Mental Health Workforce vs BPD Clinical Trials Bubble Scatter */}
          <EditorialChartCard
            eyebrow={t.global.scatterEyebrow}
            title={t.global.scatterTitle}
            subtitle={t.global.scatterSubtitle}
            activeContextBadge={t.global.bubbleSizeNote}
            sourceCaption={t.global.scatterSource}
            exportFilename={`tpb-lacuna-acesso-oms-${scatterYMetric}-${lang}`}
            controls={
              <div className="inline-flex items-center gap-1 rounded-lg border border-[#E5E0D8] bg-[#F2EFE9] p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setScatterYMetric('trials')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    scatterYMetric === 'trials'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.global.scatterYTrials}
                </button>
                <button
                  type="button"
                  onClick={() => setScatterYMetric('publications')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    scatterYMetric === 'publications'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.global.scatterYPublications}
                </button>
              </div>
            }
          >
            {scatterCountries.length === 0 ? (
              <StateCard variant="empty" heightClass="min-h-[260px]" />
            ) : (
              <EChartBox
                option={scatterOption}
                className="h-[390px] sm:h-[440px]"
                ariaLabel={t.global.scatterTitle}
              />
            )}
          </EditorialChartCard>

          {/* Access Gap Editorial Callout */}
          <aside className="flex gap-4 rounded-2xl border border-[#D97742]/25 bg-[#FBF0E9]/65 p-5 sm:p-6">
            <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#D97742]/15 text-[#D97742]">
              <Globe2 className="h-5 w-5" />
            </div>
            <div>
              <h4 className="font-serif text-base font-semibold text-[#1C2526]">
                {t.global.accessGapTitle}
              </h4>
              <p className="mt-1.5 text-sm leading-relaxed text-[#556266]">
                {t.global.accessGapBody}
              </p>
            </div>
          </aside>
        </div>
      )}
    </section>
  );
};
