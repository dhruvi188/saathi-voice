import { useEffect, useState } from "react";
import { Ellipsis, X } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import { MOBILE_MORE_ITEMS, MOBILE_PRIMARY_ITEMS } from "@/lib/navigation";
import type { Tab } from "@/lib/types";

type Props = {
  activeTab: Tab;
  onSelect: (tab: Tab) => void;
};

const ITEM_CLASS = "flex min-h-14 min-w-0 flex-col items-center justify-center gap-1 rounded-xl px-1 text-[11px] leading-tight";

export function MobileNav({ activeTab, onSelect }: Props) {
  const { t } = useI18n();
  const [moreOpen, setMoreOpen] = useState(false);
  const moreActive = MOBILE_MORE_ITEMS.some((item) => item.id === activeTab);

  useEffect(() => {
    if (!moreOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMoreOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [moreOpen]);

  function select(tab: Tab) {
    setMoreOpen(false);
    onSelect(tab);
  }

  return (
    <div className="lg:hidden">
      {moreOpen && (
        <>
          <button
            type="button"
            aria-label={t("close")}
            onClick={() => setMoreOpen(false)}
            className="fixed inset-0 z-20 bg-black/30"
          />
          <div
            id="more-sheet"
            role="dialog"
            aria-label={t("navMoreTitle")}
            className="fixed bottom-[72px] left-0 right-0 z-30 rounded-t-3xl border-t border-[var(--outline)] bg-white p-4 pb-5"
          >
            <div className="mb-2 flex items-center justify-between">
              <p className="font-semibold text-[var(--dark-green)]">{t("navMoreTitle")}</p>
              <button
                type="button"
                onClick={() => setMoreOpen(false)}
                aria-label={t("close")}
                autoFocus
                className="flex h-11 w-11 items-center justify-center rounded-lg text-slate-600"
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {MOBILE_MORE_ITEMS.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => select(id)}
                  aria-current={activeTab === id ? "page" : undefined}
                  className={`flex min-h-14 items-center gap-3 rounded-2xl border px-3 text-left text-sm ${
                    activeTab === id
                      ? "border-emerald-300 bg-[var(--mint)] font-semibold text-[var(--primary)]"
                      : "border-[var(--outline)] text-slate-700"
                  }`}
                >
                  <Icon size={20} aria-hidden="true" />
                  {t(label)}
                </button>
              ))}
            </div>
          </div>
        </>
      )}
      <nav
        aria-label={t("navMain")}
        className="fixed bottom-0 left-0 right-0 z-30 grid grid-cols-5 gap-1 border-t border-[var(--outline)] bg-white px-1 py-1"
      >
        {MOBILE_PRIMARY_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => select(id)}
            aria-current={activeTab === id ? "page" : undefined}
            className={`${ITEM_CLASS} ${activeTab === id ? "font-semibold text-[var(--primary)]" : "text-slate-600"}`}
          >
            <Icon size={20} aria-hidden="true" />
            <span className="line-clamp-2 text-center">{t(label)}</span>
          </button>
        ))}
        <button
          type="button"
          onClick={() => setMoreOpen(!moreOpen)}
          aria-expanded={moreOpen}
          aria-controls="more-sheet"
          className={`${ITEM_CLASS} ${moreActive || moreOpen ? "font-semibold text-[var(--primary)]" : "text-slate-600"}`}
        >
          <Ellipsis size={20} aria-hidden="true" />
          <span className="line-clamp-2 text-center">{t("navMore")}</span>
        </button>
      </nav>
    </div>
  );
}
