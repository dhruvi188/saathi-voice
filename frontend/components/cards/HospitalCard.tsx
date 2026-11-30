import { BadgeCheck, CircleCheck, CircleHelp, CircleX, MapPin, Phone, type LucideIcon } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { HospitalResult, TreatmentStatus } from "@/lib/types";

const STATUS: Record<TreatmentStatus, { icon: LucideIcon; className: string }> = {
  verified: { icon: CircleCheck, className: "border-emerald-300 bg-emerald-50 text-emerald-900" },
  unavailable: { icon: CircleX, className: "border-red-300 bg-red-50 text-red-900" },
  needs_confirmation: { icon: CircleHelp, className: "border-amber-300 bg-amber-50 text-amber-900" },
};

function addressLine(hospital: HospitalResult): string {
  const parts = [hospital.address, hospital.city, hospital.district, hospital.state].filter(Boolean);
  return [...new Set(parts)].join(", ");
}

export function HospitalCard({ hospital }: { hospital: HospitalResult }) {
  const { t } = useI18n();
  const status = hospital.treatment_status ? STATUS[hospital.treatment_status] : null;
  const StatusIcon = status?.icon;

  return (
    <article className="rounded-2xl border border-[var(--outline)] bg-white p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="font-semibold text-[var(--dark-green)]">{hospital.name}</h4>
        <span className="rounded-full bg-[var(--background)] px-2 py-1 text-xs text-slate-600">
          {t(`ownership_${hospital.ownership}`)}
        </span>
      </div>
      <p className="mt-2 flex items-start gap-2 text-sm text-slate-600">
        <MapPin size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
        {addressLine(hospital)}
      </p>
      {hospital.phone && (
        <a
          href={`tel:${hospital.phone.replace(/[^\d+]/g, "")}`}
          aria-label={t("callHospital", { name: hospital.name, phone: hospital.phone })}
          className="mt-2 inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] px-4 text-sm font-semibold text-[var(--primary)] hover:bg-[var(--mint)]"
        >
          <Phone size={16} aria-hidden="true" />
          {hospital.phone}
        </a>
      )}
      <div className="mt-3 flex flex-wrap gap-2 text-xs font-semibold">
        {hospital.pmjay_empanelled ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-300 bg-emerald-50 px-2 py-1 text-emerald-900">
            <BadgeCheck size={14} aria-hidden="true" /> {t("pmjayEmpanelled")}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full border border-slate-300 bg-slate-50 px-2 py-1 text-slate-700">
            <CircleX size={14} aria-hidden="true" /> {t("pmjayNotEmpanelled")}
          </span>
        )}
        {status && StatusIcon && hospital.treatment_status && (
          <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-1 ${status.className}`}>
            <StatusIcon size={14} aria-hidden="true" /> {t(`status_${hospital.treatment_status}`)}
          </span>
        )}
      </div>
      {hospital.specialties.length > 0 && (
        <p className="mt-3 text-xs leading-5 text-[var(--secondary-text)]">
          <b className="text-slate-600">{t("specialties")}:</b> {hospital.specialties.join(", ")}
        </p>
      )}
    </article>
  );
}
