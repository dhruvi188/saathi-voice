import { useEffect, useState } from "react";
import { ShieldCheck, Trash2 } from "lucide-react";
import { MyDataSection } from "@/components/MyDataSection";
import type { MyData } from "@/hooks/useMyData";
import type { Memory } from "@/hooks/useMemory";
import { useI18n } from "@/lib/i18n";

type Props = { memory: Memory; myData: MyData };

export function PrivacyPanel({ memory, myData }: Props) {
  const { t } = useI18n();
  const [detail, setDetail] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    memory.load();
  }, []);

  async function save() {
    setSaving(true);
    if (await memory.save(detail)) setDetail("");
    setSaving(false);
  }

  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("privacyEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("navPrivacy")}</h1>
      <div className="mt-6 rounded-2xl border border-[var(--outline)] bg-white p-5">
        <div className="flex items-start gap-3">
          <ShieldCheck className="mt-1 shrink-0 text-[var(--primary)]" aria-hidden="true" />
          <div>
            <h2 className="font-bold">{t("consentTitle")}</h2>
            <p className="mt-1 text-sm leading-6 text-[var(--secondary-text)]">{t("consentBody")}</p>
          </div>
        </div>
        <label className="mt-5 flex min-h-11 items-center gap-3 rounded-xl bg-[var(--background)] p-4 text-sm">
          <input
            type="checkbox"
            checked={memory.consent}
            onChange={(e) => memory.setConsent(e.target.checked)}
            className="h-5 w-5 shrink-0 accent-[var(--primary)]"
          />
          {t("consentCheckbox")}
        </label>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            save();
          }}
          className="mt-4"
        >
          <label htmlFor="memory-detail" className="text-sm font-semibold text-slate-700">
            {t("memoryInputLabel")}
          </label>
          <div className="mt-2 flex flex-col gap-2 sm:flex-row">
            <input
              id="memory-detail"
              value={detail}
              onChange={(e) => setDetail(e.target.value)}
              disabled={!memory.consent}
              placeholder={t("memoryInputPlaceholder")}
              className="min-h-11 min-w-0 flex-1 rounded-xl border border-[var(--outline)] px-3 text-base disabled:bg-slate-50"
            />
            <button
              type="submit"
              disabled={!memory.consent || saving || !detail.trim()}
              className="min-h-11 rounded-full bg-[var(--primary)] px-5 text-sm font-semibold text-white disabled:opacity-40"
            >
              {t("saveDetail")}
            </button>
          </div>
        </form>
      </div>
      <div className="mt-5 rounded-2xl border border-[var(--outline)] bg-white p-5">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">{t("savedDetails")}</h2>
          <button
            type="button"
            onClick={memory.load}
            className="min-h-11 rounded-full px-3 text-sm font-semibold text-[var(--primary)] hover:bg-[var(--mint)]"
          >
            {t("refresh")}
          </button>
        </div>
        {memory.memory.length === 0 ? (
          <p className="mt-3 text-sm text-[var(--secondary-text)]">
            {memory.loading ? t("loading") : t("memoryEmpty")}
          </p>
        ) : (
          <ul className="mt-3 space-y-2">
            {memory.memory.map((m) => (
              <li
                key={m.id}
                className="flex items-center justify-between gap-3 rounded-xl bg-[var(--background)] p-2 pl-3 text-sm"
              >
                <span>{m.content}</span>
                <button
                  type="button"
                  onClick={() => memory.remove(m.id)}
                  aria-label={t("deleteMemory", { content: m.content })}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-red-700 hover:bg-red-50"
                >
                  <Trash2 size={16} aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <MyDataSection myData={myData} />
    </div>
  );
}
