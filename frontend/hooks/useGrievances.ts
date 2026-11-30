import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { listGrievances } from "@/lib/api";
import type { GrievanceDraft } from "@/lib/types";

export function useGrievances(notifier: Notifier) {
  const [items, setItems] = useState<GrievanceDraft[]>([]);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      setItems(await listGrievances());
    } catch (e) {
      notifier.error(e);
    } finally {
      setLoading(false);
    }
  }

  return { items, loading, load };
}

export type Grievances = ReturnType<typeof useGrievances>;
