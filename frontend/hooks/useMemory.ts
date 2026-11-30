import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { deleteMemory, listMemory, saveMemory } from "@/lib/api";
import type { MemoryItem } from "@/lib/types";

export function useMemory(notifier: Notifier) {
  const [memory, setMemory] = useState<MemoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [consent, setConsent] = useState(false);

  async function load() {
    setLoading(true);
    try {
      setMemory(await listMemory());
    } catch (e) {
      notifier.error(e);
    } finally {
      setLoading(false);
    }
  }

  async function store(content: string): Promise<boolean> {
    try {
      await saveMemory(content, true);
      await load();
      return true;
    } catch (e) {
      notifier.error(e);
      return false;
    }
  }

  async function save(content: string): Promise<boolean> {
    if (!consent || !content.trim()) return false;
    const saved = await store(content.trim());
    if (saved) notifier.info("memorySavedNotice");
    return saved;
  }

  async function remove(id: number) {
    try {
      await deleteMemory(id);
      await load();
    } catch (e) {
      notifier.error(e);
    }
  }

  return { memory, loading, consent, setConsent, load, save, saveSuggested: store, remove };
}

export type Memory = ReturnType<typeof useMemory>;
