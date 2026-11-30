import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { createTask, deleteTask, getTimeline, listTasks, updateTask } from "@/lib/api";
import type { Task, TimelineEvent } from "@/lib/types";

export function useJourney(notifier: Notifier) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const [nextTasks, nextTimeline] = await Promise.all([listTasks(), getTimeline()]);
      setTasks(nextTasks);
      setTimeline(nextTimeline);
    } catch (e) {
      notifier.error(e);
    } finally {
      setLoading(false);
    }
  }

  async function refreshTimeline() {
    try {
      setTimeline(await getTimeline());
    } catch (e) {
      notifier.error(e);
    }
  }

  async function add(title: string): Promise<boolean> {
    if (!title.trim()) return false;
    try {
      const task = await createTask(title.trim());
      setTasks((old) => [...old, task]);
      await refreshTimeline();
      return true;
    } catch (e) {
      notifier.error(e);
      return false;
    }
  }

  async function toggle(task: Task) {
    try {
      const updated = await updateTask(task.id, { status: task.status === "done" ? "pending" : "done" });
      setTasks((old) => old.map((item) => (item.id === updated.id ? updated : item)));
      await refreshTimeline();
    } catch (e) {
      notifier.error(e);
    }
  }

  async function remove(task: Task) {
    try {
      await deleteTask(task.id);
      setTasks((old) => old.filter((item) => item.id !== task.id));
    } catch (e) {
      notifier.error(e);
    }
  }

  return { tasks, timeline, loading, load, add, toggle, remove };
}

export type Journey = ReturnType<typeof useJourney>;
