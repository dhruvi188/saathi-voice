import { Check, Sparkles, Trash2 } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { Task } from "@/lib/types";

type Props = {
  task: Task;
  onToggle: (task: Task) => void;
  onDelete: (task: Task) => void;
};

export function TaskItem({ task, onToggle, onDelete }: Props) {
  const { t } = useI18n();
  const done = task.status === "done";

  return (
    <div className="flex items-center gap-2 rounded-2xl border border-[var(--outline)] bg-white p-2">
      <button
        type="button"
        onClick={() => onToggle(task)}
        aria-label={done ? t("markPending", { title: task.title }) : t("markDone", { title: task.title })}
        className="flex min-h-11 min-w-0 flex-1 items-center gap-3 rounded-xl p-2 text-left"
      >
        <span
          className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 ${
            done ? "border-[var(--primary)] bg-[var(--primary)] text-white" : "border-slate-400"
          }`}
          aria-hidden="true"
        >
          {done && <Check size={16} />}
        </span>
        <span className="min-w-0">
          <span className={`block text-sm ${done ? "text-slate-500 line-through" : "text-slate-800"}`}>{task.title}</span>
          <span className="mt-1 flex flex-wrap gap-2 text-xs">
            <span className={done ? "font-semibold text-[var(--primary)]" : "text-[var(--secondary-text)]"}>
              {done ? t("taskDone") : t("taskPending")}
            </span>
            {task.source === "saathi" && (
              <span className="inline-flex items-center gap-1 rounded-full bg-[var(--lavender)] px-2 text-indigo-900">
                <Sparkles size={12} aria-hidden="true" /> {t("addedBySaathi")}
              </span>
            )}
          </span>
        </span>
      </button>
      <button
        type="button"
        onClick={() => onDelete(task)}
        aria-label={t("deleteTask", { title: task.title })}
        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-red-700 hover:bg-red-50"
      >
        <Trash2 size={18} aria-hidden="true" />
      </button>
    </div>
  );
}
