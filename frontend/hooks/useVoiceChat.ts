import { useEffect, useRef, useState } from "react";
import type { Notifier } from "@/hooks/useNotice";
import { createConversation, getConversation, getVoiceStatus, sendMessage, transcribe } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { languageName, t } from "@/lib/i18n";
import type { Language, Message, MicState, Tab, VoiceStatus } from "@/lib/types";
import {
  MAX_RECORDING_SECONDS,
  MAX_SERVER_SPEECH_CHARS,
  type Recorder,
  playServerSpeech,
  recordingSupported,
  speak,
  startRecording,
  stopSpeaking,
  toWav16k,
} from "@/lib/voice";

const AUTO_SEND_SECONDS = 3;

type Options = {
  language: Language;
  notifier: Notifier;
  setActiveTab: (tab: Tab) => void;
};

type SendOptions = { documentText?: string; speakReply?: boolean };

function prefersReducedMotion(): boolean {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

export function useVoiceChat({ language, notifier, setActiveTab }: Options) {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [micState, setMicState] = useState<MicState>("idle");
  const [recordedSeconds, setRecordedSeconds] = useState(0);
  const [autoSendIn, setAutoSendIn] = useState<number | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<VoiceStatus | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const recorderRef = useRef<Recorder | null>(null);
  const spokenDraftRef = useRef(false);
  const finishListeningRef = useRef<() => Promise<void>>(async () => {});

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth" });
  }, [messages]);

  useEffect(() => {
    window.speechSynthesis?.getVoices();
    getVoiceStatus()
      .then(setVoiceStatus)
      .catch((e) => notifier.error(e));
  }, []);

  useEffect(() => {
    if (micState !== "listening") return;
    const startedAt = Date.now();
    setRecordedSeconds(0);
    const timer = setInterval(() => {
      const seconds = Math.min(Math.floor((Date.now() - startedAt) / 1000), MAX_RECORDING_SECONDS);
      setRecordedSeconds(seconds);
      if (seconds >= MAX_RECORDING_SECONDS) finishListeningRef.current();
    }, 250);
    return () => clearInterval(timer);
  }, [micState]);

  useEffect(() => {
    if (autoSendIn === null) return;
    if (autoSendIn === 0) {
      setAutoSendIn(null);
      send(message, { speakReply: true });
      return;
    }
    const timer = setTimeout(() => setAutoSendIn(autoSendIn - 1), 1000);
    return () => clearTimeout(timer);
  }, [autoSendIn]);

  function cancelAutoSend() {
    if (autoSendIn === null) return;
    setAutoSendIn(null);
    setAnnouncement(t(language, "autoSendStopped"));
  }

  function quiet() {
    stopSpeaking();
    setSpeaking(false);
  }

  function speakInBrowser(text: string) {
    setSpeaking(true);
    if (speak(text, language, () => setSpeaking(false))) return;
    setSpeaking(false);
    notifier.info("noDeviceVoice", { language: languageName(language) });
  }

  async function say(text: string) {
    quiet();
    if (!voiceStatus?.tts || text.length > MAX_SERVER_SPEECH_CHARS) {
      speakInBrowser(text);
      return;
    }
    setSpeaking(true);
    try {
      await playServerSpeech(text, language, () => setSpeaking(false));
    } catch {
      speakInBrowser(text);
    }
  }

  async function toggleMic() {
    if (micState === "transcribing") return;
    if (micState === "listening") {
      await finishListening();
      return;
    }
    setAutoSendIn(null);
    quiet();
    notifier.clear();
    if (!recordingSupported()) {
      notifier.info("micUnsupported");
      return;
    }
    try {
      recorderRef.current = await startRecording();
      setMicState("listening");
      setAnnouncement(t(language, "listening", { language: languageName(language) }));
      setActiveTab("chat");
    } catch {
      notifier.info("micPermission");
    }
  }

  async function finishListening() {
    const recorder = recorderRef.current;
    recorderRef.current = null;
    if (!recorder) return;
    setMicState("transcribing");
    setAnnouncement(t(language, "transcribing"));
    try {
      const form = new FormData();
      form.append("audio", await toWav16k(await recorder.stop()), "speech.wav");
      form.append("language", language);
      if (conversationId) form.append("conversation_id", conversationId);
      const result = await transcribe(form);
      const text = result.text.trim();
      if (!text) {
        notifier.info("heardNothing");
        return;
      }
      setMessage(text);
      spokenDraftRef.current = true;
      setAutoSendIn(AUTO_SEND_SECONDS);
      setAnnouncement(`${text}. ${t(language, "autoSend", { seconds: AUTO_SEND_SECONDS })}`);
    } catch (e) {
      notifier.error(e, "recordingFailed");
    } finally {
      setMicState("idle");
    }
  }

  finishListeningRef.current = finishListening;

  async function send(text: string, { documentText, speakReply = false }: SendOptions = {}) {
    const userMessage = text.trim();
    if (!userMessage || busy) return;
    setAutoSendIn(null);
    const shouldSpeak = speakReply || spokenDraftRef.current;
    spokenDraftRef.current = false;
    setBusy(true);
    notifier.clear();
    setMessages((old) => [...old, { role: "user", content: userMessage, cards: [] }]);
    setMessage("");
    try {
      let id = conversationId;
      if (!id) {
        id = (await createConversation(language)).id;
        setConversationId(id);
      }
      const result = await sendMessage(id, { message: userMessage, language, document_text: documentText });
      setMessages((old) => [...old, { role: "assistant", content: result.reply, cards: result.cards }]);
      setAnnouncement(`${t(language, "saathi")}: ${result.reply}`);
      if (shouldSpeak) say(result.reply);
    } catch (e) {
      const content = errorMessage(e, language);
      setMessages((old) => [...old, { role: "assistant", content, cards: [] }]);
      setAnnouncement(content);
    } finally {
      setBusy(false);
    }
  }

  function submit() {
    send(message);
  }

  function ask(text: string) {
    setActiveTab("chat");
    send(text);
  }

  function explainDocument(extractedText: string) {
    if (!extractedText) return;
    setActiveTab("chat");
    send(t(language, "explainPrompt"), { documentText: extractedText, speakReply: true });
  }

  function reset() {
    quiet();
    setAutoSendIn(null);
    spokenDraftRef.current = false;
    setConversationId(null);
    setMessages([]);
    setMessage("");
  }

  function startNewChat() {
    reset();
    setActiveTab("chat");
    notifier.clear();
  }

  async function openConversation(id: string) {
    try {
      const detail = await getConversation(id);
      reset();
      setConversationId(detail.id);
      setMessages(detail.messages);
      setActiveTab("chat");
      notifier.clear();
    } catch (e) {
      notifier.error(e);
    }
  }

  return {
    message,
    setMessage,
    messages,
    conversationId,
    busy,
    micState,
    recordedSeconds,
    autoSendIn,
    speaking,
    voiceStatus,
    announcement,
    bottomRef,
    send,
    submit,
    ask,
    toggleMic,
    cancelAutoSend,
    say,
    quiet,
    explainDocument,
    startNewChat,
    openConversation,
    reset,
  };
}

export type VoiceChat = ReturnType<typeof useVoiceChat>;
