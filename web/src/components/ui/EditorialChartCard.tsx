import React, { useEffect, useRef, useState } from 'react';
import { Check, Download, Loader2, AlertCircle } from 'lucide-react';
import { useLanguage } from '../../i18n/LanguageContext';
import { exportCardToPng } from '../../utils/exportPng';

interface EditorialChartCardProps {
  eyebrow: string;
  title: string;
  subtitle?: string;
  activeContextBadge?: string | null;
  sourceCaption: string;
  exportFilename: string;
  controls?: React.ReactNode;
  footerExtra?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export const EditorialChartCard: React.FC<EditorialChartCardProps> = ({
  eyebrow,
  title,
  subtitle,
  activeContextBadge,
  sourceCaption,
  exportFilename,
  controls,
  footerExtra,
  children,
  className = '',
}) => {
  const { t } = useLanguage();
  const cardRef = useRef<HTMLDivElement | null>(null);
  const timerRef = useRef<number | null>(null);
  const [exportState, setExportState] = useState<'idle' | 'exporting' | 'done' | 'error'>('idle');

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  const scheduleReset = (delayMs: number) => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      timerRef.current = null;
      setExportState('idle');
    }, delayMs);
  };

  const handleExport = async () => {
    if (!cardRef.current || exportState === 'exporting') return;
    setExportState('exporting');
    try {
      await exportCardToPng(cardRef.current, {
        filename: exportFilename,
        backgroundColor: '#FAF8F5',
      });
      setExportState('done');
      scheduleReset(2200);
    } catch (err) {
      console.error('PNG export failed:', err);
      setExportState('error');
      scheduleReset(2800);
    }
  };

  return (
    <article
      ref={cardRef}
      className={`relative overflow-hidden rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] shadow-editorial transition-shadow ${className}`}
    >
      {/* Top editorial accent rule */}
      <div className="h-1 w-full bg-gradient-to-r from-[#1F6F68] via-[#68A89D] to-[#D97742]/70" />

      <div className="p-6 sm:p-8">
        {/* Card Header */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-[#1F6F68]">
                {eyebrow}
              </span>
              {activeContextBadge && (
                <span className="inline-flex items-center rounded-full border border-[#1F6F68]/20 bg-[#E7F2F0] px-2.5 py-0.5 text-[11px] font-medium text-[#1F6F68]">
                  {activeContextBadge}
                </span>
              )}
            </div>
            <h3 className="mt-2 font-serif text-xl font-semibold leading-snug tracking-tight text-[#1C2526] sm:text-2xl">
              {title}
            </h3>
            {subtitle && (
              <p className="mt-2 text-sm leading-relaxed text-[#556266] sm:text-[15px]">
                {subtitle}
              </p>
            )}
          </div>

          {/* Export Button — cleanly excluded from downloaded PNG */}
          <div data-export-ignore="true" className="shrink-0">
            <button
              type="button"
              onClick={handleExport}
              disabled={exportState === 'exporting'}
              title={t.exportBtn.idle}
              className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 text-xs font-semibold transition-all focus:outline-none focus:ring-2 focus:ring-[#1F6F68]/30 ${
                exportState === 'done'
                  ? 'border-[#1F6F68] bg-[#1F6F68] text-[#FAF8F5]'
                  : exportState === 'error'
                    ? 'border-[#D97742] bg-[#FBF0E9] text-[#D97742]'
                    : 'border-[#E5E0D8] bg-[#FAF8F5] text-[#1C2526] hover:border-[#1F6F68]/40 hover:bg-[#E7F2F0]/70 hover:text-[#1F6F68]'
              }`}
            >
              {exportState === 'exporting' && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {exportState === 'done' && <Check className="h-3.5 w-3.5" />}
              {exportState === 'error' && <AlertCircle className="h-3.5 w-3.5" />}
              {exportState === 'idle' && <Download className="h-3.5 w-3.5 text-[#1F6F68]" />}
              <span>
                {exportState === 'exporting'
                  ? t.exportBtn.exporting
                  : exportState === 'done'
                    ? t.exportBtn.done
                    : exportState === 'error'
                      ? t.exportBtn.error
                      : `${t.exportBtn.idle} (HD)`}
              </span>
            </button>
          </div>
        </div>

        {/* Interactive Controls Bar — excluded from exported PNG so graphic looks clean */}
        {controls && (
          <div
            data-export-ignore="true"
            className="mt-5 flex flex-wrap items-center justify-between gap-3 border-y border-[#E5E0D8]/80 py-3.5"
          >
            {controls}
          </div>
        )}

        {/* Main Visualization Slot */}
        <div className="mt-5">{children}</div>

        {/* Optional editorial note / regional strip included in PNG */}
        {footerExtra && <div className="mt-5">{footerExtra}</div>}

        {/* Editorial Attribution Footer — always included in exported PNG */}
        <footer className="mt-6 flex flex-col gap-2 border-t border-[#E5E0D8] pt-4 text-[11px] text-[#556266] sm:flex-row sm:items-center sm:justify-between">
          <p className="leading-relaxed">
            <span className="font-semibold text-[#1C2526]">{t.exportBtn.sourcePrefix}</span>{' '}
            {sourceCaption}
          </p>
          <div className="flex shrink-0 items-center gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-[#1F6F68]">
            <span className="inline-block h-1.5 w-1.5 rounded-full bg-[#1F6F68]" />
            <span>{t.brand.watermark}</span>
          </div>
        </footer>
      </div>
    </article>
  );
};
