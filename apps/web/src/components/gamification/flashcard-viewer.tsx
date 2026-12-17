"use client";

import type { FlashcardItem, FlashcardRating } from "@smartstudy/shared-types";
import { BookOpen, RotateCw, Sparkles, Star } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export function FlashcardViewer({
  card,
  index,
  total,
  busy,
  onReview,
  onToggleFavorite,
}: {
  card: FlashcardItem;
  index: number;
  total: number;
  busy?: boolean;
  onReview: (rating: FlashcardRating) => void;
  onToggleFavorite: () => void;
}) {
  const [flipped, setFlipped] = useState(false);

  return (
    <Card className="overflow-hidden border-0 bg-[#1B3668] text-white shadow-soft">
      <CardContent className="space-y-5 p-6">
        {/* Checkpoint Dot Progress & Header (Template Image 2) */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-sky-400/20 px-3 py-1 text-xs font-extrabold text-sky-200 ring-1 ring-sky-300/30">
              Card {index + 1} of {total}
            </span>
            <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-bold capitalize text-white/90">
              {card.mastery_status}
            </span>
            {card.source_type === "ai_generated" ? (
              <span className="inline-flex items-center rounded-full bg-pink-500/20 px-3 py-1 text-xs font-bold text-pink-200">
                <Sparkles className="mr-1 h-3 w-3" />
                AI Generated
              </span>
            ) : null}
          </div>

          <button
            type="button"
            onClick={onToggleFavorite}
            aria-label={card.is_favorite ? "Remove favorite" : "Save favorite"}
            className={`inline-flex items-center gap-1 rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
              card.is_favorite
                ? "border-amber-400 bg-amber-400/20 text-amber-200"
                : "border-white/20 bg-white/10 text-white/80 hover:bg-white/20 hover:text-white"
            }`}
          >
            <Star className={`h-3.5 w-3.5 ${card.is_favorite ? "fill-amber-400 text-amber-400" : ""}`} />
            {card.is_favorite ? "Saved" : "Favorite"}
          </button>
        </div>

        {/* Crisp White Center Flip Card */}
        <button
          type="button"
          onClick={() => setFlipped((prev) => !prev)}
          className="w-full rounded-3xl bg-white px-6 py-12 text-center text-slate-900 shadow-lg transition-all hover:scale-[1.005]"
        >
          <span className="inline-flex rounded-full bg-blue-50 px-3 py-1 text-[11px] font-extrabold uppercase tracking-widest text-brand-blue">
            {flipped ? "A · Answer" : "Q · Question (Tap to Flip)"}
          </span>
          <p className="mt-4 text-lg font-extrabold leading-relaxed text-slate-900 sm:text-xl">
            {flipped ? card.answer : card.question}
          </p>
          {flipped && card.explanation ? (
            <p className="mx-auto mt-3 max-w-xl text-sm text-slate-500">{card.explanation}</p>
          ) : null}
          <span className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-4 py-1.5 text-xs font-bold text-brand-blue">
            <RotateCw className="h-3.5 w-3.5" />
            {flipped ? "Show Question" : "Flip Card to Reveal Answer"}
          </span>
        </button>

        {card.source_reference ? (
          <p className="flex items-center gap-1.5 text-xs text-blue-200">
            <BookOpen className="h-3.5 w-3.5" />
            Source: {card.source_reference}
          </p>
        ) : null}

        {/* Colorful Spaced-Repetition Rating Pills */}
        <div className="space-y-2.5">
          <p className="text-center text-xs font-bold uppercase tracking-wide text-blue-200/90">
            How well did you know this?
          </p>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <Button
              disabled={busy}
              onClick={() => {
                setFlipped(false);
                onReview("again");
              }}
              className="rounded-2xl bg-[#DB2777] font-extrabold text-white shadow-sm hover:bg-[#BE185D]"
            >
              Again (Soon)
            </Button>
            <Button
              disabled={busy}
              onClick={() => {
                setFlipped(false);
                onReview("difficult");
              }}
              className="rounded-2xl bg-[#F97316] font-extrabold text-white shadow-sm hover:bg-[#EA580C]"
            >
              Difficult (1d)
            </Button>
            <Button
              disabled={busy}
              onClick={() => {
                setFlipped(false);
                onReview("good");
              }}
              className="rounded-2xl bg-[#22C55E] font-extrabold text-white shadow-sm hover:bg-[#16A34A]"
            >
              Good (3d+)
            </Button>
            <Button
              disabled={busy}
              onClick={() => {
                setFlipped(false);
                onReview("easy");
              }}
              className="rounded-2xl bg-[#38BDF8] font-extrabold text-slate-950 shadow-sm hover:bg-[#0EA5E9] hover:text-white"
            >
              Easy (7d+)
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
