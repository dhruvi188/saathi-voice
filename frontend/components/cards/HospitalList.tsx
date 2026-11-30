import { Info } from "lucide-react";
import { HospitalCard } from "@/components/cards/HospitalCard";
import { useI18n } from "@/lib/i18n";
import type { HospitalResult } from "@/lib/types";

type Props = { items: HospitalResult[]; dataLabel: string; dataSource: string };

export function HospitalList({ items, dataLabel, dataSource }: Props) {
  const { t } = useI18n();
  return (
    <div className="space-y-3">
      {items.length === 0 ? (
        <p className="rounded-xl bg-white p-4 text-sm text-[var(--secondary-text)]">{t("hospitalsEmpty")}</p>
      ) : (
        items.map((hospital) => <HospitalCard key={hospital.id} hospital={hospital} />)
      )}
      <p className="flex items-start gap-2 rounded-xl bg-[var(--peach)] p-3 text-xs leading-5 text-amber-900">
        <Info size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
        {dataSource === "demo" ? t("hospitalsDemoLabel") : dataLabel}
      </p>
    </div>
  );
}
