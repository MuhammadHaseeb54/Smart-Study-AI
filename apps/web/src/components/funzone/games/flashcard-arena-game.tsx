"use client";

import { motion } from "framer-motion";
import {
  Bookmark,
  ChevronLeft,
  ChevronRight,
  Layers,
  Shuffle,
  Sparkles,
} from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface ArenaCard {
  id: string;
  question: string;
  answer: string;
  explanation?: string | null;
  source_reference?: string | null;
  source_page?: number | null;
  is_favorite: boolean;
  mastery_status: string;
}

interface FlashcardArenaGameProps {
  session: FunZoneSessionState;
  onSubmitEvent: (
    eventType: "flashcard_review" | "flashcard_favorite",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

export function FlashcardArenaGame({
  session,
  onSubmitEvent,
  onAllComplete,
}: FlashcardArenaGameProps) {
  const isUrdu = session.content_language === "urdu";
  const initialCards: ArenaCard[] = session.game_state.cards ?? [];
  const reviewedIds: string[] = session.progress_state.reviewed_ids ?? [];
  const favorites: string[] = session.progress_state.favorites ?? [];
  const deckTitle: string = session.game_state.deck_title ?? session.title;

  const [cards, setCards] = useState<ArenaCard[]>(initialCards);
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [saving, setSaving] = useState(false);

  const card = cards[index];
  if (!card) return null;

  const isFav = favorites.includes(card.id);
  const isReviewed = reviewedIds.includes(card.id);

  const handleShuffle = () => {
    const copy = [...cards];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    setCards(copy);
    setIndex(0);
    setFlipped(false);
  };

  const handleToggleFav = async () => {
    await onSubmitEvent(
      "flashcard_favorite",
      { card_id: card.id, is_favorite: !isFav },
      `fav_${card.id}_${Date.now()}`
    );
  };

  const handleRate = async (rating: "again" | "difficult" | "good" | "easy") => {
    if (saving) return;
    setSaving(true);
    await onSubmitEvent(
      "flashcard_review",
      { card_id: card.id, rating },
      `fc_${card.id}_${Date.now()}`
    );
    setSaving(false);
    setFlipped(false);
    if (index < cards.length - 1) {
      setIndex((i) => i + 1);
    } else {
      onAllComplete();
    }
  };

  return (
    <div
      dir={isUrdu ? "rtl" : "ltr"}
      className={`mx-auto max-w-3xl space-y-4 ${isUrdu ? "urdu-text" : ""}`}
    >
      {/* EXACT TEMPLATE IMAGE 7 VIRTUAL FLASHCARD TABLE */}
      <div className="rounded-[30px] border-2 border-[#D4E2FF] bg-gradient-to-b from-[#EAF1FF] to-[#E5EEFF] p-5 shadow-lg sm:p-7">
        {/* Top Row: Subject Pill (left) + Card X of Y & Bookmark/Shuffle (right) */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-[#D8E5FF] px-3.5 py-1 text-xs font-extrabold text-[#2547C7]">
              {deckTitle.split(" ")[0] || "Syllabus"}
            </span>
            {isReviewed ? (
              <span className="rounded-full bg-[#E3F5E8] px-3 py-1 text-[11px] font-extrabold text-[#266B3B]">
                ✓ {isUrdu ? "مکمل" : "Reviewed"}
              </span>
            ) : null}
          </div>

          <div className="flex items-center gap-2">
            <span dir="ltr" className="text-xs font-extrabold text-[#2547C7]">
              Card {index + 1} of {cards.length}
            </span>
            <button
              type="button"
              onClick={() => void handleToggleFav()}
              aria-label="Bookmark card"
              className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-white text-[#353535] shadow-2xs transition hover:scale-105"
            >
              <Bookmark className={`h-4 w-4 ${isFav ? "fill-[#E65B45] text-[#E65B45]" : ""}`} />
            </button>
            <button
              type="button"
              onClick={handleShuffle}
              aria-label="Shuffle deck"
              className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-white text-[#2547C7] shadow-2xs transition hover:scale-105"
            >
              <Shuffle className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Centered Bold Prompt & Instruction */}
        <div className="mt-5 text-center">
          <h2 dir="auto" className="font-heading text-xl font-black text-[#1E3A8A] sm:text-2xl">
            {card.question}
          </h2>
          <p className="mt-1 text-xs font-semibold text-[#64748B]">
            {flipped
              ? isUrdu
                ? "جواب نیچے ہے — دوبارہ پلٹنے کے لیے ٹیپ کریں"
                : "Answer revealed — tap the card to flip back"
              : isUrdu
                ? "جواب دیکھنے کے لیے کارڈ پر ٹیپ کریں"
                : "Tap to reveal the answer"}
          </p>
        </div>

        {/* Large Crisp White Inner Flip Card Panel (Exact Image 7 Style!) */}
        <motion.button
          key={`${card.id}-${flipped ? "ans" : "q"}`}
          initial={{ rotateX: 14, opacity: 0.75, scale: 0.98 }}
          animate={{ rotateX: 0, opacity: 1, scale: 1 }}
          transition={{ duration: 0.28 }}
          type="button"
          onClick={() => setFlipped((f) => !f)}
          className={`mt-5 flex min-h-[168px] w-full flex-col items-center justify-center rounded-[24px] border-2 px-6 py-7 text-center shadow-sm transition hover:shadow-md ${
            flipped
              ? "border-[#52C072] bg-white"
              : "border-white bg-white hover:border-[#93C5FD]"
          }`}
        >
          {flipped ? (
            <div className="space-y-2.5">
              <p
                dir="auto"
                className="font-heading text-lg font-black leading-relaxed text-[#1F1D36] sm:text-xl"
              >
                {card.answer}
              </p>
              {card.explanation ? (
                <p
                  dir="auto"
                  className="mx-auto max-w-lg rounded-2xl bg-[#FFF8DF] px-4 py-2 text-xs font-bold text-[#7A5400]"
                >
                  <Sparkles className="mr-1 inline h-3.5 w-3.5 text-[#E65B45]" />
                  {card.explanation}
                </p>
              ) : null}
              {card.source_reference ? (
                <p className="text-[11px] font-bold text-[#64748B]">
                  {card.source_reference}
                  {card.source_page ? ` · p.${card.source_page}` : ""}
                </p>
              ) : null}
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 text-[#2547C7]">
              <Layers className="h-8 w-8" />
              <span className="font-heading text-base font-black">
                {isUrdu ? "کارڈ پلٹیں (Flip Card)" : "Flip Card"}
              </span>
            </div>
          )}
        </motion.button>

        {/* Bottom Split Action Bar: Peach "Practice Again" + Mint "I Know It!" (Exact Image 7!) */}
        <div className="mt-4 grid grid-cols-2 gap-3">
          <motion.button
            whileHover={{ y: -2 }}
            whileTap={{ scale: 0.97 }}
            type="button"
            disabled={saving}
            onClick={() => void handleRate("difficult")}
            className="rounded-2xl border border-[#FAD1C6] bg-[#FFE7DF] py-3.5 text-center text-sm font-black text-[#A83824] shadow-2xs transition hover:bg-[#FFD6C9]"
          >
            {isUrdu ? "دوبارہ مشق کریں (Practice Again)" : "Practice Again"}
          </motion.button>

          <motion.button
            whileHover={{ y: -2 }}
            whileTap={{ scale: 0.97 }}
            type="button"
            disabled={saving}
            onClick={() => void handleRate("good")}
            className="rounded-2xl border border-[#BCE3C8] bg-[#E3F5E8] py-3.5 text-center text-sm font-black text-[#246A41] shadow-2xs transition hover:bg-[#D1EEDA]"
          >
            {isUrdu ? "مجھے یاد ہے! (I Know It!)" : "I Know It!"}
          </motion.button>
        </div>

        {/* Fine-Grained Spaced Repetition Pills + Prev/Next */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#D4E2FF] pt-3">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={index === 0}
            onClick={() => {
              setIndex((i) => Math.max(0, i - 1));
              setFlipped(false);
            }}
            className="rounded-xl bg-white font-extrabold"
          >
            <ChevronLeft className={`h-4 w-4 ${isUrdu ? "rotate-180" : ""}`} />
            {isUrdu ? "پچھلا" : "Prev"}
          </Button>

          {flipped ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleRate("again")}
                className="rounded-full bg-white px-3 py-1 text-[11px] font-black text-[#B83B26] ring-1 ring-[#FAD1C6] hover:bg-[#FFE7DF]"
              >
                Again
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => void handleRate("easy")}
                className="rounded-full bg-white px-3 py-1 text-[11px] font-black text-[#266B3B] ring-1 ring-[#BCE3C8] hover:bg-[#E3F5E8]"
              >
                Easy ★
              </button>
            </div>
          ) : null}

          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={index >= cards.length - 1}
            onClick={() => {
              setIndex((i) => Math.min(cards.length - 1, i + 1));
              setFlipped(false);
            }}
            className="rounded-xl bg-white font-extrabold"
          >
            {isUrdu ? "اگلا" : "Next"}
            <ChevronRight className={`h-4 w-4 ${isUrdu ? "rotate-180" : ""}`} />
          </Button>
        </div>
      </div>
    </div>
  );
}
