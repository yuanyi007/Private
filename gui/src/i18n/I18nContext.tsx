import React, { createContext, useContext, useState, useCallback, useMemo } from 'react';
import { translations, TranslationDict, Lang } from './translations';

interface I18nContextType {
  lang: Lang;
  t: TranslationDict;
  toggleLang: () => void;
}

const I18nContext = createContext<I18nContextType>({
  lang: 'zh',
  t: translations.zh,
  toggleLang: () => {},
});

export const useI18n = () => useContext(I18nContext);

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLang] = useState<Lang>('zh');

  const toggleLang = useCallback(() => {
    setLang((prev) => (prev === 'zh' ? 'en' : 'zh'));
  }, []);

  const value = useMemo(
    () => ({ lang, t: translations[lang], toggleLang }),
    [lang, toggleLang],
  );

  return (
    <I18nContext.Provider value={value}>
      {children}
    </I18nContext.Provider>
  );
};
