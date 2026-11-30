import { useState } from "react";
import { Download, TriangleAlert, Trash2 } from "lucide-react";
import type { MyData } from "@/hooks/useMyData";
import { useI18n } from "@/lib/i18n";

export function MyDataSection({ myData }: { myData: MyData }) {
  const { t } = useI18n();
  const [confirming, setConfirming] = useState(false);
  const { exporting, deleting } = myData;

  async function deleteAll() {
    if (await myData.deleteAll()) setConfirming(false);
  }

  return (
    <section className="mt-5 rounded-2xl border border-[var(--outline)] bg-white p-5">
      <h2 className="font-bold">{t("yourDataTitle")}</h2>
      <p className="mt-1 text-sm leading-6 text-[var(--secondary-text)]">{t("yourDataBody")}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={myData.download}
          disabled={exporting}
          className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] px-4 text-sm font-semibold text-[var(--primary)] hover:bg-[var(--mint)] disabled:opacity-50"
        >
          <Download size={16} aria-hidden="true" /> {exporting ? t("working") : t("downloadData")}
        </button>
        {!confirming && (
          <button
            type="button"
            onClick={() => setConfirming(true)}
            className="inline-flex min-h-11 items-center gap-2 rounded-full border border-red-300 px-4 text-sm font-semibold text-red-700 hover:bg-red-50"
          >
            <Trash2 size={16} aria-hidden="true" /> {t("deleteAll")}
          </button>
        )}
      </div>
      {confirming && (
        <div role="alertdialog" aria-labelledby="delete-all-title" className="mt-4 rounded-xl border-2 border-red-300 bg-red-50 p-4">
          <p id="delete-all-title" className="flex items-center gap-2 font-semibold text-red-900">
            <TriangleAlert size={18} aria-hidden="true" /> {t("deleteConfirmTitle")}
          </p>
          <p className="mt-1 text-sm leading-6 text-red-900">{t("deleteConfirmBody")}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={deleteAll}
              disabled={deleting}
              className="min-h-11 rounded-full bg-red-700 px-4 text-sm font-semibold text-white disabled:opacity-50"
            >
              {deleting ? t("working") : t("deleteConfirmYes")}
            </button>
            <button
              type="button"
              onClick={() => setConfirming(false)}
              disabled={deleting}
              autoFocus
              className="min-h-11 rounded-full border border-[var(--outline)] bg-white px-4 text-sm font-semibold text-slate-700"
            >
              {t("cancel")}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
