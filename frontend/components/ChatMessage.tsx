import { Volume2 } from "lucide-react";
import { CardList, type CardActions } from "@/components/cards/CardList";
import { useI18n } from "@/lib/i18n";
import type { Message } from "@/lib/types";

type Props = { message: Message; actions: CardActions; onListen: (text: string) => void };

export function ChatMessage({ message, actions, onListen }: Props) {
  const { t } = useI18n();
  const fromUser = message.role === "user";
  const urgent = message.cards.filter((card) => card.type === "emergency");
  const others = message.cards.filter((card) => card.type !== "emergency");

  return (
    <div className={`flex flex-col gap-3 ${fromUser ? "items-end" : "items-stretch"}`}>
      {urgent.length > 0 && <CardList cards={urgent} actions={actions} />}
      <div
        className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-6 ${
          fromUser ? "bg-[var(--primary)] text-white" : "self-start bg-[var(--background)] text-slate-700"
        }`}
      >
        <span className="sr-only">{fromUser ? t("you") : t("saathi")}: </span>
        {message.content}
        {!fromUser && (
          <button
            type="button"
            onClick={() => onListen(message.content)}
            aria-label={t("listenLabel")}
            className="mt-2 flex min-h-11 items-center gap-1 rounded-lg pr-2 text-xs font-semibold text-[var(--primary)]"
          >
            <Volume2 size={16} aria-hidden="true" /> {t("listen")}
          </button>
        )}
      </div>
      {others.length > 0 && <CardList cards={others} actions={actions} />}
    </div>
  );
}
