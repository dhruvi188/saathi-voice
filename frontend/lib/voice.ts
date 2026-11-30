import { synthesizeSpeech } from "@/lib/api";
import { languageInfo } from "@/lib/languages";
import type { Language } from "@/lib/types";

export type Recorder = { stop: () => Promise<Blob> };

export const MAX_RECORDING_SECONDS = 28;
export const MAX_SERVER_SPEECH_CHARS = 1500;

const SAMPLE_RATE = 16000;

let playback: { audio: HTMLAudioElement | null; url: string | null; controller: AbortController } | null = null;

export function recordingSupported(): boolean {
  return Boolean(navigator.mediaDevices?.getUserMedia) && typeof MediaRecorder !== "undefined";
}

export async function startRecording(): Promise<Recorder> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  const recorder = new MediaRecorder(stream);
  const chunks: Blob[] = [];
  recorder.ondataavailable = (event) => chunks.push(event.data);
  recorder.start();
  return {
    stop: () => new Promise((resolve) => {
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        resolve(new Blob(chunks, { type: recorder.mimeType }));
      };
      recorder.stop();
    }),
  };
}

export async function toWav16k(recording: Blob): Promise<Blob> {
  const context = new AudioContext();
  const decoded = await context.decodeAudioData(await recording.arrayBuffer());
  await context.close();
  const offline = new OfflineAudioContext(1, Math.ceil(decoded.duration * SAMPLE_RATE), SAMPLE_RATE);
  const source = offline.createBufferSource();
  source.buffer = decoded;
  source.connect(offline.destination);
  source.start();
  const samples = (await offline.startRendering()).getChannelData(0);

  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const writeText = (offset: number, text: string) => [...text].forEach((c, i) => view.setUint8(offset + i, c.charCodeAt(0)));
  writeText(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeText(8, "WAVE");
  writeText(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, SAMPLE_RATE, true);
  view.setUint32(28, SAMPLE_RATE * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeText(36, "data");
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, sample)) * 0x7fff, true));
  return new Blob([view.buffer], { type: "audio/wav" });
}

export function speak(text: string, language: Language, onEnd: () => void): boolean {
  const synth = window.speechSynthesis;
  if (!synth) return false;
  synth.cancel();
  const lang = languageInfo(language).locale;
  const voices = synth.getVoices();
  const voice = voices.find((v) => v.lang.replace("_", "-") === lang) || voices.find((v) => v.lang.startsWith(language));
  if (!voice && language !== "en") return false;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang;
  if (voice) utterance.voice = voice;
  utterance.rate = 0.95;
  utterance.onend = onEnd;
  utterance.onerror = onEnd;
  synth.speak(utterance);
  return true;
}

function releasePlayback() {
  if (!playback) return;
  playback.controller.abort();
  if (playback.audio) {
    playback.audio.onended = null;
    playback.audio.onerror = null;
    playback.audio.pause();
  }
  if (playback.url) URL.revokeObjectURL(playback.url);
  playback = null;
}

export async function playServerSpeech(text: string, language: Language, onEnd: () => void): Promise<boolean> {
  stopSpeaking();
  const current: NonNullable<typeof playback> = { audio: null, url: null, controller: new AbortController() };
  playback = current;
  try {
    const blob = await synthesizeSpeech(text, language, current.controller.signal);
    if (playback !== current) return false;
    current.url = URL.createObjectURL(blob);
    current.audio = new Audio(current.url);
    await current.audio.play();
    if (playback !== current) return false;
    const finish = () => {
      if (playback === current) releasePlayback();
      onEnd();
    };
    current.audio.onended = finish;
    current.audio.onerror = finish;
    return true;
  } catch (error) {
    if (playback !== current) return false;
    releasePlayback();
    throw error;
  }
}

export function stopSpeaking() {
  releasePlayback();
  if (typeof window !== "undefined") window.speechSynthesis?.cancel();
}
