import { t, type MessageKey } from "@/lib/i18n";
import type { Language } from "@/lib/types";

export class ApiError extends Error {
  readonly status: number;

  constructor(detail: string, status: number) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
  }
}

export class NetworkError extends Error {
  constructor() {
    super("");
    this.name = "NetworkError";
  }
}

export function errorMessage(error: unknown, language: Language, fallback: MessageKey = "errorGeneric"): string {
  if (error instanceof NetworkError) return t(language, "errorUnreachable");
  if (error instanceof ApiError && error.message) return error.message;
  return t(language, fallback);
}
