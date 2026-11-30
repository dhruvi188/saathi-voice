import { ApiError, NetworkError } from "@/lib/errors";
import type {
  ConversationDetail,
  ConversationSummary,
  DataExport,
  Deleted,
  DocumentDetail,
  DocumentSummary,
  GrievanceDraft,
  HospitalSearchResult,
  Language,
  MemoryItem,
  MessageReply,
  RecordId,
  Task,
  TaskStatus,
  TimelineEvent,
  UploadedDocument,
  VoiceStatus,
} from "@/lib/types";

const API = process.env.NEXT_PUBLIC_API_BASE_URL || "/api/v1";

async function call(path: string, init: RequestInit = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${API}${path}`, { credentials: "same-origin", ...init });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new NetworkError();
  }
  if (response.ok) return response;
  const body: unknown = await response.json().catch(() => null);
  const detail = body && typeof body === "object" && "detail" in body ? body.detail : null;
  if (typeof detail === "string" && detail) throw new ApiError(detail, response.status);
  if (response.status >= 500) throw new NetworkError();
  throw new ApiError("", response.status);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  return (await call(path, init)).json();
}

function sendJson<T>(method: "POST" | "PATCH", path: string, payload: unknown): Promise<T> {
  return request<T>(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

function remove(path: string): Promise<Deleted> {
  return request(path, { method: "DELETE" });
}

function segment(id: RecordId): string {
  return encodeURIComponent(String(id));
}

export function createConversation(language: Language): Promise<{ id: string; language: Language }> {
  return sendJson("POST", "/conversations", { language });
}

export function listConversations(): Promise<ConversationSummary[]> {
  return request("/conversations");
}

export function getConversation(id: string): Promise<ConversationDetail> {
  return request(`/conversations/${segment(id)}`);
}

export function deleteConversation(id: string): Promise<Deleted> {
  return remove(`/conversations/${segment(id)}`);
}

export function sendMessage(
  conversationId: string,
  payload: { message: string; language: Language; document_text?: string },
): Promise<MessageReply> {
  return sendJson("POST", `/conversations/${segment(conversationId)}/messages`, payload);
}

export function searchHospitals(city: string, treatment: string, limit = 10): Promise<HospitalSearchResult> {
  const params = new URLSearchParams({ city, limit: String(limit) });
  if (treatment) params.set("treatment", treatment);
  return request(`/hospitals?${params}`);
}

export function listTasks(): Promise<Task[]> {
  return request("/journey/tasks");
}

export function createTask(title: string): Promise<Task> {
  return sendJson("POST", "/journey/tasks", { title });
}

export function updateTask(id: number, changes: { status?: TaskStatus; title?: string }): Promise<Task> {
  return sendJson("PATCH", `/journey/tasks/${segment(id)}`, changes);
}

export function deleteTask(id: number): Promise<Deleted> {
  return remove(`/journey/tasks/${segment(id)}`);
}

export function getTimeline(): Promise<TimelineEvent[]> {
  return request("/journey/timeline");
}

export function uploadDocument(file: File): Promise<UploadedDocument> {
  const data = new FormData();
  data.append("file", file);
  return request("/documents", { method: "POST", body: data });
}

export function listDocuments(): Promise<DocumentSummary[]> {
  return request("/documents");
}

export function getDocument(id: RecordId): Promise<DocumentDetail> {
  return request(`/documents/${segment(id)}`);
}

export function deleteDocument(id: RecordId): Promise<Deleted> {
  return remove(`/documents/${segment(id)}`);
}

export function listGrievances(): Promise<GrievanceDraft[]> {
  return request("/grievances");
}

export function exportMyData(): Promise<DataExport> {
  return request("/me/export");
}

export function deleteMyData(): Promise<Deleted> {
  return remove("/me");
}

export function listMemory(): Promise<MemoryItem[]> {
  return request("/memory");
}

export function saveMemory(content: string, consent: boolean): Promise<{ id: number; saved: boolean }> {
  return sendJson("POST", "/memory", { content, consent });
}

export function deleteMemory(id: number): Promise<Deleted> {
  return remove(`/memory/${segment(id)}`);
}

export function getVoiceStatus(): Promise<VoiceStatus> {
  return request("/voice/status");
}

export function transcribe(form: FormData): Promise<{ text: string; detected_language: string | null }> {
  return request("/voice/transcribe", { method: "POST", body: form });
}

export async function synthesizeSpeech(text: string, language: Language, signal: AbortSignal): Promise<Blob> {
  const response = await call("/voice/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, language }),
    signal,
  });
  return response.blob();
}
