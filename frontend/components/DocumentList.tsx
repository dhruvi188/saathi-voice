import { FileText, Trash2, Volume2 } from "lucide-react";
import type { Documents } from "@/hooks/useDocuments";
import { useI18n } from "@/lib/i18n";
import type { DocumentSummary } from "@/lib/types";

type Props = {
  documents: Documents;
  busy: boolean;
  onExplain: (extractedText: string) => void;
};

export function DocumentList({ documents, busy, onExplain }: Props) {
  const { t, date } = useI18n();
  const { items, loading } = documents;

  async function explain(item: DocumentSummary) {
    const detail = await documents.open(item.id);
    if (detail?.extracted_text) onExplain(detail.extracted_text);
  }

  return (
    <section className="mt-6">
      <h2 className="text-lg font-semibold text-[var(--dark-green)]">{t("docsListTitle")}</h2>
      {loading && items.length === 0 ? (
        <p className="mt-3 text-sm text-[var(--secondary-text)]">{t("loading")}</p>
      ) : items.length === 0 ? (
        <p className="mt-3 rounded-2xl border border-[var(--outline)] bg-white p-4 text-sm text-[var(--secondary-text)]">
          {t("docsEmpty")}
        </p>
      ) : (
        <ul className="mt-3 space-y-2">
          {items.map((item) => (
            <li key={item.id} className="rounded-2xl border border-[var(--outline)] bg-white p-4">
              <div className="flex items-start gap-3">
                <FileText size={20} className="mt-0.5 shrink-0 text-[var(--primary)]" aria-hidden="true" />
                <div className="min-w-0 flex-1">
                  <b className="block truncate text-sm">{item.filename}</b>
                  <p className="text-xs text-[var(--secondary-text)]">{t("uploadedOn", { date: date(item.created_at) })}</p>
                  {item.preview && <p className="mt-2 line-clamp-2 text-sm text-slate-600">{item.preview}</p>}
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => documents.open(item.id)}
                  aria-label={t("openDocument", { name: item.filename })}
                  className="min-h-11 rounded-full border border-[var(--outline)] px-4 text-sm font-semibold text-[var(--primary)] hover:bg-[var(--mint)]"
                >
                  {t("open")}
                </button>
                <button
                  type="button"
                  onClick={() => explain(item)}
                  disabled={busy}
                  className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--primary)] px-4 text-sm font-semibold text-white disabled:opacity-40"
                >
                  <Volume2 size={16} aria-hidden="true" /> {t("explainThis")}
                </button>
                <button
                  type="button"
                  onClick={() => documents.remove(item.id)}
                  aria-label={t("deleteDocument", { name: item.filename })}
                  className="flex h-11 w-11 items-center justify-center rounded-full text-red-700 hover:bg-red-50"
                >
                  <Trash2 size={18} aria-hidden="true" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
