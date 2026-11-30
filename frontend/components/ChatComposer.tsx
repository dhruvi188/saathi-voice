import { Loader2, Mic, Pencil, Send, Square } from "lucide-react";
import type { VoiceChat } from "@/hooks/useVoiceChat";
import { useI18n } from "@/lib/i18n";

export function ChatComposer({ chat }: { chat: VoiceChat }) {
  const { t } = useI18n();
  const { message, setMessage, busy, micState, autoSendIn, submit, toggleMic, cancelAutoSend } = chat;
  const listening = micState === "listening";
  const transcribing = micState === "transcribing";

  return (
    <>
      {autoSendIn !== null && (
        <div className="mt-3 flex justify-center">
          <button
            type="button"
            onClick={cancelAutoSend}
            className="inline-flex min-h-11 items-center gap-2 rounded-full border border-emerald-300 bg-[var(--mint)] px-4 text-sm font-semibold text-[var(--dark-green)]"
          >
            <Pencil size={16} aria-hidden="true" /> {t("autoSend", { seconds: autoSendIn })}
          </button>
        </div>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
        className="mt-3 flex gap-2 rounded-2xl border border-[var(--outline)] bg-white p-2"
      >
        <button
          type="button"
          onClick={toggleMic}
          disabled={busy || transcribing}
          aria-label={listening ? t("micStop") : t("micStart")}
          className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-white disabled:opacity-40 ${
            listening ? "bg-red-600" : "bg-[var(--dark-green)]"
          }`}
        >
          {listening ? (
            <Square size={18} aria-hidden="true" />
          ) : transcribing ? (
            <Loader2 size={18} className="motion-safe:animate-spin" aria-hidden="true" />
          ) : (
            <Mic size={18} aria-hidden="true" />
          )}
        </button>
        <label htmlFor="chat-message" className="sr-only">
          {t("messageLabel")}
        </label>
        <input
          id="chat-message"
          value={message}
          onChange={(e) => {
            cancelAutoSend();
            setMessage(e.target.value);
          }}
          onFocus={cancelAutoSend}
          onPointerDown={cancelAutoSend}
          placeholder={t("messagePlaceholder")}
          className="min-w-0 flex-1 rounded-lg bg-transparent px-3 text-base"
        />
        <button
          type="submit"
          disabled={busy || !message.trim()}
          aria-label={t("sendLabel")}
          className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[var(--primary)] text-white disabled:opacity-40"
        >
          <Send size={18} aria-hidden="true" />
        </button>
      </form>
    </>
  );
}
