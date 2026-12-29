import React, { createContext, useContext, useEffect, useState } from 'react';
import type { Language } from '../types/data';
import { translations, type TranslationDictionary } from './translations';

interface LanguageContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  t: TranslationDictionary;
}

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Always default to PT-BR as specified so immediate views and prints are in Portuguese
  const [lang, setLang] = useState<Language>('pt');

  useEffect(() => {
    document.documentElement.lang = lang === 'pt' ? 'pt-BR' : 'en';
    document.title =
      lang === 'pt'
        ? 'Observatório Global de Evidências · TPB — Ciência, Tratamentos e Recuperação'
        : 'Global Evidence Observatory · BPD — Science, Treatments & Recovery';
  }, [lang]);

  return (
    <LanguageContext.Provider value={{ lang, setLang, t: translations[lang] }}>
      {children}
    </LanguageContext.Provider>
  );
};

export function useLanguage(): LanguageContextValue {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return ctx;
}
