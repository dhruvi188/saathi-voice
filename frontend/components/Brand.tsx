import { useI18n } from "@/lib/i18n";

export function Brand({ compact = false }: { compact?: boolean }) {
  const { t } = useI18n();
  return (
    <div className="flex items-center gap-3">
      <div
        className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[var(--primary)] text-lg font-bold text-white"
        aria-hidden="true"
      >
        A
      </div>
      <div>
        <p className="font-bold text-[var(--dark-green)]">{t("brandName")}</p>
        {!compact && <p className="text-xs text-[var(--secondary-text)]">{t("brandTagline")}</p>}
      </div>
    </div>
  );
}
