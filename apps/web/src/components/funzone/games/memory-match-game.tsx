"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Sparkles, Star } from "lucide-react";
import { useEffect, useState } from "react";

import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface MemoryCard {
  card_id: string;
  side: "left" | "right";
  text: string;
}

interface MemoryMatchGameProps {
  session: FunZoneSessionState;
  highlightCardIds?: string[];
  onSubmitEvent: (
    eventType: "card_match",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

export function MemoryMatchGame({
  session,
  highlightCardIds = [],
  onSubmitEvent,
  onAllComplete,
}: MemoryMatchGameProps) {
  const isUrdu = session.content_language === "urdu";
  const cards: MemoryCard[] = session.game_state.cards ?? [];
  const matchedCardIds: string[] = session.progress_state.matched_card_ids ?? [];
  const matchedPairCount: number = (session.progress_state.matched_pair_ids ?? []).length;
  const attempts: number = session.progress_state.attempts ?? 0;

  const [flippedIds, setFlippedIds] = useState<string[]>([]);
  const [locking, setLocking] = useState(false);
  const [feedbackMsg, setFeedbackMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    setFlippedIds([]);
    setLocking(false);
  }, [session.session_id]);

  const handleCardClick = async (card: MemoryCard) => {
    if (locking) return;
    if (matchedCardIds.includes(card.card_id)) return;
    if (flippedIds.includes(card.card_id)) return;

    const next = [...flippedIds, card.card_id];
    setFlippedIds(next);

    if (next.length === 2) {
      setLocking(true);
      const key = `mm_${attempts + 1}_${next[0]}_${next[1]}_${Date.now()}`;
      const res = await onSubmitEvent(
        "card_match",
        { card_one_id: next[0], card_two_id: next[1] },
        key
      );
      if (res?.is_correct) {
        setFeedbackMsg({
          ok: true,
          text:
            res.feedback?.explanation ||
            (isUrdu ? "بہترین! درست جوڑا مل گیا!" : "PAIR SNAP! Awesome match!"),
        });
        setFlippedIds([]);
        setLocking(false);
        if (res.feedback?.all_matched) {
          setTimeout(() => onAllComplete(), 650);
        }
      } else {
        setFeedbackMsg({
          ok: false,
          text:
            res?.feedback?.message ||
            (isUrdu ? "یہ جوڑا نہیں ملا — دوبارہ کوشش کریں!" : "Not a match — remember their tiles!"),
        });
        setTimeout(() => {
          setFlippedIds([]);
          setLocking(false);
        }, 800);
      }
    }
  };

  return (
    <div
      dir={isUrdu ? "rtl" : "ltr"}
      className={`relative overflow-hidden rounded-[30px] border-4 border-[#3B82F6]/60 bg-gradient-to-br from-[#16124A] via-[#232074] to-[#1A438A] p-4 text-white shadow-xl sm:p-6 ${
        isUrdu ? "urdu-text" : ""
      }`}
    >
      {/* Cosmic twinkling star dots */}
      <div
        className="pointer-events-none absolute inset-0 opacity-30"
        style={{
          backgroundImage:
            "radial-gradient(#FFF 1.5px, transparent 1.5px), radial-gradient(#7DD3FC 1px, transparent 1px)",
          backgroundSize: "34px 34px, 52px 52px",
          backgroundPosition: "0 0, 17px 17px",
        }}
      />

      {/* Top Arcade PAIR SNAP Marquee Bar */}
      <div className="relative mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-[#60A5FA]/40 bg-[#0F133A]/75 px-4 py-3 backdrop-blur">
        <div className="flex items-center gap-3">
          <span className="rounded-xl bg-gradient-to-b from-[#FFE066] to-[#F59E0B] px-3 py-1 font-heading text-xs font-black uppercase tracking-wider text-[#3B1E00] shadow-sm">
            {isUrdu ? "پیئر سنیپ" : "PAIR SNAP"}
          </span>
          <span className="text-xs font-extrabold text-[#BAE6FD]">
            {isUrdu ? "جوڑے:" : "Pairs:"}{" "}
            <strong dir="ltr" className="text-[#FFE066]">
              {matchedPairCount} / {session.total_stages}
            </strong>
          </span>
        </div>

        <div className="flex items-center gap-2 text-xs font-extrabold text-[#BAE6FD]">
          <span>
            {isUrdu ? "کوششیں:" : "Flips:"}{" "}
            <strong dir="ltr" className="text-white">
              {attempts}
            </strong>
          </span>
        </div>
      </div>

      {/* Match / Miss Pop Banner */}
      {feedbackMsg ? (
        <motion.div
          key={feedbackMsg.text}
          initial={{ opacity: 0, scale: 0.94 }}
          animate={{ opacity: 1, scale: 1 }}
          className={`relative mb-4 flex items-center gap-2 rounded-2xl border-2 px-4 py-2.5 text-xs font-black shadow-md ${
            feedbackMsg.ok
              ? "border-[#52C072] bg-[#14532D]/90 text-[#BBF7D0]"
              : "border-[#FB7185] bg-[#881337]/85 text-[#FFE4E6]"
          }`}
        >
          {feedbackMsg.ok ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 text-[#4ADE80]" />
          ) : (
            <Sparkles className="h-4 w-4 shrink-0 text-[#FDE047]" />
          )}
          <span>{feedbackMsg.text}</span>
        </motion.div>
      ) : null}

      {/* 3D Blue Arcade Card Table */}
      <div className="relative rounded-[24px] border-b-[6px] border-[#1D4ED8] bg-[#2563EB]/35 p-3 shadow-inner ring-2 ring-[#60A5FA]/40 sm:p-4">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {cards.map((card) => {
            const isMatched = matchedCardIds.includes(card.card_id);
            const isFlipped = isMatched || flippedIds.includes(card.card_id);
            const isHinted = !isMatched && highlightCardIds.includes(card.card_id);

            return (
              <motion.button
                key={card.card_id}
                type="button"
                disabled={isMatched || locking}
                onClick={() => void handleCardClick(card)}
                whileHover={!isMatched ? { y: -4, scale: 1.03 } : undefined}
                whileTap={!isMatched ? { scale: 0.94, y: 2 } : undefined}
                animate={isMatched ? { scale: [1, 1.07, 1] } : undefined}
                transition={{ duration: 0.25 }}
                className={`relative flex min-h-[124px] flex-col items-center justify-center rounded-2xl border-2 border-b-[5px] p-3.5 text-center transition-all ${
                  isMatched
                    ? "border-[#4ADE80] border-b-[#15803D] bg-gradient-to-b from-[#DCFCE7] to-[#BBF7D0] text-[#14532D] shadow-lg"
                    : isFlipped
                      ? "border-[#93C5FD] border-b-[#2563EB] bg-gradient-to-b from-[#FFFFFF] to-[#EFF6FF] text-[#1E1B4B] shadow-lg"
                      : isHinted
                        ? "animate-pulse border-[#FEF08A] border-b-[#CA8A04] bg-gradient-to-b from-[#FEF08A] to-[#F59E0B] text-[#451A03] shadow-lg"
                        : "border-[#FDE68A] border-b-[#D97706] bg-gradient-to-b from-[#FDE047] via-[#FACC15] to-[#F59E0B] text-[#78350F] shadow-md hover:brightness-105"
                }`}
              >
                {isFlipped ? (
                  <>
                    <span className="rounded-full bg-[#2547C7]/10 px-2.5 py-0.5 text-[10px] font-black uppercase tracking-wider text-[#2547C7]">
                      {card.side === "left"
                        ? isUrdu
                          ? "اصطلاح"
                          : "Concept"
                        : isUrdu
                          ? "جوڑا"
                          : "Match"}
                    </span>
                    <span
                      dir="auto"
                      className="mt-2 text-sm font-black leading-snug sm:text-base"
                    >
                      {card.text}
                    </span>
                    {isMatched ? (
                      <CheckCircle2 className="mt-1.5 h-4 w-4 text-[#16A34A]" />
                    ) : null}
                  </>
                ) : (
                  <div className="flex flex-col items-center gap-1.5">
                    <div className="flex h-11 w-11 items-center justify-center rounded-full bg-white/40 shadow-inner">
                      <Star className="h-6 w-6 fill-[#B45309] text-[#B45309]" />
                    </div>
                    <span className="text-[11px] font-black tracking-wide text-[#78350F]">
                      {isHinted
                        ? isUrdu
                          ? "زونو اشارہ!"
                          : "HINT!"
                        : isUrdu
                          ? "پلٹیں"
                          : "FLIP"}
                    </span>
                  </div>
                )}
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Bottom Mini Zuno Cheerleader */}
      <div className="relative mt-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <img
            src="/images/zuno/zuno-waving.jpg"
            alt="Zuno cheering"
            className="h-11 w-11 rounded-2xl border-2 border-[#60A5FA] bg-white object-contain p-0.5 shadow-md"
          />
          <p className="text-xs font-bold text-[#DBEAFE]">
            {isUrdu
              ? "زونو: سنہری ٹائلز پلٹ کر درست جوڑے ملائیں!"
              : "Zuno: Flip golden tiles and snap every matching pair!"}
          </p>
        </div>
      </div>
    </div>
  );
}
