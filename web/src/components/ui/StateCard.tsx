import React from 'react';
import { Database, Loader2 } from 'lucide-react';
import { useLanguage } from '../../i18n/LanguageContext';

interface StateCardProps {
  variant: 'loading' | 'error' | 'empty';
  detail?: string | null;
  heightClass?: string;
}

export const StateCard: React.FC<StateCardProps> = ({
  variant,
  detail,
  heightClass = 'min-h-[260px]',
}) => {
  const { t } = useLanguage();

  if (variant === 'loading') {
    return (
      <div
        className={`flex flex-col items-center justify-center rounded-2xl border border-[#E5E0D8] bg-[#FFFDF9] p-8 text-center ${heightClass}`}
      >
        <Loader2 className="h-6 w-6 animate-spin text-[#1F6F68]" />
        <p className="mt-3 text-sm font-medium text-[#556266]">{t.states.loading}</p>
      </div>
    );
  }

  return (
    <div
      className={`flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#C9C3B8] bg-[#F2EFE9]/60 p-8 text-center ${heightClass}`}
    >
      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#FAF8F5] text-[#556266]">
        <Database className="h-5 w-5" />
      </div>
      <h3 className="mt-3 font-serif text-lg font-semibold text-[#1C2526]">
        {variant === 'error' ? t.states.unavailableTitle : t.states.emptyTitle}
      </h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-[#556266]">
        {variant === 'error' ? t.states.unavailableBody : t.states.emptyBody}
      </p>
      {detail && (
        <p className="mt-2 font-mono text-[11px] text-[#556266]/80">{detail}</p>
      )}
    </div>
  );
};
