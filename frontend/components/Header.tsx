import { Brand } from "@/components/Brand";
import { LanguagePicker } from "@/components/LanguagePicker";
import { useI18n } from "@/lib/i18n";
import type { Language } from "@/lib/types";

type Props = { onLanguageChange: (language: Language) => void };

export function Header({ onLanguageChange }: Props) {
  const { t } = useI18n();
  return (
    <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-[var(--outline)] bg-white/95 px-4 py-3 backdrop-blur sm:px-8">
      <div className="flex items-center gap-3 lg:hidden">
        <Brand compact />
      </div>
      <div className="hidden text-sm text-[var(--secondary-text)] lg:block">{t("headerTagline")}</div>
      <LanguagePicker onChange={onLanguageChange} />
    </header>
  );
}
