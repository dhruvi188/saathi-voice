import { MessageCircle, Trash2 } from "lucide-react";
import type { Conversations } from "@/hooks/useConversations";
import { useI18n } from "@/lib/i18n";

type Props = {
  conversations: Conversations;
  activeId: string | null;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
};

export function ConversationList({ conversations, activeId, onOpen, onDelete }: Props) {
  const { t, date } = useI18n();
  const { items, loading } = conversations;

  if (loading && items.length === 0) {
    return <p className="p-3 text-sm text-[var(--secondary-text)]">{t("loading")}</p>;
  }
  if (items.length === 0) {
    return <p className="p-3 text-sm text-[var(--secondary-text)]">{t("conversationsEmpty")}</p>;
  }

  return (
    <ul className="space-y-2">
      {items.map((item) => (
        <li
          key={item.id}
          className={`flex items-center gap-2 rounded-xl border p-1 ${
            item.id === activeId ? "border-emerald-300 bg-[var(--mint)]" : "border-[var(--outline)] bg-white"
          }`}
        >
          <button
            type="button"
            onClick={() => onOpen(item.id)}
            aria-label={t("resumeConversation", { title: item.title })}
            aria-current={item.id === activeId ? "true" : undefined}
            className="flex min-h-11 min-w-0 flex-1 items-center gap-3 rounded-lg px-2 text-left"
          >
            <MessageCircle size={18} className="shrink-0 text-[var(--primary)]" aria-hidden="true" />
            <span className="min-w-0">
              <span className="block truncate text-sm font-medium text-slate-800">{item.title}</span>
              <span className="block text-xs text-[var(--secondary-text)]">{date(item.updated_at)}</span>
            </span>
          </button>
          <button
            type="button"
            onClick={() => onDelete(item.id)}
            aria-label={t("deleteConversation", { title: item.title })}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-red-700 hover:bg-red-50"
          >
            <Trash2 size={18} aria-hidden="true" />
          </button>
        </li>
      ))}
    </ul>
  );
}
