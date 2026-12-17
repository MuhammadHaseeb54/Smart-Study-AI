"use client";

import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, RotateCcw, Sparkles, XCircle } from "lucide-react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface PuzzleItem {
  id: string;
  puzzle_type: string;
  prompt: string;
  visual_tokens: string[];
  input_mode: "mcq" | "order";
  options: string[];
  items: string[];
  shuffled_order_indices: number[];
}

interface PuzzleMasterGameProps {
  session: FunZoneSessionState;
  onActivePuzzleChange?: (puzzleId: string) => void;
  onSubmitEvent: (
    eventType: "answer",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

export function PuzzleMasterGame({
  session,
  onActivePuzzleChange,
  onSubmitEvent,
  onAllComplete,
}: PuzzleMasterGameProps) {
  const isUrdu = session.content_language === "urdu";
  const puzzles: PuzzleItem[] = session.game_state.puzzles ?? [];
  const answeredIds: string[] = session.progress_state.answered_ids ?? [];

  const firstUnansweredIdx = Math.max(
    0,
    puzzles.findIndex((p) => !answeredIds.includes(p.id))
  );
  const [currentIdx, setCurrentIdx] = useState(
    answeredIds.length >= puzzles.length ? Math.max(0, puzzles.length - 1) : firstUnansweredIdx
  );
  const [selectedOrder, setSelectedOrder] = useState<number[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [lastFeedback, setLastFeedback] = useState<{
    puzzleId: string;
    correct: boolean;
    correctAnswer: string;
    explanation: string;
  } | null>(null);

  const currentPuzzle = puzzles[currentIdx];

  useEffect(() => {
    if (currentPuzzle && onActivePuzzleChange) {
      onActivePuzzleChange(currentPuzzle.id);
    }
    setSelectedOrder([]);
  }, [currentPuzzle, onActivePuzzleChange]);

  if (!currentPuzzle) return null;

  const alreadyAnswered = answeredIds.includes(currentPuzzle.id);
  const isLast = currentIdx >= puzzles.length - 1;

  const submitMcq = async (option: string) => {
    if (alreadyAnswered || submitting) return;
    setSubmitting(true);
    const res = await onSubmitEvent(
      "answer",
      { puzzle_id: currentPuzzle.id, answer: option },
      `pz_${currentPuzzle.id}`
    );
    setSubmitting(false);
    if (res) {
      setLastFeedback({
        puzzleId: currentPuzzle.id,
        correct: Boolean(res.is_correct),
        correctAnswer: String(res.feedback?.correct_answer ?? ""),
        explanation: String(res.feedback?.explanation ?? ""),
      });
    }
  };

  const submitOrder = async () => {
    if (alreadyAnswered || submitting) return;
    if (selectedOrder.length !== currentPuzzle.items.length) return;
    setSubmitting(true);
    const res = await onSubmitEvent(
      "answer",
      { puzzle_id: currentPuzzle.id, order_indices: selectedOrder },
      `pz_${currentPuzzle.id}`
    );
    setSubmitting(false);
    if (res) {
      setLastFeedback({
        puzzleId: currentPuzzle.id,
        correct: Boolean(res.is_correct),
        correctAnswer: String(res.feedback?.correct_answer ?? ""),
        explanation: String(res.feedback?.explanation ?? ""),
      });
    }
  };

  const handleNext = () => {
    if (isLast || answeredIds.length >= puzzles.length) {
      onAllComplete();
    } else {
      setCurrentIdx((i) => Math.min(puzzles.length - 1, i + 1));
    }
  };

  const shuffledIndices =
    currentPuzzle.shuffled_order_indices?.length === currentPuzzle.items?.length
      ? currentPuzzle.shuffled_order_indices
      : currentPuzzle.items.map((_, i) => i);

  // Coral-Teal Studio Room for Shape Arrangement (Template Image 2 center), Cosmic Puzzle Universe for sequences/logic (Template Image 2 left)!
  const isOrderMode = currentPuzzle.input_mode === "order";

  return (
    <motion.div
      key={currentPuzzle.id}
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.28 }}
      dir={isUrdu ? "rtl" : "ltr"}
      className={`relative overflow-hidden rounded-[30px] border-4 p-5 shadow-xl sm:p-7 ${
        isOrderMode
          ? "border-[#FCA5A5] bg-gradient-to-br from-[#FF7E79] via-[#FF8C82] to-[#FB7185] text-white"
          : "border-[#38BDF8]/40 bg-gradient-to-br from-[#070B1E] via-[#131B45] to-[#102A54] text-white"
      } ${isUrdu ? "urdu-text" : ""}`}
    >
      {/* Cosmic Nebula Glow + Shooting Star for Puzzle Universe */}
      {!isOrderMode ? (
        <>
          <div className="pointer-events-none absolute -right-12 -top-12 h-56 w-56 rounded-full bg-[#38BDF8]/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-16 left-8 h-52 w-52 rounded-full bg-[#818CF8]/25 blur-3xl" />
          <div
            className="pointer-events-none absolute inset-0 opacity-35"
            style={{
              backgroundImage: "radial-gradient(#E0F2FE 1.2px, transparent 1.2px)",
              backgroundSize: "28px 28px",
            }}
          />
        </>
      ) : null}

      <div className="relative space-y-5">
        {/* Header Bar: PUZZLE UNIVERSE */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1 text-xs font-black uppercase tracking-widest ${
                isOrderMode
                  ? "bg-white/25 text-white"
                  : "border border-[#38BDF8]/50 bg-[#0F172A]/70 text-[#7DD3FC]"
              }`}
            >
              <Sparkles className="h-3.5 w-3.5 text-[#FDE047]" />
              {isOrderMode ? "SHAPE STUDIO" : "PUZZLE UNIVERSE"}
            </span>
            <span className="rounded-full bg-white/15 px-3 py-1 text-[11px] font-extrabold capitalize text-white">
              {currentPuzzle.puzzle_type.replace("_", " ")}
            </span>
          </div>
          <span
            dir="ltr"
            className="rounded-full border border-white/25 bg-white/15 px-3.5 py-1 text-xs font-black text-white"
          >
            {currentIdx + 1} / {puzzles.length}
          </span>
        </div>

        {/* Challenge Prompt */}
        <h2 className="text-center font-heading text-lg font-black tracking-wide text-white drop-shadow-xs sm:text-2xl">
          {currentPuzzle.prompt}
        </h2>

        {/* Glowing Cosmic Hexagon Chain (Exact Template Image 2 Left!) */}
        {currentPuzzle.visual_tokens && currentPuzzle.visual_tokens.length > 0 ? (
          <div dir="ltr" className="flex flex-wrap items-center justify-center gap-3 py-3">
            {currentPuzzle.visual_tokens.map((tok, i) => {
              const isMystery = tok === "?";
              return (
                <motion.div
                  key={`${tok}-${i}`}
                  initial={{ scale: 0.7, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  transition={{ delay: i * 0.07 }}
                  className={`relative flex h-16 w-16 items-center justify-center text-xl font-black shadow-lg ${
                    isMystery
                      ? "animate-pulse bg-[#22D3EE]/25 text-[#FEF08A] ring-2 ring-[#22D3EE]"
                      : "bg-[#1E293B]/80 text-white ring-2 ring-[#38BDF8]/70"
                  }`}
                  style={{
                    clipPath: "polygon(25% 6%, 75% 6%, 100% 50%, 75% 94%, 25% 94%, 0% 50%)",
                  }}
                >
                  {tok}
                </motion.div>
              );
            })}
          </div>
        ) : null}

        {/* Interactive Board: Shape Arrangement White Board OR Neon Hex Choice Buttons */}
        {isOrderMode ? (
          <div className="space-y-4">
            <div className="rounded-[24px] bg-white p-5 text-[#1F1D36] shadow-lg">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-black text-[#E65B45]">
                  {isUrdu ? "ترتیب کا بورڈ (اشکال ٹیپ کریں):" : "Arrangement Board (Tap shapes in order):"}
                </span>
                {selectedOrder.length > 0 && !alreadyAnswered ? (
                  <button
                    type="button"
                    onClick={() => setSelectedOrder([])}
                    className="inline-flex items-center gap-1 rounded-full bg-[#FFE7DF] px-3 py-1 text-xs font-black text-[#C43E29]"
                  >
                    <RotateCcw className="h-3 w-3" />
                    {isUrdu ? "صاف کریں" : "Reset"}
                  </button>
                ) : null}
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {currentPuzzle.items.map((_, slotIdx) => {
                  const chosenOrigIdx = selectedOrder[slotIdx];
                  return (
                    <div
                      key={slotIdx}
                      className={`flex min-h-[64px] items-center justify-center rounded-2xl border-2 px-3 py-2 text-center text-xs font-black transition ${
                        chosenOrigIdx !== undefined
                          ? "border-[#14B8A6] bg-[#CCFBF1] text-[#115E59]"
                          : "border-dashed border-[#CBD5E1] bg-[#F8FAFC] text-[#94A3B8]"
                      }`}
                    >
                      {chosenOrigIdx !== undefined
                        ? `${slotIdx + 1}. ${currentPuzzle.items[chosenOrigIdx]}`
                        : `#${slotIdx + 1}`}
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {shuffledIndices.map((origIdx) => {
                const picked = selectedOrder.includes(origIdx);
                return (
                  <motion.button
                    key={origIdx}
                    type="button"
                    whileHover={!picked ? { y: -3, scale: 1.03 } : undefined}
                    whileTap={!picked ? { scale: 0.95 } : undefined}
                    disabled={picked || alreadyAnswered || submitting}
                    onClick={() => setSelectedOrder((prev) => [...prev, origIdx])}
                    className={`rounded-2xl border-2 px-3 py-3.5 text-sm font-black shadow-md transition ${
                      picked
                        ? "border-white/30 bg-white/25 text-white/60"
                        : "border-white bg-white text-[#1F1D36] hover:border-[#FEF08A]"
                    }`}
                  >
                    {currentPuzzle.items[origIdx]}
                  </motion.button>
                );
              })}
            </div>

            {!alreadyAnswered ? (
              <div className="flex justify-center">
                <Button
                  type="button"
                  disabled={selectedOrder.length !== currentPuzzle.items.length || submitting}
                  onClick={() => void submitOrder()}
                  className="rounded-full bg-[#14B8A6] px-10 py-5 text-sm font-black text-white shadow-lg hover:bg-[#0D9488]"
                >
                  {isUrdu ? "مکمل (DONE)" : "DONE ✓"}
                </Button>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="grid gap-3 pt-2 sm:grid-cols-2 lg:grid-cols-4">
            {currentPuzzle.options.map((opt, idx) => (
              <motion.button
                key={`${opt}-${idx}`}
                type="button"
                whileHover={!alreadyAnswered ? { y: -3, scale: 1.04 } : undefined}
                whileTap={!alreadyAnswered ? { scale: 0.95 } : undefined}
                disabled={alreadyAnswered || submitting}
                onClick={() => void submitMcq(opt)}
                className="flex items-center justify-center gap-2.5 rounded-2xl border-2 border-[#38BDF8]/70 bg-[#0F172A]/80 px-4 py-4 text-center text-sm font-black text-white shadow-lg backdrop-blur transition hover:border-[#4ADE80] hover:bg-[#1E3A8A] disabled:opacity-65"
              >
                <span
                  dir="ltr"
                  className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#38BDF8] text-xs font-black text-[#070B1E]"
                >
                  {String.fromCharCode(65 + idx)}
                </span>
                <span dir="auto">{opt}</span>
              </motion.button>
            ))}
          </div>
        )}

        {/* Result & Explanation Strip */}
        {lastFeedback && lastFeedback.puzzleId === currentPuzzle.id ? (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className={`space-y-2 rounded-3xl border-2 p-4 ${
              lastFeedback.correct
                ? "border-[#4ADE80] bg-[#14532D]/90 text-[#DCFCE7]"
                : "border-[#FB7185] bg-[#881337]/90 text-[#FFE4E6]"
            }`}
          >
            <div className="flex items-center gap-2 text-sm font-black">
              {lastFeedback.correct ? (
                <CheckCircle2 className="h-5 w-5 text-[#4ADE80]" />
              ) : (
                <XCircle className="h-5 w-5 text-[#FDA4AF]" />
              )}
              <span>
                {lastFeedback.correct
                  ? isUrdu
                    ? "بالکل درست جواب!"
                    : "EXCELLENT! Correct solution!"
                  : isUrdu
                    ? `درست جواب: ${lastFeedback.correctAnswer}`
                    : `Correct Answer: ${lastFeedback.correctAnswer}`}
              </span>
            </div>
            {lastFeedback.explanation ? (
              <p className="text-xs font-semibold opacity-95">{lastFeedback.explanation}</p>
            ) : null}
            <Button
              type="button"
              onClick={handleNext}
              className="mt-2 rounded-2xl bg-[#38BDF8] font-black text-[#070B1E] hover:bg-[#7DD3FC]"
            >
              {isLast
                ? isUrdu
                  ? "نتیجہ دیکھیں"
                  : "Finish & See Score"
                : isUrdu
                  ? "اگلی پہیلی"
                  : "Next Puzzle"}
              <ArrowRight className={`h-4 w-4 ${isUrdu ? "rotate-180" : ""}`} />
            </Button>
          </motion.div>
        ) : alreadyAnswered ? (
          <Button type="button" onClick={handleNext} className="rounded-2xl bg-[#38BDF8] text-[#070B1E] font-black">
            {isLast ? (isUrdu ? "نتیجہ دیکھیں" : "Finish") : isUrdu ? "اگلی پہیلی" : "Next Puzzle"}
          </Button>
        ) : null}
      </div>
    </motion.div>
  );
}
