import { CircleCheck, FileText, FileWarning, ListPlus, MessageCircle, type LucideIcon } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { TimelineEvent, TimelineKind } from "@/lib/types";

const ICONS: Record<TimelineKind, LucideIcon> = {
  conversation: MessageCircle,
  document: FileText,
  task_added: ListPlus,
  task_done: CircleCheck,
  grievance: FileWarning,
};

type Props = { events: TimelineEvent[]; loading: boolean };

export function Timeline({ events, loading }: Props) {
  const { t, date } = useI18n();

  return (
    <section className="mt-8">
      <h2 className="text-lg font-semibold text-[var(--dark-green)]">{t("timelineTitle")}</h2>
      {events.length === 0 ? (
        <p className="mt-3 text-sm text-[var(--secondary-text)]">{loading ? t("loading") : t("timelineEmpty")}</p>
      ) : (
        <ol className="mt-4 border-l-2 border-[var(--outline)] pl-5">
          {events.map((event, index) => {
            const Icon = ICONS[event.kind];
            return (
              <li key={`${event.at}-${index}`} className="relative pb-5 last:pb-0">
                <span className="absolute -left-[35px] flex h-7 w-7 items-center justify-center rounded-full border border-[var(--outline)] bg-white text-[var(--primary)]">
                  <Icon size={14} aria-hidden="true" />
                </span>
                <p className="text-xs font-semibold uppercase tracking-wide text-[var(--secondary-text)]">
                  {t(`kind_${event.kind}`)} · <time dateTime={event.at}>{date(event.at)}</time>
                </p>
                <p className="mt-1 text-sm text-slate-800">{event.title}</p>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
