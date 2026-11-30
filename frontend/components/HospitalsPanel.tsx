import { useState } from "react";
import { Search } from "lucide-react";
import { HospitalList } from "@/components/cards/HospitalList";
import type { HospitalSearch } from "@/hooks/useHospitalSearch";
import { useI18n } from "@/lib/i18n";

export function HospitalsPanel({ hospitals }: { hospitals: HospitalSearch }) {
  const { t } = useI18n();
  const [city, setCity] = useState(hospitals.query?.city ?? "");
  const [treatment, setTreatment] = useState(hospitals.query?.treatment ?? "");
  const { result, query, searching } = hospitals;

  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("hospitalsEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("navHospitals")}</h1>
      <p className="mt-2 text-sm text-[var(--secondary-text)]">{t("hospitalsIntro")}</p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          hospitals.search(city, treatment);
        }}
        className="mt-6 grid gap-4 rounded-2xl border border-[var(--outline)] bg-white p-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
      >
        <div>
          <label htmlFor="hospital-city" className="text-sm font-semibold text-slate-700">
            {t("cityLabel")}
          </label>
          <input
            id="hospital-city"
            required
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder={t("cityPlaceholder")}
            autoComplete="address-level2"
            className="mt-1 min-h-11 w-full rounded-xl border border-[var(--outline)] px-3 text-base"
          />
        </div>
        <div>
          <label htmlFor="hospital-treatment" className="text-sm font-semibold text-slate-700">
            {t("treatmentLabel")}
          </label>
          <input
            id="hospital-treatment"
            value={treatment}
            onChange={(e) => setTreatment(e.target.value)}
            placeholder={t("treatmentPlaceholder")}
            className="mt-1 min-h-11 w-full rounded-xl border border-[var(--outline)] px-3 text-base"
          />
        </div>
        <button
          type="submit"
          disabled={searching || !city.trim()}
          className="inline-flex min-h-11 items-center justify-center gap-2 rounded-full bg-[var(--primary)] px-5 text-sm font-semibold text-white disabled:opacity-40"
        >
          <Search size={16} aria-hidden="true" /> {searching ? t("searching") : t("search")}
        </button>
      </form>

      <p className="sr-only" role="status">
        {result && !searching ? t("hospitalsCount", { count: result.items.length }) : ""}
      </p>
      <section className="mt-5" aria-busy={searching}>
        {result && query ? (
          <>
            <h2 className="mb-3 text-sm font-semibold text-[var(--dark-green)]">
              {query.treatment
                ? t("hospitalsInFor", { city: query.city, treatment: query.treatment })
                : t("hospitalsIn", { city: query.city })}{" "}
              · {t("hospitalsCount", { count: result.items.length })}
            </h2>
            <HospitalList items={result.items} dataLabel={result.data_label} dataSource={result.data_source} />
          </>
        ) : (
          <p className="rounded-2xl border border-dashed border-[var(--outline)] bg-white p-5 text-center text-sm text-[var(--secondary-text)]">
            {t("hospitalsStart")}
          </p>
        )}
      </section>
    </div>
  );
}
