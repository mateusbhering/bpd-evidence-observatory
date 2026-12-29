import React from 'react';
import { useLanguage } from '../i18n/LanguageContext';

export const Navbar: React.FC = () => {
  const { lang, setLang, t } = useLanguage();

  const navLinks = [
    { href: '#overview', label: t.nav.overview },
    { href: '#treatments', label: t.nav.treatments },
    { href: '#timeline', label: t.nav.timeline },
    { href: '#global', label: t.nav.global },
    { href: '#remission', label: t.nav.remission },
    { href: '#explorer', label: t.nav.explorer },
    { href: '#methodology', label: t.nav.methodology },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#E5E0D8] bg-[#FAF8F5]/92 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        {/* Editorial Brand Badge */}
        <a
          href="#overview"
          className="group flex items-center gap-2.5 rounded-lg text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-[#1F6F68]/40 focus-visible:ring-offset-2 focus-visible:ring-offset-[#FAF8F5]"
        >
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#1F6F68] shadow-sm transition-transform group-hover:scale-[1.03]">
            <svg viewBox="0 0 32 32" className="h-5 w-5" fill="none" aria-hidden="true">
              <path
                d="M6 22.5C11 21.3 13.8 17 17.5 12.8C20.2 9.8 23 8.6 26 8"
                stroke="#FAF8F5"
                strokeWidth="2.6"
                strokeLinecap="round"
              />
              <circle cx="25.5" cy="8.2" r="2.4" fill="#D97742" />
              <circle cx="6.5" cy="22.4" r="2" fill="#68A89D" />
            </svg>
          </span>
          <div className="leading-tight">
            <span className="block font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-[#1F6F68] sm:hidden">
              {t.brand.shortTitle}
            </span>
            <span className="hidden font-mono text-[11px] font-semibold uppercase tracking-[0.11em] text-[#1C2526] sm:block">
              {t.brand.badge}
            </span>
          </div>
        </a>

        {/* Smooth Anchor Links */}
        <nav
          aria-label={t.nav.primaryAria}
          className="hidden items-center gap-0.5 lg:flex"
        >
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="rounded-lg px-2.5 py-1.5 text-[13px] font-medium text-[#556266] transition-colors hover:bg-[#F2EFE9] hover:text-[#1C2526]"
            >
              {link.label}
            </a>
          ))}
        </nav>

        {/* PT | EN Language Switcher */}
        <div
          role="group"
          aria-label={t.nav.languageAria}
          className="inline-flex shrink-0 items-center rounded-lg border border-[#E5E0D8] bg-[#F2EFE9] p-0.5 font-mono text-xs"
        >
          <button
            type="button"
            onClick={() => setLang('pt')}
            aria-pressed={lang === 'pt'}
            className={`rounded-md px-2.5 py-1 font-semibold transition-all ${
              lang === 'pt'
                ? 'bg-[#1F6F68] text-[#FAF8F5] shadow-sm'
                : 'text-[#556266] hover:text-[#1C2526]'
            }`}
          >
            PT
          </button>
          <button
            type="button"
            onClick={() => setLang('en')}
            aria-pressed={lang === 'en'}
            className={`rounded-md px-2.5 py-1 font-semibold transition-all ${
              lang === 'en'
                ? 'bg-[#1F6F68] text-[#FAF8F5] shadow-sm'
                : 'text-[#556266] hover:text-[#1C2526]'
            }`}
          >
            EN
          </button>
        </div>
      </div>

      {/* Compact scrollable anchor ribbon on mobile/tablet */}
      <nav
        aria-label={t.nav.mobileAria}
        className="no-scrollbar flex items-center gap-1 overflow-x-auto border-t border-[#E5E0D8]/70 px-4 py-2 lg:hidden"
      >
        {navLinks.map((link) => (
          <a
            key={link.href}
            href={link.href}
            className="shrink-0 rounded-full border border-transparent px-3 py-1 text-xs font-medium text-[#556266] transition-colors hover:border-[#E5E0D8] hover:bg-[#FFFDF9] hover:text-[#1C2526]"
          >
            {link.label}
          </a>
        ))}
      </nav>
    </header>
  );
};
