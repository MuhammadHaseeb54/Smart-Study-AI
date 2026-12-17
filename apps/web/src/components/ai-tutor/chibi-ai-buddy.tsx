"use client";

import { motion } from "framer-motion";
import {
  CheckSquare,
  Headphones,
  PartyPopper,
  Ruler,
  Smile,
  Timer,
  Volume2,
  VolumeX,
} from "lucide-react";
import { useEffect, useState } from "react";

export type BuddyActivity =
  | "stopwatch"
  | "lofi"
  | "checklist"
  | "geometry"
  | "thinking"
  | "speaking"
  | "dancing";

export type ChibiExpression =
  | "curious"
  | "happy"
  | "genius"
  | "checklist"
  | "mindblown"
  | "laughing"
  | "speaking";

const EXPRESSION_META: Record<
  ChibiExpression,
  { ring: string; tag: string; tagBg: string; img: string; badgeEmoji: string }
> = {
  curious: {
    ring: "from-[#5B44C6] to-[#8B5CF6]",
    tag: "🤔 Curious Zuno",
    tagBg: "bg-[#EEEBFF] text-[#5B44C6]",
    img: "/images/zuno/zuno-reading.jpg",
    badgeEmoji: "🤔",
  },
  happy: {
    ring: "from-[#5B44C6] to-[#52C072]",
    tag: "👋 Happy Zuno",
    tagBg: "bg-[#EEEBFF] text-[#5B44C6]",
    img: "/images/zuno/zuno-waving.jpg",
    badgeEmoji: "😊",
  },
  genius: {
    ring: "from-[#5B44C6] to-[#FBB03B]",
    tag: "📐 Math Genius Zuno",
    tagBg: "bg-[#FFF6EA] text-[#C97A10]",
    img: "/images/zuno/zuno-glasses.jpg",
    badgeEmoji: "📐",
  },
  checklist: {
    ring: "from-[#52C072] to-[#5B44C6]",
    tag: "✅ Summary Pro Zuno",
    tagBg: "bg-[#EBF9EF] text-[#389A56]",
    img: "/images/zuno/zuno-grad.jpg",
    badgeEmoji: "✅",
  },
  mindblown: {
    ring: "from-[#5B44C6] to-[#E255EA]",
    tag: "💡 Science Spark Zuno",
    tagBg: "bg-[#EBF9EF] text-[#389A56]",
    img: "/images/zuno/zuno-glasses.jpg",
    badgeEmoji: "💡",
  },
  laughing: {
    ring: "from-[#E255EA] to-[#FBB03B]",
    tag: "🎉 Playful Zuno",
    tagBg: "bg-[#FCEBFF] text-[#C438CC]",
    img: "/images/zuno/zuno-kawaii.jpg",
    badgeEmoji: "😄",
  },
  speaking: {
    ring: "from-[#5B44C6] to-[#52C072]",
    tag: "🔊 Zuno Speaking",
    tagBg: "bg-[#EEEBFF] text-[#5B44C6]",
    img: "/images/zuno/zuno-waving.jpg",
    badgeEmoji: "🔊",
  },
};

export function getExpressionMeta(expression: ChibiExpression) {
  return EXPRESSION_META[expression];
}

const GESTURE_ANIMATIONS: Record<
  ChibiExpression,
  {
    animate: {
      y?: number[];
      x?: number[];
      rotate?: number[];
      scale?: number[];
    };
    duration: number;
    floatingIcon: string;
  }
