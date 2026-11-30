import {
  ArrowRight,
  BookOpen,
  Clock3,
  FileText,
  HeartHandshake,
  Hospital,
  LifeBuoy,
  ListChecks,
  Mic,
  type LucideIcon,
} from "lucide-react";
import { useI18n, type MessageKey } from "@/lib/i18n";
import type { Tab } from "@/lib/types";

type HelpCard = { icon: LucideIcon; title: MessageKey; description: MessageKey; tab: Tab };

const HELP_CARDS: HelpCard[] = [
  { icon: FileText, title: "homeCardDocTitle", description: "homeCardDocBody", tab: "documents" },
  { icon: Hospital, title: "homeCardHospitalTitle", description: "homeCardHospitalBody", tab: "hospitals" },
  { icon: ListChecks, title: "homeCardPrepareTitle", description: "homeCardPrepareBody", tab: "chat" },
  { icon: Clock3, title: "homeCardJourneyTitle", description: "homeCardJourneyBody", tab: "journey" },
  { icon: LifeBuoy, title: "homeCardHelpTitle", description: "homeCardHelpBody", tab: "help" },
  { icon: BookOpen, title: "homeCardBenefitsTitle", description: "homeCardBenefitsBody", tab: "benefits" },
];

const BULLETS: MessageKey[] = ["homeBullet1", "homeBullet2", "homeBullet3"];

type Props = {
  onTalk: () => void;
  onNavigate: (tab: Tab) => void;
  onNewChat: () => void;
};

export function HomePanel({ onTalk, onNavigate, onNewChat }: Props) {
  const { t } = useI18n();
  return (
    <div className="space-y-8">
      <div className="grid gap-6 lg:grid-cols-[1.2fr_.8fr]">
        <div className="rounded-[28px] bg-[var(--dark-green)] p-7 text-white sm:p-9">
          <p className="text-sm font-medium text-emerald-100">{t("homeEyebrow")}</p>
          <h1 className="mt-4 text-4xl font-semibold leading-tight sm:text-5xl">{t("homeTitle")}</h1>
          <p className="mt-4 max-w-lg leading-7 text-emerald-50/85">{t("homeIntro")}</p>
          <div className="mt-7 flex flex-wrap items-center gap-4">
            <button
              type="button"
              onClick={onTalk}
              className="inline-flex min-h-14 items-center gap-3 rounded-full bg-white px-6 py-3 text-base font-semibold text-[var(--dark-green)] shadow-lg"
            >
              <span className="rounded-full bg-[var(--primary)] p-2 text-white">
                <Mic size={22} aria-hidden="true" />
              </span>
              {t("navChat")}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("chat")}
              className="inline-flex min-h-11 items-center gap-1 rounded-full px-2 text-sm font-semibold text-emerald-50 hover:underline"
            >
              {t("homeTypeInstead")} <ArrowRight size={15} aria-hidden="true" />
            </button>
          </div>
        </div>
        <div className="rounded-[28px] border border-[var(--outline)] bg-white p-6">
          <div className="flex items-center gap-3">
            <div className="rounded-2xl bg-[var(--mint)] p-3 text-[var(--primary)]">
              <HeartHandshake aria-hidden="true" />
            </div>
            <div>
              <p className="font-semibold text-[var(--dark-green)]">{t("homeLimitsTitle")}</p>
              <p className="text-xs text-[var(--secondary-text)]">{t("homeLimitsSubtitle")}</p>
            </div>
          </div>
          <ul className="mt-5 list-disc space-y-3 pl-5 text-sm leading-6 text-slate-600">
            {BULLETS.map((key) => (
              <li key={key}>{t(key)}</li>
            ))}
          </ul>
          <p className="mt-5 rounded-xl bg-[var(--peach)] p-3 text-xs leading-5 text-amber-900">{t("homeDemoWarning")}</p>
        </div>
      </div>
      <div>
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="text-xl font-semibold text-[var(--dark-green)]">{t("homeHowHelp")}</h2>
          <button
            type="button"
            onClick={onNewChat}
            className="min-h-11 rounded-full px-3 text-sm font-medium text-[var(--primary)] hover:bg-[var(--mint)]"
          >
            {t("newConversation")}
          </button>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {HELP_CARDS.map(({ icon: Icon, title, description, tab }) => (
            <button
              key={title}
              type="button"
              onClick={() => onNavigate(tab)}
              className="flex gap-4 rounded-2xl border border-[var(--outline)] bg-white p-5 text-left hover:border-emerald-300"
            >
              <span className="h-fit rounded-xl bg-[var(--mint)] p-3 text-[var(--primary)]">
                <Icon size={20} aria-hidden="true" />
              </span>
              <span>
                <b className="block text-sm">{t(title)}</b>
                <span className="mt-1 block text-sm leading-5 text-[var(--secondary-text)]">{t(description)}</span>
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
