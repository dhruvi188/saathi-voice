import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { TaskItem } from "@/components/TaskItem";
import { Timeline } from "@/components/Timeline";
import type { Journey } from "@/hooks/useJourney";
import { useI18n } from "@/lib/i18n";

export function JourneyPanel({ journey }: { journey: Journey }) {
  const { t } = useI18n();
  const [title, setTitle] = useState("");
  const [adding, setAdding] = useState(false);
  const { tasks, timeline, loading } = journey;

  useEffect(() => {
    journey.load();
  }, []);

  async function add() {
    setAdding(true);
    if (await journey.add(title)) setTitle("");
    setAdding(false);
  }

  return (
    <div className="max-w-3xl">
      <p className="text-sm font-medium text-[var(--primary)]">{t("journeyEyebrow")}</p>
      <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("journeyTitle")}</h1>
      <p className="mt-2 text-sm text-[var(--secondary-text)]">{t("journeyIntro")}</p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          add();
        }}
        className="mt-6 rounded-2xl border border-[var(--outline)] bg-white p-4"
      >
        <label htmlFor="new-task" className="text-sm font-semibold text-slate-700">
          {t("newTaskLabel")}
        </label>
        <div className="mt-2 flex flex-col gap-2 sm:flex-row">
          <input
            id="new-task"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder={t("newTaskPlaceholder")}
            className="min-h-11 min-w-0 flex-1 rounded-xl border border-[var(--outline)] px-3 text-base"
          />
          <button
            type="submit"
            disabled={adding || !title.trim()}
            className="inline-flex min-h-11 items-center justify-center gap-2 rounded-full bg-[var(--primary)] px-5 text-sm font-semibold text-white disabled:opacity-40"
          >
            <Plus size={16} aria-hidden="true" /> {t("addTask")}
          </button>
        </div>
      </form>

      <div className="mt-4 space-y-3">
        {loading && tasks.length === 0 ? (
          <p className="text-sm text-[var(--secondary-text)]">{t("loading")}</p>
        ) : tasks.length === 0 ? (
          <p className="rounded-2xl border border-[var(--outline)] bg-white p-4 text-sm text-[var(--secondary-text)]">
            {t("tasksEmpty")}
          </p>
        ) : (
          tasks.map((task) => (
            <TaskItem key={task.id} task={task} onToggle={journey.toggle} onDelete={journey.remove} />
          ))
        )}
      </div>

      <Timeline events={timeline} loading={loading} />
    </div>
  );
}