> = {
  curious: {
    animate: { rotate: [0, -11, 8, -5, 0], x: [0, -3, 2, 0] },
    duration: 2.4,
    floatingIcon: "❓",
  },
  happy: {
    animate: { y: [0, -8, 0, -4, 0], scale: [1, 1.07, 1, 1.03, 1] },
    duration: 1.8,
    floatingIcon: "✨",
  },
  genius: {
    animate: { rotate: [-6, 6, -4, 4, 0], y: [0, -3, 0] },
    duration: 2.2,
    floatingIcon: "💡",
  },
  checklist: {
    animate: { y: [0, -5, 0, -5, 0], scale: [1, 1.05, 0.97, 1.05, 1] },
    duration: 1.9,
    floatingIcon: "✓",
  },
  mindblown: {
    animate: { scale: [1, 1.13, 0.95, 1.08, 1], rotate: [0, -8, 8, -4, 0] },
    duration: 1.5,
    floatingIcon: "⚡",
  },
  laughing: {
    animate: { y: [0, -10, 0, -6, 0], rotate: [-9, 9, -7, 7, 0] },
    duration: 1.1,
    floatingIcon: "♪",
  },
  speaking: {
    animate: { scale: [1, 1.08, 0.97, 1.06, 1], y: [0, -4, 0] },
    duration: 0.9,
    floatingIcon: "🔊",
  },
};

const TAP_REACTIONS = [
  "High five! 🙌",
  "Big brain! 🧠",
  "Woohoo! 🎉",
  "Keep going! 💪",
  "Lofi vibe! 🎧",
];

export function ChibiBuddyAvatar({
  size = "sm",
  expression = "happy",
}: {
  size?: "sm" | "md" | "lg";
  expression?: ChibiExpression;
}) {
  const [bursting, setBursting] = useState(false);
  const [tapQuip, setTapQuip] = useState<string | null>(null);
  const dim =
    size === "lg" ? "h-20 w-20" : size === "md" ? "h-14 w-14" : "h-11 w-11";
  const meta = EXPRESSION_META[expression];
  const gesture = GESTURE_ANIMATIONS[expression];

  const handleTapGesture = () => {
    setBursting(true);
    setTapQuip(TAP_REACTIONS[Math.floor(Math.random() * TAP_REACTIONS.length)]);
    setTimeout(() => setBursting(false), 650);
    setTimeout(() => setTapQuip(null), 1900);
  };

  return (
    <span className="relative inline-flex shrink-0 items-center">
      <motion.button
        type="button"
        onClick={handleTapGesture}
        title="Tap Zuno for a fun gesture!"
        animate={
          bursting
            ? { scale: [1, 1.25, 0.92, 1.1, 1], rotate: [0, -18, 18, -10, 0], y: [0, -14, 0] }
            : gesture.animate
        }
        transition={
          bursting
            ? { duration: 0.6, ease: "easeOut" }
            : { repeat: Infinity, duration: gesture.duration, ease: "easeInOut" }
        }
        className={`relative inline-flex ${dim} shrink-0 cursor-pointer items-center justify-center rounded-2xl bg-gradient-to-br ${meta.ring} p-0.5 shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-400`}
      >
        <span className="flex h-full w-full items-center justify-center overflow-hidden rounded-[14px] bg-[#FAF9F6]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={meta.img}
            alt={`Zuno AI ${expression}`}
            className="h-full w-full object-cover object-top"
          />
        </span>

        {/* Floating Animated Gesture Symbol on Top-Left */}
        <motion.span
          animate={{ y: [0, -5, 0], opacity: [0.85, 1, 0.85], scale: [0.9, 1.15, 0.9] }}
          transition={{ repeat: Infinity, duration: 1.4, ease: "easeInOut" }}
          className="pointer-events-none absolute -left-1.5 -top-1.5 flex h-5 w-5 items-center justify-center rounded-full bg-white text-[10px] font-extrabold text-indigo-600 shadow ring-1 ring-purple-200"
          aria-hidden="true"
        >
          {gesture.floatingIcon}
        </motion.span>

        {/* Bottom-Right Live Expression / Soundwave Badge */}
        {expression === "speaking" ? (
          <span
            className="pointer-events-none absolute -bottom-1 -right-1 flex h-5 items-end gap-0.5 rounded-full bg-cyan-600 px-1.5 py-1 shadow"
            aria-hidden="true"
          >
            {[0, 0.15, 0.3].map((delay) => (
              <motion.span
                key={delay}
                animate={{ height: ["4px", "10px", "4px"] }}
                transition={{ repeat: Infinity, duration: 0.55, delay }}
                className="w-0.5 rounded-full bg-white"
              />
            ))}
          </span>
        ) : (
          <span
            className="pointer-events-none absolute -bottom-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-white text-[11px] shadow ring-1 ring-slate-200"
            aria-hidden="true"
          >
            {meta.badgeEmoji}
          </span>
        )}
      </motion.button>

      {/* Playful Floating Tap Gesture Quip */}
      {tapQuip ? (
        <motion.span
          initial={{ opacity: 0, y: 6, scale: 0.85 }}
          animate={{ opacity: 1, y: -6, scale: 1 }}
          className="pointer-events-none absolute -top-7 left-1/2 z-20 -translate-x-1/2 whitespace-nowrap rounded-full bg-gradient-to-r from-pink-500 to-amber-400 px-2.5 py-0.5 text-[10px] font-extrabold text-white shadow-md"
        >
          {tapQuip}
        </motion.span>
      ) : null}
    </span>
  );
}

