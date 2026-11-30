import { ArrowRight, ListChecks } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { TaskAddedCardData } from "@/lib/types";

type Props = { card: TaskAddedCardData; onOpenJourney: () => void };

export function TaskAddedCard({ card, onOpenJourney }: Props) {
  const { t } = useI18n();
  return (
    <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-[var(--mint)] p-3">
      <p className="flex items-start gap-2 text-sm text-[var(--dark-green)]">
        <ListChecks size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
        <span>
          <b className="block">{t("taskAddedTitle")}</b>
          {card.task.title}
        </span>
      </p>
      <button
        type="button"
        onClick={onOpenJourney}
        className="inline-flex min-h-11 items-center gap-1 rounded-full bg-white px-4 text-sm font-semibold text-[var(--primary)]"
      >
        {t("openJourney")} <ArrowRight size={15} aria-hidden="true" />
      </button>
    </section>
  );
}
