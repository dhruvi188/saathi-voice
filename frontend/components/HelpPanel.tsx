import { useEffect } from "react";
import { Ban, CreditCard, ExternalLink, FileQuestion, HandCoins, Phone, type LucideIcon } from "lucide-react";
import { GrievanceDraftCard } from "@/components/cards/GrievanceDraftCard";
import type { Grievances } from "@/hooks/useGrievances";
import { useI18n, type MessageKey } from "@/lib/i18n";

type QuickAction = { icon: LucideIcon; label: MessageKey; prompt: MessageKey };

const QUICK_ACTIONS: QuickAction[] = [
  { icon: HandCoins, label: "quickPay", prompt: "quickPayPrompt" },
  { icon: Ban, label: "quickRefused", prompt: "quickRefusedPrompt" },
  { icon: FileQuestion, label: "quickLostDoc", prompt: "quickLostDocPrompt" },
  { icon: CreditCard, label: "quickCard", prompt: "quickCardPrompt" },
];

type Props = { grievances: Grievances; busy: boolean; onAsk: (text: string) => void };

export function HelpPanel({ grievances, busy, onAsk }: Props) {
  const { t } = useI18n();
  const { items, loading } = grievances;

  useEffect(() => {
    grievances.load();
  }, []);

  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("helpEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("navHelp")}</h1>
      <p className="mt-2 text-sm text-[var(--secondary-text)]">{t("helpIntro")}</p>

      <section className="mt-6">
        <h2 className="text-lg font-semibold text-[var(--dark-green)]">{t("quickTitle")}</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {QUICK_ACTIONS.map(({ icon: Icon, label, prompt }) => (
            <button
              key={label}
              type="button"
              onClick={() => onAsk(t(prompt))}
              disabled={busy}
              className="flex min-h-14 items-center gap-3 rounded-2xl border border-[var(--outline)] bg-white p-4 text-left text-sm font-semibold text-slate-800 hover:border-emerald-300 disabled:opacity-50"
            >
              <span className="rounded-xl bg-[var(--peach)] p-2 text-amber-800">
                <Icon size={20} aria-hidden="true" />
              </span>
              {t(label)}
            </button>
          ))}
        </div>
      </section>

      <section className="mt-8 rounded-2xl border border-[var(--outline)] bg-[var(--mint)] p-5">
        <h2 className="text-lg font-semibold text-[var(--dark-green)]">{t("officialTitle")}</h2>
        <p className="mt-1 text-sm text-slate-600">{t("officialNote")}</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <a
            href="tel:14555"
            className="flex min-h-14 items-center gap-3 rounded-xl bg-[var(--primary)] px-4 py-3 text-white"
          >
            <Phone size={20} aria-hidden="true" />
            <span>
              <b className="block text-lg">14555</b>
              <span className="text-xs">{t("helplineLabel")}</span>
            </span>
          </a>
          <a
            href="https://cgrms.pmjay.gov.in"
            target="_blank"
            rel="noreferrer"
            className="flex min-h-14 items-center gap-3 rounded-xl border border-[var(--outline)] bg-white px-4 py-3 text-[var(--primary)]"
          >
            <ExternalLink size={20} aria-hidden="true" />
            <span>
              <b className="block">cgrms.pmjay.gov.in</b>
              <span className="text-xs text-slate-600">{t("cgrmsLabel")}</span>
            </span>
          </a>
        </div>
      </section>

      <section className="mt-8">
        <h2 className="text-lg font-semibold text-[var(--dark-green)]">{t("draftsTitle")}</h2>
        <div className="mt-3 space-y-4">
          {loading && items.length === 0 ? (
            <p className="text-sm text-[var(--secondary-text)]">{t("loading")}</p>
          ) : items.length === 0 ? (
            <p className="rounded-2xl border border-[var(--outline)] bg-white p-4 text-sm text-[var(--secondary-text)]">
              {t("draftsEmpty")}
            </p>
          ) : (
            items.map((draft) => <GrievanceDraftCard key={draft.id} draft={draft} />)
          )}
        </div>
      </section>
    </div>
  );
}
