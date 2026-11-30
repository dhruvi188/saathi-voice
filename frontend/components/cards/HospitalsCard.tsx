import { Hospital } from "lucide-react";
import { HospitalList } from "@/components/cards/HospitalList";
import { useI18n } from "@/lib/i18n";
import type { HospitalsCardData } from "@/lib/types";

export function HospitalsCard({ card }: { card: HospitalsCardData }) {
  const { t } = useI18n();
  const { city, treatment } = card.query;
  return (
    <section className="rounded-2xl border border-[var(--outline)] bg-[var(--mint)] p-3 sm:p-4">
      <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-[var(--dark-green)]">
        <Hospital size={18} aria-hidden="true" />
        {treatment ? t("hospitalsInFor", { city, treatment }) : t("hospitalsIn", { city })}
      </h3>
      <HospitalList items={card.items} dataLabel={card.data_label} dataSource={card.data_source} />
    </section>
  );
}
