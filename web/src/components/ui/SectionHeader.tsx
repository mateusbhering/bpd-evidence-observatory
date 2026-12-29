import React from 'react';

interface SectionHeaderProps {
  sectionNum: string;
  title: string;
  lede: string;
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({ sectionNum, title, lede }) => {
  return (
    <div className="mb-8 max-w-3xl">
      <div className="flex items-center gap-3">
        <span className="font-mono text-xs font-semibold tracking-[0.16em] text-[#1F6F68]">
          {sectionNum}
        </span>
        <span className="h-px w-10 bg-[#D97742]/60" />
      </div>
      <h2 className="mt-3 font-serif text-3xl font-semibold leading-tight tracking-tight text-[#1C2526] sm:text-4xl">
        {title}
      </h2>
      <p className="mt-3.5 text-base leading-relaxed text-[#556266] sm:text-[17px]">{lede}</p>
    </div>
  );
};
