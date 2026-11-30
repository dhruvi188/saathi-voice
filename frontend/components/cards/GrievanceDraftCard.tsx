import { useState } from "react";
import { CircleAlert, Copy, Download, ExternalLink, FileWarning, Paperclip, Phone } from "lucide-react";
import { downloadFile } from "@/lib/download";
import { useI18n } from "@/lib/i18n";
import type { GrievanceDraft } from "@/lib/types";

const CGRMS_URL = "https://cgrms.pmjay.gov.in";

type Translate = ReturnType<typeof useI18n>["t"];

function fieldRows(draft: GrievanceDraft, t: Translate): [string, string | null][] {
  return [
    [t("fieldHospital"), draft.hospital_name || null],
    [t("fieldPatient"), draft.patient_name],
    [t("fieldDate"), draft.incident_date],
    [t("fieldIssue"), t(`issue_${draft.issue_type}`)],
    [t("fieldAmount"), draft.amount_charged === null ? null : `₹${draft.amount_charged.toLocaleString("en-IN")}`],
  ];
}

function draftText(draft: GrievanceDraft, t: Translate): string {
  const list = (items: string[]) => items.map((item) => `- ${item}`).join("\n");
  return [
    t("grievanceTitle"),
    ...fieldRows(draft, t).map(([label, value]) => `${label}: ${value ?? t("notGiven")}`),
    "",
    `${t("fieldSummary")}:`,
    draft.summary,
    ...(draft.missing_details.length ? ["", `${t("missingTitle")}:`, list(draft.missing_details)] : []),
    ...(draft.evidence_to_attach.length ? ["", `${t("evidenceTitle")}:`, list(draft.evidence_to_attach)] : []),
    "",
    `${t("whereToSubmit")}:`,
    list(draft.where_to_submit.map(({ channel, detail }) => `${channel}: ${detail}`)),
  ].join("\n");
}

export function GrievanceDraftCard({ draft }: { draft: GrievanceDraft }) {
  const { t, date } = useI18n();
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");

  async function copy() {
    try {
      await navigator.clipboard.writeText(draftText(draft, t));
      setCopyState("copied");
    } catch {
      setCopyState("failed");
    }
  }

  function download() {
    downloadFile(`complaint-draft-${draft.id}.txt`, draftText(draft, t), "text/plain;charset=utf-8");
  }

  return (
    <section className="rounded-2xl border border-[var(--outline)] bg-white p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="flex items-center gap-2 font-semibold text-[var(--dark-green)]">
          <FileWarning size={18} aria-hidden="true" /> {t("grievanceTitle")}
        </h3>
        <span className="text-xs text-[var(--secondary-text)]">{t("createdOn", { date: date(draft.created_at) })}</span>
      </div>
      <p className="mt-1 text-sm text-[var(--secondary-text)]">{t("grievanceIntro")}</p>

      <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
        {fieldRows(draft, t).map(([label, value]) => (
          <div key={label} className="rounded-xl bg-[var(--background)] p-3">
            <dt className="text-xs text-[var(--secondary-text)]">{label}</dt>
            <dd className={value ? "font-medium text-slate-800" : "font-medium italic text-amber-800"}>
              {value ?? t("notGiven")}
            </dd>
          </div>
        ))}
      </dl>
      <div className="mt-2 rounded-xl bg-[var(--background)] p-3 text-sm">
        <p className="text-xs text-[var(--secondary-text)]">{t("fieldSummary")}</p>
        <p className="mt-1 whitespace-pre-wrap leading-6 text-slate-800">{draft.summary}</p>
      </div>

      {draft.missing_details.length > 0 && (
        <div className="mt-3 rounded-xl border-2 border-amber-400 bg-amber-50 p-3 text-sm text-amber-900">
          <p className="flex items-center gap-2 font-semibold">
            <CircleAlert size={16} aria-hidden="true" /> {t("missingTitle")}
          </p>
          <ul className="mt-2 list-disc space-y-1 pl-6">
            {draft.missing_details.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {draft.evidence_to_attach.length > 0 && (
        <div className="mt-3 text-sm">
          <p className="flex items-center gap-2 font-semibold text-slate-700">
            <Paperclip size={16} aria-hidden="true" /> {t("evidenceTitle")}
          </p>
          <ul className="mt-2 list-disc space-y-1 pl-6 text-slate-700">
            {draft.evidence_to_attach.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-3 rounded-xl bg-[var(--mint)] p-3 text-sm">
        <p className="font-semibold text-[var(--dark-green)]">{t("whereToSubmit")}</p>
        <ul className="mt-1 space-y-1 text-slate-700">
          {draft.where_to_submit.map(({ channel, detail }) => (
            <li key={`${channel}-${detail}`}>
              <b>{channel}:</b> {detail}
            </li>
          ))}
        </ul>
        <div className="mt-3 flex flex-wrap gap-2">
          <a
            href="tel:14555"
            className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--primary)] px-4 font-semibold text-white"
          >
            <Phone size={16} aria-hidden="true" /> {t("callHelpline")}
          </a>
          <a
            href={CGRMS_URL}
            target="_blank"
            rel="noreferrer"
            className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] bg-white px-4 font-semibold text-[var(--primary)]"
          >
            <ExternalLink size={16} aria-hidden="true" /> {t("openCgrms")}
          </a>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={copy}
          className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] px-4 text-sm font-semibold text-slate-700 hover:bg-[var(--background)]"
        >
          <Copy size={16} aria-hidden="true" /> {copyState === "copied" ? t("copied") : t("copySummary")}
        </button>
        <button
          type="button"
          onClick={download}
          className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] px-4 text-sm font-semibold text-slate-700 hover:bg-[var(--background)]"
        >
          <Download size={16} aria-hidden="true" /> {t("downloadTxt")}
        </button>
        <span role="status" className="text-xs text-red-700">
          {copyState === "failed" ? t("copyFailed") : ""}
        </span>
      </div>
    </section>
  );
}
