import { useState } from "react";
import { History, MessageCircle, Plus, VolumeX } from "lucide-react";
import { ChatComposer } from "@/components/ChatComposer";
import { ChatMessage } from "@/components/ChatMessage";
import { ConversationList } from "@/components/ConversationList";
import { MicStatus } from "@/components/MicStatus";
import type { CardActions } from "@/components/cards/CardList";
import type { Conversations } from "@/hooks/useConversations";
import type { VoiceChat } from "@/hooks/useVoiceChat";
import { languageName, useI18n, type MessageKey } from "@/lib/i18n";
import type { VoiceStatus } from "@/lib/types";

const STARTERS: MessageKey[] = ["starter1", "starter2", "starter3"];

type Props = {
  chat: VoiceChat;
  conversations: Conversations;
  cardActions: CardActions;
  onDeleteConversation: (id: string) => void;
};

function statusKey(status: VoiceStatus | null): MessageKey {
  if (status && !status.voice) return "keyVoiceMissing";
  if (status && !status.ai) return "keyAiMissing";
  return "keyStatusOk";
}

export function ChatPanel({ chat, conversations, cardActions, onDeleteConversation }: Props) {
  const { t, language } = useI18n();
  const [showPast, setShowPast] = useState(false);
  const { messages, busy, micState, recordedSeconds, speaking, voiceStatus, bottomRef } = chat;

  function togglePast() {
    if (!showPast) conversations.load();
    setShowPast(!showPast);
  }

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-4">
        <p className="text-sm font-medium text-[var(--primary)]">{t("chatEyebrow")}</p>
        <h1 className="mt-1 text-3xl font-semibold text-[var(--dark-green)]">{t("chatTitle")}</h1>
        <p className="mt-2 text-sm text-[var(--secondary-text)]">
          {t("chatIntro", { language: languageName(language) })}
        </p>
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={chat.startNewChat}
          className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--primary)] px-4 text-sm font-semibold text-white"
        >
          <Plus size={16} aria-hidden="true" /> {t("newConversation")}
        </button>
        <button
          type="button"
          onClick={togglePast}
          aria-expanded={showPast}
          aria-controls="past-conversations"
          className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] bg-white px-4 text-sm font-semibold text-[var(--primary)]"
        >
          <History size={16} aria-hidden="true" /> {t("pastConversations")}
        </button>
      </div>
      {showPast && (
        <section
          id="past-conversations"
          aria-label={t("pastConversations")}
          className="mb-4 rounded-2xl border border-[var(--outline)] bg-[var(--background)] p-2"
        >
          <ConversationList
            conversations={conversations}
            activeId={chat.conversationId}
            onOpen={(id) => {
              chat.openConversation(id);
              setShowPast(false);
            }}
            onDelete={onDeleteConversation}
          />
        </section>
      )}
      <div className="min-h-[380px] rounded-3xl border border-[var(--outline)] bg-white p-4 sm:p-6">
        {messages.length === 0 ? (
          <div className="flex min-h-[330px] flex-col items-center justify-center text-center">
            <div className="rounded-full bg-[var(--mint)] p-5 text-[var(--primary)]">
              <MessageCircle size={30} aria-hidden="true" />
            </div>
            <h2 className="mt-4 text-xl font-semibold text-[var(--dark-green)]">{t("chatEmptyTitle")}</h2>
            <p className="mt-2 max-w-sm text-sm text-[var(--secondary-text)]">{t("chatEmptyBody")}</p>
            <div className="mt-6 flex flex-wrap justify-center gap-2">
              {STARTERS.map((key) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => chat.send(t(key))}
                  disabled={busy}
                  className="min-h-11 rounded-full border border-[var(--outline)] px-4 py-2 text-sm text-slate-600 hover:bg-[var(--mint)]"
                >
                  {t(key)}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((m, i) => (
              <ChatMessage key={i} message={m} actions={cardActions} onListen={chat.say} />
            ))}
            {busy && <p className="text-sm text-[var(--secondary-text)]">{t("chatThinking")}</p>}
            <div ref={bottomRef} />
          </div>
        )}
      </div>
      <MicStatus micState={micState} recordedSeconds={recordedSeconds} />
      {speaking && (
        <button
          type="button"
          onClick={chat.quiet}
          className="mx-auto mt-3 flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] bg-white px-4 text-sm font-semibold text-[var(--primary)]"
        >
          <VolumeX size={16} aria-hidden="true" /> {t("stopSpeaking")}
        </button>
      )}
      <ChatComposer chat={chat} />
      <p className="mt-2 text-center text-xs text-[var(--secondary-text)]">{t(statusKey(voiceStatus))}</p>
    </div>
  );
}