interface ChibiAiBuddyProps {
  isThinking: boolean;
  isSpeaking: boolean;
  isTyping?: boolean;
  justAnswered: boolean;
  autoVoice: boolean;
  onToggleAutoVoice: () => void;
  onQuickPrompt?: (prompt: string) => void;
}

const THINKING_QUIPS = [
  "Timer started! Grabbing my triangle ruler & brain cells! ⏱️📐",
  "Scanning formulas & cooking up a super easy answer! 🧠✨",
  "Checking off my smart study checklist for you! ✅",
  "Almost ready — making it crystal clear! 🚀",
];

const FUNNY_JOKES = [
  "Why was the math book sad? Too many problems! 😄",
  "Why did the biology student break up with physics? No chemistry! 🧪",
  "Stopwatch check ⏱️: 15 focused minutes now = A+ board marks later! 🌟",
  "Even Einstein started with Chapter 1 — you've got this! 🚀",
];

const ACTIVITY_THEMES: Record<
  BuddyActivity,
  { cardBg: string; border: string; badgeBg: string; badge: string; quip: string; img: string; emoji: string }
> = {
  stopwatch: {
    cardBg: "bg-[#EEEBFF]",
    border: "border-[#5B44C6]/25",
    badgeBg: "bg-[#5B44C6] text-white",
    badge: "Hey! I'm Zuno 👋",
    quip: "Hey! I'm Zuno 👋 What are we learning today?",
    img: "/images/zuno/zuno-grad.jpg",
    emoji: "👋",
  },
  lofi: {
    cardBg: "bg-[#FFF6EA]",
    border: "border-[#FBB03B]/50",
    badgeBg: "bg-[#C97A10] text-white",
    badge: "Study Reading Mode 📖",
    quip: "Opening our Punjab textbooks together — ask any concept!",
    img: "/images/zuno/zuno-reading.jpg",
    emoji: "📖",
  },
  checklist: {
    cardBg: "bg-[#EBF9EF]",
    border: "border-[#52C072]/40",
    badgeBg: "bg-[#389A56] text-white",
    badge: "Revision Checklist ✅",
    quip: "Let's check off your Class 9 & 10 chapters step by step!",
    img: "/images/zuno/zuno-grad.jpg",
    emoji: "✅",
  },
  geometry: {
    cardBg: "bg-[#FCEBFF]",
    border: "border-[#E255EA]/35",
    badgeBg: "bg-[#C438CC] text-white",
    badge: "Math & Science Glasses 📐",
    quip: "Smart glasses ON! Send me any equation, law, or numerical!",
    img: "/images/zuno/zuno-glasses.jpg",
    emoji: "📐",
  },
  thinking: {
    cardBg: "bg-[#EEEBFF]",
    border: "border-[#5B44C6]/35",
    badgeBg: "bg-[#5B44C6] text-white",
    badge: "Zuno is Thinking 🤔",
    quip: THINKING_QUIPS[0],
    img: "/images/zuno/zuno-reading.jpg",
    emoji: "💡",
  },
  speaking: {
    cardBg: "bg-[#EBF9EF]",
    border: "border-[#52C072]/45",
    badgeBg: "bg-[#389A56] text-white",
    badge: "Zuno Speaking 🔊",
    quip: "Listen closely — I'm reading the explanation aloud for you!",
    img: "/images/zuno/zuno-waving.jpg",
    emoji: "🔊",
  },
  dancing: {
    cardBg: "bg-[#FFF6EA]",
    border: "border-[#FBB03B]",
    badgeBg: "bg-[#E255EA] text-white",
    badge: "Great Job! 🎉",
    quip: "Great job! You understood this topic. Let's try a quick practice question!",
    img: "/images/zuno/zuno-kawaii.jpg",
    emoji: "🎉",
  },
};

