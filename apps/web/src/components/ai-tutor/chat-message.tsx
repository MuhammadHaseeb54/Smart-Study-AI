"use client";

import type { AiFeedbackType, AiMessageItem } from "@smartstudy/shared-types";
import {
  BookCheck,
  Check,
  Copy,
  HelpCircle,
  Lightbulb,
  Sparkles,
  Square,
  User,
  Volume2,
} from "lucide-react";
import { useState } from "react";

import {
  ChibiBuddyAvatar,
  type ChibiExpression,
  getExpressionMeta,
} from "@/components/ai-tutor/chibi-ai-buddy";
import { MarkdownRenderer } from "@/components/ai-tutor/markdown-renderer";
import { MessageFeedback } from "@/components/ai-tutor/message-feedback";
import { SourceCitationList } from "@/components/ai-tutor/source-citation";
import { Badge } from "@/components/ui/badge";
import { speakText, stopSpeaking } from "@/lib/voice";

interface ChatMessageProps {
  message: AiMessageItem;
  onSelectFollowUp: (question: string) => void;
  onSubmitFeedback: (
    messageId: string,
    feedbackType: AiFeedbackType,
    comment?: string
  ) => Promise<void>;
  onSpeakingChange?: (speaking: boolean) => void;
}

function detectAnswerExpression(message: AiMessageItem): ChibiExpression {
  const txt = message.content.toLowerCase();
  if (
    message.tutor_mode === "numerical" ||
    /formula|quadratic|discriminant|equation|solve|x\s*=|ohm|f\s*=\s*ma/.test(txt)
  ) {
    return "genius";
  }
  if (
    message.tutor_mode === "chapter_summary" ||
    message.tutor_mode === "key_terms" ||
    /summary|mukhtasar|checklist|key terms/.test(txt)
  ) {
    return "checklist";
  }
  if (/joke|lateefa|riddle|paheli|haha|assalam|welcome|buddy/.test(txt)) {
    return "laughing";
  }
  if (/biology|photosynthesis|dna|cell|physics|chemistry|acid|atom|wave|homeostasis/.test(txt)) {
    return "mindblown";
  }
  return "happy";
}

const CARD_STYLE_BY_EXPRESSION: Record<ChibiExpression, string> = {
  curious: "border-brand-blue/25 bg-white",
  happy: "border-brand-cream-dark bg-white",
  genius: "border-brand-yellow bg-brand-yellow-soft/20",
  checklist: "border-brand-green/35 bg-brand-green-soft/20",
  mindblown: "border-brand-blue/25 bg-brand-blue-soft/20",
  laughing: "border-brand-coral/30 bg-brand-coral-soft/20",
  speaking: "border-brand-blue bg-brand-blue-soft/30",
};

