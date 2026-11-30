import { useMemo, useState } from "react";
import { errorMessage } from "@/lib/errors";
import { t, type MessageKey, type Vars } from "@/lib/i18n";
import type { Language } from "@/lib/types";

export type Notifier = {
  info: (key: MessageKey, vars?: Vars) => void;
  show: (text: string) => void;
  error: (error: unknown, fallback?: MessageKey) => void;
  clear: () => void;
};

export function useNotice(language: Language) {
  const [notice, setNotice] = useState("");
  const notifier = useMemo<Notifier>(
    () => ({
      info: (key, vars) => setNotice(t(language, key, vars)),
      show: setNotice,
      error: (error, fallback) => setNotice(errorMessage(error, language, fallback)),
      clear: () => setNotice(""),
    }),
    [language],
  );
  return { notice, notifier };
}
