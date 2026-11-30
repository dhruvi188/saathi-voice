import { Loader2 } from "lucide-react";
import { languageName, useI18n } from "@/lib/i18n";
import type { MicState } from "@/lib/types";
import { MAX_RECORDING_SECONDS } from "@/lib/voice";

function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

type Props = { micState: MicState; recordedSeconds: number };

export function MicStatus({ micState, recordedSeconds }: Props) {
  const { t, language } = useI18n();
  if (micState === "idle") return null;
  const limit = clock(MAX_RECORDING_SECONDS);

  return (
    <div className="mt-3 flex flex-wrap items-center justify-center gap-2 rounded-2xl bg-[var(--mint)] p-3 text-center text-sm font-medium text-[var(--dark-green)]">
      {micState === "listening" ? (
        <>
          <span className="h-2.5 w-2.5 rounded-full bg-red-500 motion-safe:animate-pulse" aria-hidden="true" />
          {t("listening", { language: languageName(language) })}
          <span className="rounded-full bg-white px-2 py-0.5 font-mono text-xs" title={t("recordingLimit", { limit })}>
            {clock(recordedSeconds)} / {limit}
          </span>
        </>
      ) : (
        <>
          <Loader2 size={16} className="motion-safe:animate-spin" aria-hidden="true" /> {t("transcribing")}
        </>
      )}
    </div>
  );
}
