"use client";

export interface SpeakOptions {
  language?: "english" | "roman_urdu" | "urdu";
  rate?: number;
  pitch?: number;
  onStart?: () => void;
  onEnd?: () => void;
}

export function isSpeechSynthesisSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function cleanTextForSpeech(markdown: string): string {
  return markdown
    .replace(/```[\s\S]*?```/g, " code example ")
    .replace(/\[Source\s*\d+\]/gi, "")
    .replace(/[#*_`~>|]/g, " ")
    .replace(/\$(.*?)\$/g, " $1 ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 900);
}

export function stopSpeaking(): void {
  if (!isSpeechSynthesisSupported()) return;
  try {
    window.speechSynthesis.cancel();
  } catch {
    // Ignore speech synthesis cancellation errors in headless environments
  }
}

export function speakText(text: string, options: SpeakOptions = {}): boolean {
  if (!isSpeechSynthesisSupported()) return false;
  const cleaned = cleanTextForSpeech(text);
  if (!cleaned) return false;

  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(cleaned);
    utterance.rate = options.rate ?? 1.02;
    utterance.pitch = options.pitch ?? 1.08;
    utterance.lang =
      options.language === "urdu" ? "ur-PK" : "en-US";

    const voices = window.speechSynthesis.getVoices();
    if (voices.length > 0) {
      const preferred =
        options.language === "urdu"
          ? voices.find((v) => v.lang.toLowerCase().startsWith("ur")) ??
            voices.find((v) => v.lang.toLowerCase().startsWith("hi")) ??
            voices[0]
          : voices.find(
              (v) =>
                v.lang.toLowerCase().startsWith("en") &&
                /natural|google|aria|zira|samantha|jenny/i.test(v.name)
            ) ?? voices.find((v) => v.lang.toLowerCase().startsWith("en"));
      if (preferred) {
        utterance.voice = preferred;
      }
    }

    utterance.onstart = () => options.onStart?.();
    utterance.onend = () => options.onEnd?.();
    utterance.onerror = () => options.onEnd?.();

    window.speechSynthesis.speak(utterance);
    return true;
  } catch {
    options.onEnd?.();
    return false;
  }
}

const WELCOME_FLAG_KEY = "smartstudy_welcome_spoken_for";

export function markPendingWelcomeVoice(userName: string): void {
  if (typeof window === "undefined") return;
  try {
    sessionStorage.setItem("smartstudy_pending_welcome_name", userName);
    sessionStorage.removeItem(WELCOME_FLAG_KEY);
  } catch {
    // ignore storage errors
  }
}

export function triggerWelcomeVoice(fullName: string, force = false): boolean {
  if (typeof window === "undefined" || !fullName.trim()) return false;
  const firstName = fullName.trim().split(/\s+/)[0];
  try {
    const alreadySpoken = sessionStorage.getItem(WELCOME_FLAG_KEY);
    if (!force && alreadySpoken === fullName) {
      return false;
    }
    sessionStorage.setItem(WELCOME_FLAG_KEY, fullName);
    sessionStorage.removeItem("smartstudy_pending_welcome_name");
  } catch {
    // ignore storage errors
  }
  return speakText(
    `Assalam-o-Alaikum, ${firstName}! I am Zuno, your SmartStudy AI learning companion. What are we learning today?`,
    { language: "english", rate: 1.0, pitch: 1.08 }
  );
}

interface BrowserSpeechRecognitionEvent {
  results: ArrayLike<{
    0: { transcript: string };
    isFinal?: boolean;
  }>;
}

interface BrowserSpeechRecognition {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((e: BrowserSpeechRecognitionEvent) => void) | null;
  onerror: ((e: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export function isSpeechRecognitionSupported(): boolean {
  if (typeof window === "undefined") return false;
  const w = window as unknown as Record<string, unknown>;
  return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
}

export function startVoiceInput(params: {
  language?: "english" | "roman_urdu" | "urdu";
  onTranscript: (text: string) => void;
  onEnd?: () => void;
  onError?: (msg: string) => void;
}): (() => void) | null {
  if (!isSpeechRecognitionSupported()) {
    params.onError?.("Voice input is supported in Chrome and Edge browsers.");
    return null;
  }
  const w = window as unknown as Record<string, new () => BrowserSpeechRecognition>;
  const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
  try {
    const recognition = new Ctor();
    recognition.lang = params.language === "urdu" ? "ur-PK" : "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript?.trim();
      if (transcript) {
        params.onTranscript(transcript);
      }
    };
    recognition.onerror = (event) => {
      params.onError?.(
        event.error === "not-allowed"
          ? "Microphone permission was blocked. Please allow mic access."
          : "Could not hear clearly. Please try speaking again."
      );
      params.onEnd?.();
    };
    recognition.onend = () => params.onEnd?.();
    recognition.start();
    return () => {
      try {
        recognition.stop();
      } catch {
        // ignore
      }
    };
  } catch {
    params.onError?.("Could not start microphone.");
    params.onEnd?.();
    return null;
  }
}
