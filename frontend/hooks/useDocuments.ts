import { useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { deleteDocument, getDocument, listDocuments, uploadDocument } from "@/lib/api";
import type { DocumentDetail, DocumentSummary, RecordId } from "@/lib/types";

export function useDocuments(notifier: Notifier) {
  const [items, setItems] = useState<DocumentSummary[]>([]);
  const [selected, setSelected] = useState<DocumentDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      setItems(await listDocuments());
    } catch (e) {
      notifier.error(e);
    } finally {
      setLoading(false);
    }
  }

  async function upload(file: File) {
    setUploading(true);
    notifier.clear();
    try {
      const uploaded = await uploadDocument(file);
      setSelected(uploaded);
      if (uploaded.note) notifier.show(uploaded.note);
      else notifier.info("uploadedNotice");
      await load();
    } catch (e) {
      notifier.error(e, "uploadFailed");
    } finally {
      setUploading(false);
    }
  }

  async function open(id: RecordId): Promise<DocumentDetail | null> {
    try {
      const detail = await getDocument(id);
      setSelected(detail);
      return detail;
    } catch (e) {
      notifier.error(e);
      return null;
    }
  }

  async function remove(id: RecordId) {
    try {
      await deleteDocument(id);
      setItems((old) => old.filter((item) => item.id !== id));
      setSelected((current) => (current?.id === id ? null : current));
      notifier.info("documentDeleted");
    } catch (e) {
      notifier.error(e);
    }
  }

  function close() {
    setSelected(null);
  }

  return { items, selected, loading, uploading, load, upload, open, remove, close };
}

export type Documents = ReturnType<typeof useDocuments>;