export function ChibiAiBuddy({
  isThinking,
  isSpeaking,
  isTyping = false,
  justAnswered,
  autoVoice,
  onToggleAutoVoice,
  onQuickPrompt,
}: ChibiAiBuddyProps) {
  const [manualActivity, setManualActivity] = useState<BuddyActivity>("stopwatch");
  const [quipIdx, setQuipIdx] = useState(0);
  const [customBubble, setCustomBubble] = useState<string | null>(null);

  useEffect(() => {
    if (!isThinking) return;
    const timer = setInterval(() => {
      setQuipIdx((i) => (i + 1) % THINKING_QUIPS.length);
    }, 2400);
    return () => clearInterval(timer);
  }, [isThinking]);

  const activeMode: BuddyActivity = isSpeaking
    ? "speaking"
    : isThinking
      ? "thinking"
      : justAnswered
        ? "dancing"
        : isTyping
          ? "checklist"
          : manualActivity;

  const theme = ACTIVITY_THEMES[activeMode];
  const speechText =
    customBubble ??
    (activeMode === "thinking"
      ? THINKING_QUIPS[quipIdx]
      : isTyping && !isSpeaking && !justAnswered
        ? "Ooh, I see you typing! Ask me anything — I'm all ears! 👀✏️"
        : theme.quip);

  const handleSelectMode = (mode: BuddyActivity) => {
    setCustomBubble(null);
    setManualActivity(mode);
  };

  const handleFunnyJoke = () => {
    const joke = FUNNY_JOKES[Math.floor(Math.random() * FUNNY_JOKES.length)];
    setManualActivity("dancing");
    setCustomBubble(joke);
  };

  return (
    <div className="relative overflow-hidden rounded-3xl border border-brand-cream-dark bg-white p-3.5 shadow-card">
      {/* Clean Pastel EduPlay Backdrop Panel featuring Buddie AI Robot */}
      <div
        className={`relative flex flex-col items-center gap-4 rounded-2xl border ${theme.border} ${theme.cardBg} p-4 text-brand-ink sm:flex-row sm:justify-between`}
      >
        <div className="flex items-center gap-4">
          <motion.div
            key={activeMode}
            initial={{ scale: 0.94, opacity: 0.85 }}
            animate={
              activeMode === "dancing"
                ? { scale: 1, opacity: 1, y: [0, -8, 0, -4, 0], rotate: [0, -4, 4, 0] }
                : activeMode === "thinking"
                  ? { scale: [1, 1.03, 1], opacity: 1, rotate: [0, -2, 2, 0] }
                  : { scale: 1, opacity: 1, y: [0, -3, 0] }
            }
            transition={{
              repeat: Infinity,
              duration: activeMode === "dancing" ? 1.2 : 2.5,
              ease: "easeInOut",
            }}
            className="relative h-24 w-24 shrink-0 overflow-hidden rounded-2xl border-2 border-white bg-white shadow-sm"
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={theme.img}
              alt={`Zuno AI companion in ${activeMode} mode`}
              className="h-full w-full object-cover object-top"
            />
            <span
              className="absolute right-1 top-1 flex h-6 w-6 items-center justify-center rounded-full bg-white text-xs shadow"
              aria-hidden="true"
            >
              {theme.emoji}
            </span>
          </motion.div>

          {/* Speech Bubble + Activity Badge */}
          <div className="space-y-1.5">
            <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-0.5 text-[11px] font-extrabold tracking-wide ${theme.badgeBg}`}>
              {theme.badge}
            </span>
            <p className="max-w-md text-sm font-extrabold leading-snug text-brand-ink">
              &ldquo;{speechText}&rdquo;
            </p>
          </div>
        </div>

        {/* Auto-Voice Read Aloud Toggle */}
        <button
          type="button"
          onClick={onToggleAutoVoice}
          className={`inline-flex shrink-0 items-center gap-2 rounded-2xl border px-4 py-2.5 text-xs font-extrabold shadow-sm transition ${
            autoVoice
              ? "border-brand-blue bg-brand-blue text-white hover:bg-brand-blue-dark"
              : "border-brand-cream-dark bg-white text-brand-ink hover:border-brand-blue"
          }`}
        >
          {autoVoice ? (
            <>
              <Volume2 className="h-4 w-4" />
              Auto-Voice ON
            </>
          ) : (
            <>
              <VolumeX className="h-4 w-4 text-brand-muted" />
              Auto-Voice OFF
            </>
          )}
        </button>
      </div>

      {/* Interactive Fun Activity Switcher Bar */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => handleSelectMode("stopwatch")}
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
              activeMode === "stopwatch"
                ? "bg-brand-blue text-white shadow-sm"
                : "bg-brand-cream text-brand-ink hover:bg-brand-blue-soft hover:text-brand-blue"
            }`}
          >
            <Timer className="h-3.5 w-3.5" />
            Greeting
          </button>
          <button
            type="button"
            onClick={() => handleSelectMode("lofi")}
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
              activeMode === "lofi"
                ? "bg-brand-yellow text-brand-ink shadow-sm ring-1 ring-[#E5B84B]"
                : "bg-brand-cream text-brand-ink hover:bg-brand-yellow-soft"
            }`}
          >
            <Headphones className="h-3.5 w-3.5" />
            Study Mode
          </button>
          <button
            type="button"
            onClick={() => handleSelectMode("checklist")}
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
              activeMode === "checklist"
                ? "bg-brand-green-dark text-white shadow-sm"
                : "bg-brand-cream text-brand-ink hover:bg-brand-green-soft hover:text-brand-green-dark"
            }`}
          >
            <CheckSquare className="h-3.5 w-3.5" />
            Checklist
          </button>
          <button
            type="button"
            onClick={() => handleSelectMode("geometry")}
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
              activeMode === "geometry"
                ? "bg-brand-coral text-white shadow-sm"
                : "bg-brand-cream text-brand-ink hover:bg-brand-coral-soft hover:text-brand-coral-dark"
            }`}
          >
            <Ruler className="h-3.5 w-3.5" />
            Math Mode
          </button>
          <button
            type="button"
            onClick={() => handleSelectMode("dancing")}
            className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
              activeMode === "dancing"
                ? "bg-brand-blue text-white shadow-sm"
                : "bg-brand-cream text-brand-ink hover:bg-brand-blue-soft hover:text-brand-blue"
            }`}
          >
            <PartyPopper className="h-3.5 w-3.5" />
            Celebrate!
          </button>
          <button
            type="button"
            onClick={handleFunnyJoke}
            className="inline-flex items-center gap-1 rounded-full bg-brand-yellow-soft px-3 py-1 text-[11px] font-extrabold text-[#9E7408] transition hover:bg-brand-yellow"
          >
            <Smile className="h-3.5 w-3.5" />
            Fun Quip
          </button>
        </div>

        {onQuickPrompt ? (
          <button
            type="button"
            onClick={() => onQuickPrompt("Tell me a funny study riddle and motivate me!")}
            className="text-[11px] font-extrabold text-brand-blue hover:underline"
          >
            🎲 Ask Zuno a Riddle →
          </button>
        ) : null}
      </div>
    </div>
  );
}
