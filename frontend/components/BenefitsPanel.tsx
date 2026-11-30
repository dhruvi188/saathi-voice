import { ArrowRight } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export function BenefitsPanel() {
  const { t } = useI18n();
  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("benefitsEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("benefitsTitle")}</h1>
      <div className="mt-6 rounded-3xl border border-[var(--outline)] bg-white p-6">
        <h2 className="text-lg font-semibold">{t("benefitsWhat")}</h2>
        <p className="mt-3 text-sm leading-7 text-slate-600">{t("benefitsBody")}</p>
        <div className="mt-5 rounded-xl bg-[var(--peach)] p-4 text-sm leading-6 text-amber-900">{t("benefitsImportant")}</div>
        <a
          href="https://pmjay.gov.in/"
          target="_blank"
          rel="noreferrer"
          className="mt-5 inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-[var(--primary)]"
        >
          {t("benefitsVisit")} <ArrowRight size={15} aria-hidden="true" />
        </a>
      </div>
    </div>
  );
}
