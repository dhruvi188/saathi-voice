import { Phone, Siren } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { EmergencyCardData } from "@/lib/types";

export function EmergencyCard({ card }: { card: EmergencyCardData }) {
  const { t } = useI18n();
  return (
    <section role="alert" className="rounded-2xl border-2 border-red-600 bg-red-50 p-4 text-red-900">
      <div className="flex items-center gap-2">
        <Siren size={24} aria-hidden="true" />
        <h3 className="text-lg font-bold">{t("emergencyTitle")}</h3>
      </div>
      <p className="mt-1 text-sm font-semibold">{t("emergencyBody")}</p>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        {card.numbers.map(({ label, number }) => (
          <a
            key={number}
            href={`tel:${number}`}
            aria-label={t("callNumber", { label, number })}
            className="flex min-h-14 items-center justify-center gap-2 rounded-xl bg-red-700 px-4 text-lg font-bold text-white hover:bg-red-800"
          >
            <Phone size={20} aria-hidden="true" />
            {label} · {number}
          </a>
        ))}
      </div>
    </section>
  );
}