export function ChatMessage({
  message,
  onSelectFollowUp,
  onSubmitFeedback,
  onSpeakingChange,
}: ChatMessageProps) {
  const [speakingThis, setSpeakingThis] = useState(false);
  const [voiceSpeed, setVoiceSpeed] = useState<number>(1.0);
  const [copied, setCopied] = useState(false);
  const [reaction, setReaction] = useState<{
    emoji: string;
    label: string;
    overrideExp: ChibiExpression;
  } | null>(null);

  const isUser = message.role === "user";
  const isUrdu = message.response_language === "urdu";

  // Every User Question shows the Curious Chibi Baby reacting next to the colorful bubble!
  if (isUser) {
    return (
      <div className="flex items-end justify-end gap-2.5">
        <div className="max-w-[80%] rounded-3xl rounded-br-md bg-brand-blue px-5 py-3.5 text-white shadow-sm">
          <div className="mb-1 flex items-center justify-end gap-1.5 text-[11px] font-semibold text-white/85">
            <span>You asked</span>
            <User className="h-3.5 w-3.5" />
          </div>
          <p
            dir={isUrdu ? "rtl" : "ltr"}
            className={`whitespace-pre-wrap text-sm font-semibold leading-relaxed ${isUrdu ? "urdu-text text-right" : ""}`}
          >
            {message.content}
          </p>
        </div>
        <div className="hidden flex-col items-center gap-0.5 sm:flex" title="Zuno is listening to your question!">
          <ChibiBuddyAvatar size="sm" expression="curious" />
          <span className="rounded-full bg-sky-100 px-1.5 py-0.5 text-[9px] font-extrabold text-sky-700">
            Hmm?
          </span>
        </div>
      </div>
    );
  }

  const isGrounded = message.grounding_status === "textbook_grounded";
  const baseExpression = detectAnswerExpression(message);
  const activeExpression: ChibiExpression = speakingThis
    ? "speaking"
    : reaction?.overrideExp ?? baseExpression;
  const expMeta = getExpressionMeta(activeExpression);
  const cardSurface = CARD_STYLE_BY_EXPRESSION[activeExpression];

  const handleCopy = () => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      void navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <div className="flex items-start justify-start gap-2.5">
      <div
        className={`w-full max-w-[94%] rounded-3xl rounded-bl-md border-2 p-4 shadow-sm transition-colors sm:p-5 ${cardSurface}`}
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <ChibiBuddyAvatar size="md" expression={activeExpression} />
            <div>
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs font-extrabold text-brand-ink">
                  Zuno · Your Personal AI Learning Companion
                </span>
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${expMeta.tagBg}`}>
                  {expMeta.tag}
                </span>
              </div>
              <p className="mt-0.5 text-[10px] font-semibold text-slate-500">
                Mode: {message.tutor_mode.replace("_", " ")} •{" "}
                {reaction ? `You reacted: ${reaction.emoji} ${reaction.label}` : "Tap Listen or react below!"}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setVoiceSpeed((s) => (s === 1.0 ? 1.2 : s === 1.2 ? 0.85 : 1.0))}
              title="Toggle voice reading speed"
              className="rounded-full border border-indigo-200 bg-white px-2 py-1 text-[10px] font-extrabold text-indigo-700 hover:bg-indigo-50"
            >
              {voiceSpeed}x
            </button>
            <button
              type="button"
              onClick={() => {
                if (speakingThis) {
                  stopSpeaking();
                  setSpeakingThis(false);
                  onSpeakingChange?.(false);
                } else {
                  speakText(message.content, {
                    language: message.response_language,
                    rate: voiceSpeed,
                    onStart: () => {
                      setSpeakingThis(true);
                      onSpeakingChange?.(true);
                    },
                    onEnd: () => {
                      setSpeakingThis(false);
                      onSpeakingChange?.(false);
                    },
                  });
                }
              }}
              aria-label={speakingThis ? "Stop reading aloud" : "Listen to answer"}
              className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-extrabold transition ${
                speakingThis
                  ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white shadow-sm"
                  : "bg-gradient-to-r from-indigo-500 to-purple-500 text-white shadow-sm hover:brightness-110"
              }`}
            >
              {speakingThis ? (
                <>
                  <Square className="h-3 w-3 fill-current" />
                  Stop
                </>
              ) : (
                <>
                  <Volume2 className="h-3 w-3" />
                  Listen
                </>
              )}
            </button>
            <button
              type="button"
              onClick={handleCopy}
              aria-label="Copy answer"
              className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-100"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
            {isGrounded ? (
              <Badge variant="green" className="px-2.5 py-0.5 text-[11px]">
                <BookCheck className="h-3 w-3" />
                Textbook Grounded
              </Badge>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-full bg-gradient-to-r from-fuchsia-100 to-amber-100 px-2.5 py-0.5 text-[11px] font-extrabold text-fuchsia-800 ring-1 ring-fuchsia-200">
                <Sparkles className="h-3 w-3 text-fuchsia-600" />
                Smart AI Answer
              </span>
            )}
          </div>
        </div>

        <MarkdownRenderer content={message.content} isRtl={isUrdu} />

        <SourceCitationList sources={message.sources} />

        {/* Fun Baby Reaction & Instant Study Booster Strip on EVERY Answer */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-white/80 px-3 py-2 ring-1 ring-purple-100">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] font-extrabold uppercase tracking-wide text-slate-400">
              React:
            </span>
            {[
              { emoji: "🤩", label: "Loved it!", overrideExp: "happy" as ChibiExpression },
              { emoji: "🤯", label: "Mind Blown!", overrideExp: "mindblown" as ChibiExpression },
              { emoji: "😂", label: "Haha!", overrideExp: "laughing" as ChibiExpression },
            ].map((r) => (
              <button
                key={r.label}
                type="button"
                onClick={() => setReaction(r)}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                  reaction?.label === r.label
                    ? "bg-gradient-to-r from-pink-500 to-amber-400 text-white shadow-sm"
                    : "bg-slate-100 text-slate-700 hover:bg-pink-50 hover:text-pink-700"
                }`}
              >
                <span>{r.emoji}</span>
                <span>{r.label}</span>
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() =>
                onSelectFollowUp("Explain that even more simply with an everyday example!")
              }
              className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-[11px] font-extrabold text-amber-900 transition hover:bg-amber-200"
            >
              <Lightbulb className="h-3 w-3" />
              Simpler
            </button>
            <button
              type="button"
              onClick={() =>
                onSelectFollowUp("Give me 2 quick practice questions on this topic!")
              }
              className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-extrabold text-emerald-900 transition hover:bg-emerald-200"
            >
              <HelpCircle className="h-3 w-3" />
              Quiz Me
            </button>
          </div>
        </div>

        {message.follow_up_suggestions.length > 0 ? (
          <div className="mt-3 space-y-2 border-t border-purple-100 pt-3">
            <p className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider text-purple-600">
              <Sparkles className="h-3.5 w-3.5 text-pink-500" />
              Suggested Follow-Ups
            </p>
            <div className="flex flex-wrap gap-2">
              {message.follow_up_suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => onSelectFollowUp(suggestion)}
                  className="rounded-xl border border-purple-200 bg-white px-3 py-1.5 text-xs font-bold text-indigo-700 shadow-sm transition-all hover:bg-gradient-to-r hover:from-indigo-500 hover:to-purple-500 hover:text-white"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        <MessageFeedback
          messageId={message.id}
          existingFeedback={message.student_feedback}
          onSubmit={onSubmitFeedback}
        />
      </div>
    </div>
  );
}
