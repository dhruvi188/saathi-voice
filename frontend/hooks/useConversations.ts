import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { deleteConversation, listConversations } from "@/lib/api";
import type { ConversationSummary } from "@/lib/types";

export function useConversations(notifier: Notifier) {
  const [items, setItems] = useState<ConversationSummary[]>([]);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      setItems(await listConversations());
    } catch (e) {
      notifier.error(e);
    } finally {
      setLoading(false);
    }
  }

  async function remove(id: string): Promise<boolean> {
    try {
      await deleteConversation(id);
      setItems((old) => old.filter((item) => item.id !== id));
      notifier.info("conversationDeleted");
      return true;
    } catch (e) {
      notifier.error(e);
      return false;
    }
  }

  return { items, loading, load, remove };
}

export type Conversations = ReturnType<typeof useConversations>;
