import { useEffect, useState } from "react";
import { LANGUAGE_CODES, type Language } from "@/lib/languages";

const STORAGE_KEY = "ayushman-saathi-language";

function isLanguage(value: string | null): value is Language {
  return LANGUAGE_CODES.some((language) => language === value);
}

export function useLanguagePreference() {
  const [language, setLanguageState] = useState<Language>("en");

  useEffect(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (isLanguage(stored)) setLanguageState(stored);
    } catch {}
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  function setLanguage(next: Language) {
    setLanguageState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {}
  }

  return { language, setLanguage };
}
