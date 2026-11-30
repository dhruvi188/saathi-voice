import { X } from "lucide-react";
import { useI18n } from "@/lib/i18n";

type Props = {
  message: string;
  onDismiss: () => void;
};

export function Notice({ message, onDismiss }: Props) {
  const { t } = useI18n();
  return (
    <div role="status" aria-live="polite">
      {message && (
        <div className="mb-5 flex items-start justify-between gap-3 rounded-xl border border-[var(--outline)] bg-white px-4 py-2 text-sm text-slate-700">
          <span className="py-2">{message}</span>
          <button
            type="button"
            onClick={onDismiss}
            aria-label={t("dismiss")}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg hover:bg-[var(--background)]"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      )}
    </div>
  );
}
