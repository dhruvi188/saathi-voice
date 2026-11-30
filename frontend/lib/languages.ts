export const LANGUAGES = [
  { code: "en", englishName: "English", nativeName: "English", locale: "en-IN" },
  { code: "hi", englishName: "Hindi", nativeName: "हिन्दी", locale: "hi-IN" },
  { code: "bn", englishName: "Bengali", nativeName: "বাংলা", locale: "bn-IN" },
  { code: "mr", englishName: "Marathi", nativeName: "मराठी", locale: "mr-IN" },
  { code: "te", englishName: "Telugu", nativeName: "తెలుగు", locale: "te-IN" },
  { code: "ta", englishName: "Tamil", nativeName: "தமிழ்", locale: "ta-IN" },
  { code: "gu", englishName: "Gujarati", nativeName: "ગુજરાતી", locale: "gu-IN" },
  { code: "kn", englishName: "Kannada", nativeName: "ಕನ್ನಡ", locale: "kn-IN" },
  { code: "ml", englishName: "Malayalam", nativeName: "മലയാളം", locale: "ml-IN" },
  { code: "or", englishName: "Odia", nativeName: "ଓଡ଼ିଆ", locale: "or-IN" },
  { code: "pa", englishName: "Punjabi", nativeName: "ਪੰਜਾਬੀ", locale: "pa-IN" },
] as const;

export type Language = (typeof LANGUAGES)[number]["code"];

export type LanguageInfo = (typeof LANGUAGES)[number];

export const LANGUAGE_CODES: readonly Language[] = LANGUAGES.map((language) => language.code);

const BY_CODE = Object.fromEntries(LANGUAGES.map((language) => [language.code, language])) as Record<
  Language,
  LanguageInfo
>;

export function languageInfo(code: Language): LanguageInfo {
  return BY_CODE[code];
}
