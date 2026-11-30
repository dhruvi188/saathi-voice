import { useEffect, useRef } from "react";
import { FileText, UploadCloud, Volume2, X } from "lucide-react";
import { DocumentList } from "@/components/DocumentList";
import type { Documents } from "@/hooks/useDocuments";
import { languageName, useI18n } from "@/lib/i18n";

type Props = {
  documents: Documents;
  busy: boolean;
  onExplain: (extractedText: string) => void;
};

export function DocumentsPanel({ documents, busy, onExplain }: Props) {
  const { t, language, date } = useI18n();
  const fileRef = useRef<HTMLInputElement>(null);
  const { selected, uploading } = documents;

  useEffect(() => {
    documents.load();
  }, []);

  async function handleFile(file?: File) {
    if (!file) return;
    await documents.upload(file);
    if (fileRef.current) fileRef.current.value = "";
  }

  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("docsEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("docsTitle")}</h1>
      <p className="mt-2 text-sm text-[var(--secondary-text)]">
        {t("docsIntro", { language: languageName(language) })}
      </p>
      <button
        type="button"
        onClick={() => fileRef.current?.click()}
        disabled={uploading}
        className="mt-6 flex w-full flex-col items-center rounded-3xl border-2 border-dashed border-emerald-300 bg-white px-6 py-12 text-center hover:bg-[var(--mint)] disabled:opacity-50"
      >
        <UploadCloud size={34} className="text-[var(--primary)]" aria-hidden="true" />
        <b className="mt-3">{uploading ? t("uploading") : t("chooseDocument")}</b>
        <span className="mt-1 text-xs text-[var(--secondary-text)]">{t("docFormats")}</span>
      </button>
      <input
        ref={fileRef}
        type="file"
        aria-label={t("chooseDocument")}
        accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
        className="hidden"
        onChange={(e) => handleFile(e.target.files?.[0])}
      />
      {selected && (
        <section className="mt-5 rounded-2xl border border-[var(--outline)] bg-white p-5" aria-label={selected.filename}>
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <FileText className="shrink-0 text-[var(--primary)]" aria-hidden="true" />
              <div className="min-w-0">
                <b className="block truncate text-sm">{selected.filename}</b>
                <p className="text-xs text-[var(--secondary-text)]">{t("uploadedOn", { date: date(selected.created_at) })}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={documents.close}
              aria-label={t("close")}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-slate-500 hover:bg-[var(--background)]"
            >
              <X size={18} aria-hidden="true" />
            </button>
          </div>
          <h2 className="mt-5 font-semibold">{t("extractedText")}</h2>
          <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap rounded-xl bg-[var(--background)] p-4 text-xs leading-5">
            {selected.extracted_text || t("noText")}
          </pre>
          <p className="mt-3 text-xs text-amber-800">{t("verifyExtracted")}</p>
          <button
            type="button"
            onClick={() => onExplain(selected.extracted_text)}
            disabled={busy || !selected.extracted_text}
            className="mt-4 inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--primary)] px-5 text-sm font-semibold text-white disabled:opacity-40"
          >
            <Volume2 size={16} aria-hidden="true" /> {t("explainThis")}
          </button>
        </section>
      )}
      <DocumentList documents={documents} busy={busy} onExplain={onExplain} />
    </div>
  );
}
