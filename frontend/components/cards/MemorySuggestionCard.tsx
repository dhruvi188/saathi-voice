import { useState } from "react";
import { Bookmark, CircleCheck } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { MemorySuggestionCardData } from "@/lib/types";

type Props = { card: MemorySuggestionCardData; onSave: (content: string) => Promise<boolean> };

type State = "asking" | "saving" | "saved" | "dismissed";

export function MemorySuggestionCard({ card, onSave }: Props) {
  const { t } = useI18n();
  const [state, setState] = useState<State>("asking");

  async function save() {
    setState("saving");
    setState((await onSave(card.content)) ? "saved" : "asking");
  }

  if (state === "dismissed") return null;
  if (state === "saved") {
    return (
      <p role="status" className="flex items-center gap-2 rounded-2xl bg-[var(--mint)] p-3 text-sm text-[var(--dark-green)]">
        <CircleCheck size={18} aria-hidden="true" /> {t("memorySaved")}
      </p>
    );
  }

  return (
    <section className="rounded-2xl border border-[var(--outline)] bg-[var(--lavender)] p-4">
      <h3 className="flex items-center gap-2 text-sm font-semibold text-[var(--dark-green)]">
        <Bookmark size={18} aria-hidden="true" /> {t("memoryAskTitle")}
      </h3>
      <p className="mt-2 rounded-xl bg-white p-3 text-sm text-slate-700">{card.content}</p>
      <p className="mt-2 text-xs leading-5 text-[var(--secondary-text)]">{t("memoryAskHint")}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={save}
          disabled={state === "saving"}
          className="min-h-11 rounded-full bg-[var(--primary)] px-5 text-sm font-semibold text-white disabled:opacity-50"
        >
          {state === "saving" ? t("working") : t("memorySave")}
        </button>
        <button
          type="button"
          onClick={() => setState("dismissed")}
          disabled={state === "saving"}
          className="min-h-11 rounded-full border border-[var(--outline)] bg-white px-5 text-sm font-semibold text-slate-700"
        >
          {t("memoryNoThanks")}
        </button>
      </div>
    </section>
  );
}
