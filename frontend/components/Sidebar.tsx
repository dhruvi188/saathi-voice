import { ShieldCheck } from "lucide-react";
import { Brand } from "@/components/Brand";
import { useI18n } from "@/lib/i18n";
import { NAV_ITEMS } from "@/lib/navigation";
import type { Tab } from "@/lib/types";

type Props = {
  activeTab: Tab;
  onSelect: (tab: Tab) => void;
};

export function Sidebar({ activeTab, onSelect }: Props) {
  const { t } = useI18n();
  return (
    <aside className="hidden w-64 shrink-0 border-r border-[var(--outline)] bg-white p-5 lg:flex lg:flex-col">
      <Brand />
      <nav className="mt-10 space-y-1" aria-label={t("navMain")}>
        <p className="mb-3 px-3 text-[11px] font-bold uppercase tracking-[.16em] text-[var(--secondary-text)]">
          {t("navWorkspace")}
        </p>
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => onSelect(id)}
            aria-current={activeTab === id ? "page" : undefined}
            className={`flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm transition ${
              activeTab === id ? "bg-[var(--mint)] font-semibold text-[var(--primary)]" : "text-slate-600 hover:bg-slate-50"
            }`}
          >
            <Icon size={18} aria-hidden="true" />
            {t(label)}
          </button>
        ))}
      </nav>
      <div className="mt-auto rounded-2xl bg-[var(--mint)] p-4">
        <ShieldCheck className="text-[var(--primary)]" aria-hidden="true" />
        <p className="mt-2 text-sm font-semibold text-[var(--dark-green)]">{t("sidebarPrivacyTitle")}</p>
        <p className="mt-1 text-xs leading-5 text-slate-600">{t("sidebarPrivacyBody")}</p>
      </div>
    </aside>
  );
}
