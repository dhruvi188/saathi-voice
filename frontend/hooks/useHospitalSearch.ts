import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { searchHospitals } from "@/lib/api";
import type { HospitalSearchResult } from "@/lib/types";

export type HospitalQuery = { city: string; treatment: string };

export function useHospitalSearch(notifier: Notifier) {
  const [result, setResult] = useState<HospitalSearchResult | null>(null);
  const [query, setQuery] = useState<HospitalQuery | null>(null);
  const [searching, setSearching] = useState(false);

  async function search(city: string, treatment: string) {
    const next = { city: city.trim(), treatment: treatment.trim() };
    if (!next.city) return;
    setSearching(true);
    notifier.clear();
    try {
      setResult(await searchHospitals(next.city, next.treatment));
      setQuery(next);
    } catch (e) {
      notifier.error(e);
    } finally {
      setSearching(false);
    }
  }

  return { result, query, searching, search };
}

export type HospitalSearch = ReturnType<typeof useHospitalSearch>;
