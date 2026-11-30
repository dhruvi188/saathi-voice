import { createContext, useContext } from "react";
import { languageInfo, type Language } from "@/lib/languages";
import type { Dictionary, MessageKey } from "./en";
import { en } from "./en";
import { hi } from "./hi";
import { bn } from "./bn";
import { mr } from "./mr";
import { te } from "./te";
import { ta } from "./ta";
import { gu } from "./gu";
import { kn } from "./kn";
import { ml } from "./ml";
import { or } from "./or";
import { pa } from "./pa";

export type { Dictionary, MessageKey };

const DICTIONARIES: Record<Language, Dictionary> = { en, hi, bn, mr, te, ta, gu, kn, ml, or, pa };

export type Vars = Record<string, string | number>;

export function t(language: Language, key: MessageKey, vars: Vars = {}): string {
  return DICTIONARIES[language][key].replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  );
}

export function languageName(language: Language): string {
  return languageInfo(language).nativeName;
}

export function formatDate(value: string, language: Language): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(languageInfo(language).locale, { dateStyle: "medium", timeStyle: "short" });
}

export const I18nContext = createContext<Language>("en");

export function useI18n() {
  const language = useContext(I18nContext);
  return {
    language,
    t: (key: MessageKey, vars?: Vars) => t(language, key, vars),
    date: (value: string) => formatDate(value, language),
  };
}
