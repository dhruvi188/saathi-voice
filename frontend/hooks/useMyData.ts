import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { deleteMyData, exportMyData } from "@/lib/api";
import { downloadFile } from "@/lib/download";

export function useMyData(notifier: Notifier, onDeleted: () => void) {
  const [exporting, setExporting] = useState(false);
  const [deleting, setDeleting] = useState(false);

  async function download() {
    setExporting(true);
    try {
      const data = await exportMyData();
      const stamp = new Date().toISOString().slice(0, 10);
      downloadFile(`ayushman-saathi-data-${stamp}.json`, JSON.stringify(data, null, 2), "application/json");
      notifier.info("dataDownloaded");
    } catch (e) {
      notifier.error(e);
    } finally {
      setExporting(false);
    }
  }

  async function deleteAll(): Promise<boolean> {
    setDeleting(true);
    try {
      await deleteMyData();
      onDeleted();
      notifier.info("dataDeleted");
      return true;
    } catch (e) {
      notifier.error(e);
      return false;
    } finally {
      setDeleting(false);
    }
  }

  return { exporting, deleting, download, deleteAll };
}

export type MyData = ReturnType<typeof useMyData>;
