import type { Language } from "@/lib/languages";

export type { Language };

export type Tab = "home" | "chat" | "hospitals" | "documents" | "journey" | "help" | "benefits" | "privacy";

export type MicState = "idle" | "listening" | "transcribing";

export type RecordId = string | number;

export type VoiceStatus = {
  voice: boolean;
  ai: boolean;
  tts: boolean;
  voice_provider: string | null;
  ai_provider: string | null;
  tts_provider: string | null;
};

export type TaskStatus = "pending" | "done";

export type Task = {
  id: number;
  title: string;
  status: TaskStatus;
  source: "user" | "saathi";
  created_at: string;
  completed_at: string | null;
};

export type TimelineKind = "conversation" | "document" | "task_added" | "task_done" | "grievance";

export type TimelineEvent = { at: string; kind: TimelineKind; title: string };

export type TreatmentStatus = "verified" | "unavailable" | "needs_confirmation";

export type HospitalResult = {
  id: RecordId;
  name: string;
  address: string;
  city: string;
  district: string;
  state: string;
  phone: string;
  ownership: "public" | "private";
  specialties: string[];
  pmjay_empanelled: boolean;
  treatment_status: TreatmentStatus | null;
  source: "demo";
};

export type HospitalSearchResult = { items: HospitalResult[]; data_label: string; data_source: string };

export type IssueType = "denied_treatment" | "asked_to_pay" | "missing_documents" | "poor_care" | "other";

export type SubmissionChannel = { channel: string; detail: string };

export type GrievanceDraft = {
  id: RecordId;
  hospital_name: string;
  patient_name: string | null;
  incident_date: string | null;
  issue_type: IssueType;
  amount_charged: number | null;
  summary: string;
  evidence_to_attach: string[];
  missing_details: string[];
  where_to_submit: SubmissionChannel[];
  created_at: string;
};

export type EmergencyNumber = { label: string; number: string };

export type EmergencyCardData = { type: "emergency"; numbers: EmergencyNumber[] };

export type HospitalsCardData = {
  type: "hospitals";
  query: { city: string; treatment: string | null };
  items: HospitalResult[];
  data_label: string;
  data_source: string;
};

export type TaskAddedCardData = { type: "task_added"; task: Task };

export type GrievanceDraftCardData = { type: "grievance_draft"; draft: GrievanceDraft };

export type MemorySuggestionCardData = { type: "memory_suggestion"; content: string };

export type Card =
  | EmergencyCardData
  | HospitalsCardData
  | TaskAddedCardData
  | GrievanceDraftCardData
  | MemorySuggestionCardData;

export type Message = { role: "user" | "assistant"; content: string; cards: Card[] };

export type ConversationSummary = {
  id: string;
  language: Language;
  title: string;
  created_at: string;
  updated_at: string;
};

export type ConversationDetail = { id: string; language: Language; messages: Message[] };

export type MessageReply = {
  conversation_id: string;
  reply: string;
  language: Language;
  cards: Card[];
  emergency: boolean;
};

export type DocumentSummary = {
  id: RecordId;
  filename: string;
  media_type: string;
  created_at: string;
  preview: string;
};

export type DocumentDetail = {
  id: RecordId;
  filename: string;
  media_type: string;
  extracted_text: string;
  created_at: string;
};

export type UploadedDocument = DocumentDetail & { note: string | null };

export type MemoryItem = { id: number; content: string };

export type DataExport = {
  conversations: unknown[];
  memories: unknown[];
  tasks: unknown[];
  documents: unknown[];
  grievances: unknown[];
};

export type Deleted = { deleted: boolean };
