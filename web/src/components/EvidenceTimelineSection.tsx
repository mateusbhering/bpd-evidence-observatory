import React, { useMemo, useState } from 'react';
import type { EChartsCoreOption } from 'echarts';
import { useLanguage } from '../i18n/LanguageContext';
import { translateTherapy } from '../i18n/translations';
import type { DatasetSlice, EvidenceTimelineData } from '../types/data';
import { formatNumber } from '../utils/formatters';
import { EChartBox } from './ui/EChartBox';
import { EditorialChartCard } from './ui/EditorialChartCard';
import { SectionHeader } from './ui/SectionHeader';
import { StateCard } from './ui/StateCard';

interface EvidenceTimelineSectionProps {
  slice: DatasetSlice<EvidenceTimelineData>;
}

const THERAPY_PALETTE = [
  '#1F6F68', // deep sage/teal
  '#68A89D', // muted teal
  '#D97742', // warm terracotta
  '#3D6B82', // slate blue
  '#8B6F5C', // warm walnut
  '#A55A4B', // muted clay
  '#5A7D5E', // botanical olive
  '#B68B4C', // warm ochre
  '#6E6A86', // muted slate plum
  '#C9C3B8', // soft sand
];

export const EvidenceTimelineSection: React.FC<EvidenceTimelineSectionProps> = ({ slice }) => {
  const { lang, t } = useLanguage();
  const [view, setView] = useState<'all' | 'clinical' | 'by_therapy'>('all');

  const yearly = useMemo(() => {
    const raw = slice.data?.yearly ?? [];
    return [...raw].sort((a, b) => a.year - b.year);
  }, [slice.data]);

  const therapyKeys = useMemo(() => {
    const totals = new Map<string, number>();
    yearly.forEach((pt) => {
      if (!pt.by_therapy) return;
      Object.entries(pt.by_therapy).forEach(([key, val]) => {
        totals.set(key, (totals.get(key) ?? 0) + (val || 0));
      });
    });
    return [...totals.entries()]
      .filter(([, sum]) => sum > 0)
      .sort((a, b) => b[1] - a[1])
      .map(([k]) => k);
  }, [yearly]);

  const chartOption: EChartsCoreOption = useMemo(() => {
    const years = yearly.map((d) => String(d.year));

    if (view === 'by_therapy' && therapyKeys.length > 0) {
      return {
        animationDuration: 550,
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          backgroundColor: '#FFFDF9',
          borderColor: '#E5E0D8',
          borderWidth: 1,
          textStyle: {
            color: '#1C2526',
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 12,
          },
        },
        legend: {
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
        },
        grid: { left: 16, right: 20, top: 48, bottom: 28, containLabel: true },
        xAxis: {
          type: 'category',
          boundaryGap: false,
          data: years,
          axisLine: { lineStyle: { color: '#E5E0D8' } },
          axisLabel: { color: '#556266', fontFamily: '"JetBrains Mono", monospace', fontSize: 11 },
        },
        yAxis: {
          type: 'value',
          name: t.timeline.axisCount,
          nameTextStyle: {
            color: '#556266',
            fontFamily: '"Plus Jakarta Sans", sans-serif',
            fontSize: 11,
            padding: [0, 0, 6, 0],
          },
          axisLabel: {
            color: '#556266',
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: 11,
            formatter: (v: number) => formatNumber(v, lang),
          },
          splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
        },
        series: therapyKeys.map((key, idx) => {
          const color = THERAPY_PALETTE[idx % THERAPY_PALETTE.length];
          return {
            name: translateTherapy(key, lang),
            type: 'line',
            stack: 'therapies',
            smooth: 0.3,
            symbol: 'none',
            lineStyle: { width: 1.5, color },
            areaStyle: { color, opacity: 0.78 },
            itemStyle: { color },
            data: yearly.map((pt) => pt.by_therapy?.[key] ?? 0),
          };
        }),
      };
    }

    const isDual = view === 'all';

    return {
      animationDuration: 600,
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
          lineStyle: { color: '#C9C3B8', width: 1, type: 'dashed' },
        },
      },
      legend: {
        top: 0,
        left: 0,
        itemWidth: 14,
        itemHeight: 10,
        itemGap: 18,
        textStyle: {
          color: '#556266',
          fontFamily: '"Plus Jakarta Sans", sans-serif',
          fontSize: 12,
        },
      },
      grid: {
        left: 16,
        right: isDual ? 20 : 20,
        top: 54,
        bottom: 24,
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: years,
        axisLine: { lineStyle: { color: '#E5E0D8' } },
        axisLabel: {
          color: '#556266',
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 11,
        },
      },
      yAxis: isDual
        ? [
            {
              type: 'value',
              name: t.timeline.axisLeftTotal,
              nameTextStyle: {
                color: '#556266',
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 11,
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
            {
              type: 'value',
              name: t.timeline.axisRightClinical,
              nameTextStyle: {
                color: '#1F6F68',
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 11,
                align: 'right',
              },
              axisLabel: {
                color: '#1F6F68',
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: 11,
                formatter: (v: number) => formatNumber(v, lang),
              },
              splitLine: { show: false },
            },
          ]
        : [
            {
              type: 'value',
              name: t.timeline.axisRightClinical,
              nameTextStyle: {
                color: '#1F6F68',
                fontFamily: '"Plus Jakarta Sans", sans-serif',
                fontSize: 11,
              },
              axisLabel: {
                color: '#556266',
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: 11,
                formatter: (v: number) => formatNumber(v, lang),
              },
              splitLine: { lineStyle: { color: '#E5E0D8', type: 'dashed' } },
            },
          ],
      series: [
        ...(isDual
          ? [
              {
                name: t.timeline.series.totalPublications,
                type: 'line',
                yAxisIndex: 0,
                smooth: 0.3,
                symbol: 'none',
                lineStyle: { width: 2, color: '#8FA9A3' },
                itemStyle: { color: '#8FA9A3' },
                areaStyle: {
                  color: {
                    type: 'linear',
                    x: 0,
                    y: 0,
                    x2: 0,
                    y2: 1,
                    colorStops: [
                      { offset: 0, color: 'rgba(104, 168, 157, 0.28)' },
                      { offset: 1, color: 'rgba(104, 168, 157, 0.02)' },
                    ],
                  },
                },
                data: yearly.map((d) => d.total_publications),
              },
            ]
          : []),
        {
          name: t.timeline.series.remissionMentions,
          type: 'line',
          yAxisIndex: isDual ? 1 : 0,
          smooth: 0.3,
          symbol: 'circle',
          symbolSize: 5,
          showSymbol: false,
          lineStyle: { width: 2.5, color: '#1F6F68' },
          itemStyle: { color: '#1F6F68' },
          areaStyle: isDual
            ? undefined
            : {
                color: {
                  type: 'linear',
                  x: 0,
                  y: 0,
                  x2: 0,
                  y2: 1,
                  colorStops: [
                    { offset: 0, color: 'rgba(31, 111, 104, 0.22)' },
                    { offset: 1, color: 'rgba(31, 111, 104, 0.02)' },
                  ],
                },
              },
          data: yearly.map((d) => d.remission_recovery_mentions),
        },
        {
          name: t.timeline.series.highEvidence,
          type: 'line',
          yAxisIndex: isDual ? 1 : 0,
          smooth: 0.3,
          symbol: 'circle',
          symbolSize: 5,
          showSymbol: false,
          lineStyle: { width: 2.2, color: '#3D6B82' },
          itemStyle: { color: '#3D6B82' },
          data: yearly.map((d) => d.high_evidence_studies),
        },
        {
          name: t.timeline.series.clinicalTrials,
          type: 'line',
          yAxisIndex: isDual ? 1 : 0,
          smooth: 0.3,
          symbol: 'circle',
          symbolSize: 5,
          showSymbol: false,
          lineStyle: { width: 2.2, color: '#D97742', type: 'solid' },
          itemStyle: { color: '#D97742' },
          data: yearly.map((d) => d.clinical_trials_started),
        },
      ],
    };
  }, [yearly, view, therapyKeys, lang, t]);

  const viewBadge =
    view === 'all'
      ? t.timeline.viewAll
      : view === 'clinical'
        ? t.timeline.viewClinical
        : t.timeline.viewByTherapy;

  return (
    <section
      id="timeline"
      className="border-y border-[#E5E0D8] bg-[#F2EFE9]/55 py-16 sm:py-20"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <SectionHeader
          sectionNum={t.timeline.sectionNum}
          title={t.timeline.title}
          lede={t.timeline.lede}
        />

        {slice.loading ? (
          <StateCard variant="loading" heightClass="min-h-[420px]" />
        ) : slice.error || yearly.length === 0 ? (
          <StateCard
            variant={slice.error ? 'error' : 'empty'}
            detail={slice.error}
            heightClass="min-h-[340px]"
          />
        ) : (
          <EditorialChartCard
            eyebrow={t.timeline.figureEyebrow}
            title={t.timeline.chartTitle}
            subtitle={t.timeline.chartSubtitle}
            activeContextBadge={viewBadge}
            sourceCaption={t.timeline.sourceCaption}
            exportFilename={`tpb-evolucao-ciencia-${view}-${lang}`}
            controls={
              <div className="inline-flex flex-wrap items-center gap-1 rounded-lg border border-[#E5E0D8] bg-[#F2EFE9] p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setView('all')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    view === 'all'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.timeline.viewAll}
                </button>
                <button
                  type="button"
                  onClick={() => setView('clinical')}
                  className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                    view === 'clinical'
                      ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                      : 'text-[#556266] hover:text-[#1C2526]'
                  }`}
                >
                  {t.timeline.viewClinical}
                </button>
                {therapyKeys.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setView('by_therapy')}
                    className={`rounded-md px-3 py-1.5 font-semibold transition-all ${
                      view === 'by_therapy'
                        ? 'bg-[#FFFDF9] text-[#1F6F68] shadow-sm'
                        : 'text-[#556266] hover:text-[#1C2526]'
                    }`}
                  >
                    {t.timeline.viewByTherapy}
                  </button>
                )}
              </div>
            }
            footerExtra={
              <div className="rounded-xl border border-[#E5E0D8] bg-[#FAF8F5] px-4 py-3.5">
                <p className="text-xs leading-relaxed text-[#556266]">
                  <span className="font-semibold text-[#1F6F68]">{t.timeline.insightLabel}:</span>{' '}
                  {t.timeline.insightBody}
                </p>
              </div>
            }
          >
            <EChartBox
              option={chartOption}
              className="h-[360px] sm:h-[410px]"
              ariaLabel={t.timeline.chartTitle}
            />
          </EditorialChartCard>
        )}
      </div>
    </section>
  );
};
