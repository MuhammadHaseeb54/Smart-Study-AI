"use client";

import type { AiFeedbackType, AiMessageFeedbackItem } from "@smartstudy/shared-types";
import { Check, MessageSquareWarning, ThumbsDown, ThumbsUp } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

const FEEDBACK_OPTIONS: Array<{ type: AiFeedbackType; label: string }> = [
  { type: "helpful", label: "Helpful" },
  { type: "not_helpful", label: "Not Helpful" },
  { type: "incorrect", label: "Incorrect Answer" },
  { type: "irrelevant", label: "Irrelevant Answer" },
  { type: "missing_explanation", label: "Missing Explanation" },
  { type: "missing_textbook_reference", label: "Missing Citation" },
];

interface MessageFeedbackProps {
  messageId: string;
  existingFeedback: AiMessageFeedbackItem | null;
  onSubmit: (
    messageId: string,
    feedbackType: AiFeedbackType,
    comment?: string
  ) => Promise<void>;
}

export function MessageFeedback({
  messageId,
  existingFeedback,
  onSubmit,
}: MessageFeedbackProps) {
  const [selected, setSelected] = useState<AiFeedbackType | null>(
    existingFeedback?.feedback_type ?? null
  );
  const [showMore, setShowMore] = useState(false);
  const [comment, setComment] = useState(existingFeedback?.optional_comment ?? "");
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(Boolean(existingFeedback));

  const submitType = async (type: AiFeedbackType, withComment?: string) => {
    setBusy(true);
    try {
      await onSubmit(messageId, type, withComment?.trim() || undefined);
      setSelected(type);
      setSaved(true);
      setShowMore(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mt-3 border-t border-brand-cream-dark/70 pt-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-bold text-brand-muted">Rate this answer:</span>
        <button
          type="button"
          disabled={busy}
          onClick={() => void submitType("helpful")}
          className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-bold transition-colors ${
            selected === "helpful"
              ? "bg-brand-green text-white"
              : "bg-brand-cream/70 text-brand-ink hover:bg-brand-green-soft"
          }`}
        >
          <ThumbsUp className="h-3 w-3" />
          Helpful
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => setShowMore((prev) => !prev)}
          className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-bold transition-colors ${
            selected && selected !== "helpful"
              ? "bg-brand-coral text-white"
              : "bg-brand-cream/70 text-brand-ink hover:bg-brand-coral-soft"
          }`}
        >
          <ThumbsDown className="h-3 w-3" />
          Report Issue
        </button>
        {saved ? (
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-brand-green-dark">
            <Check className="h-3 w-3" />
            Feedback saved
          </span>
        ) : null}
      </div>

      {showMore ? (
        <div className="mt-2.5 space-y-2 rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-3">
          <p className="flex items-center gap-1.5 text-xs font-bold text-brand-ink">
            <MessageSquareWarning className="h-3.5 w-3.5 text-brand-coral" />
            What could be improved?
          </p>
          <div className="flex flex-wrap gap-1.5">
            {FEEDBACK_OPTIONS.filter((o) => o.type !== "helpful").map((opt) => (
              <button
                key={opt.type}
                type="button"
                onClick={() => setSelected(opt.type)}
                className={`rounded-lg px-2.5 py-1 text-xs font-bold ${
                  selected === opt.type
                    ? "bg-brand-coral text-white"
                    : "border border-brand-cream-dark bg-white text-brand-ink"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
          <input
            type="text"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Optional comment (e.g. which textbook detail was missing)..."
            className="w-full rounded-lg border border-brand-cream-dark bg-white px-3 py-1.5 text-xs text-brand-ink"
          />
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="coral"
              disabled={busy || !selected}
              onClick={() => selected && void submitType(selected, comment)}
            >
              Submit Feedback
            </Button>
            <Button size="sm" variant="outline" onClick={() => setShowMore(false)}>
              Cancel
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
