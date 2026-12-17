"use client";

import { motion } from "framer-motion";
import {
  CheckCircle2,
  Compass,
  Lock,
  Sparkles,
  Trophy,
} from "lucide-react";
import { useEffect, useState } from "react";

import { DiagramSvgArtwork } from "@/components/funzone/games/label-diagram-game";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface TreasureStage {
  stage_number: number;
  id: string;
  stage_type: string;
  location: string;
  diagram_key?: string | null;
  prompt: string;
  options: string[];
}

interface TreasureHuntGameProps {
  session: FunZoneSessionState;
  onActiveStageChange?: (stageNumber: number) => void;
  onSubmitEvent: (
    eventType: "checkpoint",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

// Normalized island landmark positions along the winding treasure path
const ISLAND_COORDS: Array<{ x: number; y: number; emoji: string }> = [
  { x: 16, y: 74, emoji: "⚓" },
  { x: 34, y: 52, emoji: "🌉" },
  { x: 52, y: 68, emoji: "🔥" },
  { x: 70, y: 44, emoji: "🌴" },
  { x: 84, y: 28, emoji: "👑" },
];

export function TreasureHuntGame({
  session,
  onActiveStageChange,
  onSubmitEvent,
  onAllComplete,
}: TreasureHuntGameProps) {
  const isUrdu = session.content_language === "urdu";
  const stages: TreasureStage[] = session.game_state.stages ?? [];
  const treasureTitle: string =
    session.game_state.treasure_title ??
    (isUrdu ? "علم کا سنہری خزانہ" : "Golden Scholar Treasure");
  const unlockedStage: number = session.progress_state.unlocked_stage ?? 1;
  const clearedStages: number[] = session.progress_state.cleared_stages ?? [];
  const treasureUnlocked: boolean = Boolean(session.progress_state.treasure_unlocked);

  const [selectedStageNum, setSelectedStageNum] = useState<number>(unlockedStage);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    ok: boolean;
    text: string;
  } | null>(null);

  useEffect(() => {
    setSelectedStageNum(unlockedStage);
  }, [unlockedStage]);

  useEffect(() => {
    if (onActiveStageChange) {
      onActiveStageChange(selectedStageNum);
    }
  }, [selectedStageNum, onActiveStageChange]);

  const activeStage = stages.find((s) => s.stage_number === selectedStageNum) ?? stages[0];

  const handleSubmitOption = async (opt: string) => {
    if (!activeStage || submitting) return;
    setSubmitting(true);
    const res = await onSubmitEvent(
      "checkpoint",
      { stage_number: activeStage.stage_number, answer: opt },
      `th_s${activeStage.stage_number}_${Date.now()}`
    );
    setSubmitting(false);
    if (res?.is_correct) {
      setFeedback({
        ok: true,
        text:
          res.feedback?.explanation ||
          (isUrdu ? "مرحلہ مکمل! اگلا پڑاؤ کھل گیا!" : "Checkpoint cleared! Next island landmark unlocked!"),
      });
    } else if (res) {
      setFeedback({
        ok: false,
        text:
          res.feedback?.message ||
          (isUrdu ? "دوبارہ کوشش کریں یا زونو سے اشارہ لیں۔" : "Try again or ask Zuno for a hint!"),
      });
    }
  };

  return (
    <div dir={isUrdu ? "rtl" : "ltr"} className={`space-y-5 ${isUrdu ? "urdu-text" : ""}`}>
      {/* LUSH TROPICAL ADVENTURE ISLAND MAP (Template Image 7 Bottom!) */}
      <div className="overflow-hidden rounded-[30px] border-4 border-[#38BDF8] bg-[#1CB5D8] shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0E7490]/90 px-5 py-3 text-white">
          <div className="flex items-center gap-2">
            <Compass className="h-5 w-5 text-[#FDE047]" />
            <h2 className="font-heading text-sm font-black uppercase tracking-wider sm:text-base">
              {isUrdu ? "خزانے کا جزیرہ — مراحل کا نقشہ" : "ADVENTURE ISLAND MAP"}
            </h2>
          </div>
          <span dir="ltr" className="rounded-full bg-[#FDE047] px-3 py-0.5 text-xs font-black text-[#713F12]">
            ⭐ {clearedStages.length} / {stages.length} Cleared
          </span>
        </div>

        {/* Interactive Illustrated Island Canvas */}
        <div dir="ltr" className="relative aspect-[16/7] min-h-[230px] w-full overflow-hidden">
          <svg
            viewBox="0 0 800 350"
            preserveAspectRatio="none"
            className="h-full w-full"
            role="img"
            aria-label="Tropical Treasure Island Map"
          >
            <defs>
              <linearGradient id="oceanGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#1CC5E8" />
                <stop offset="100%" stopColor="#0EA5E9" />
              </linearGradient>
            </defs>
            <rect width="800" height="350" fill="url(#oceanGrad)" />
            {/* Ocean ripples */}
            <path d="M40 70 Q70 60 100 70" stroke="#7DD3FC" strokeWidth="3" fill="none" opacity="0.65" />
            <path d="M670 290 Q705 280 740 290" stroke="#7DD3FC" strokeWidth="3" fill="none" opacity="0.65" />
            {/* Sandy outer beach */}
            <path
              d="M90,265 Q65,175 155,120 Q265,55 430,72 Q600,40 705,105 Q760,175 700,255 Q580,315 390,305 Q195,320 90,265 Z"
              fill="#FDE68A"
            />
            {/* Lush Emerald Island Terrain */}
            <path
              d="M115,250 Q92,180 172,135 Q275,78 425,92 Q585,62 680,118 Q728,178 675,242 Q565,295 390,286 Q210,298 115,250 Z"
              fill="#65D46E"
            />
            {/* Secondary jungle hill patches */}
            <ellipse cx="320" cy="150" rx="85" ry="42" fill="#4ADE80" opacity="0.7" />
            <ellipse cx="560" cy="185" rx="95" ry="48" fill="#4ADE80" opacity="0.7" />
            {/* Golden Pyramid Landmark */}
            <polygon points="645,112 680,55 715,112" fill="#FBBF24" stroke="#B45309" strokeWidth="3" />
            {/* Cute Sailboat in Sea */}
            <text x="58" y="105" fontSize="34">⛵</text>
            <text x="690" y="295" fontSize="28">🐳</text>
            {/* Winding Dotted Treasure Trail */}
            <path
              d="M128,259 Q210,200 272,182 Q345,165 416,238 Q490,210 560,154 Q615,122 672,98"
              fill="none"
              stroke="#FFFBEB"
              strokeWidth="7"
              strokeDasharray="12 10"
              strokeLinecap="round"
            />
          </svg>

          {/* Clickable Interactive Stage Checkpoints Overlaid on the Island! */}
          {stages.map((st, idx) => {
            const pt = ISLAND_COORDS[idx] ?? { x: 20 + idx * 15, y: 50, emoji: "📍" };
            const isCleared = clearedStages.includes(st.stage_number);
            const isUnlocked = st.stage_number <= unlockedStage;
            const isSelected = st.stage_number === selectedStageNum;

            return (
              <motion.button
                key={st.id}
                type="button"
                disabled={!isUnlocked}
                onClick={() => {
                  setSelectedStageNum(st.stage_number);
                  setFeedback(null);
                }}
                whileHover={isUnlocked ? { scale: 1.12 } : undefined}
                whileTap={isUnlocked ? { scale: 0.94 } : undefined}
                style={{ left: `${pt.x}%`, top: `${pt.y}%` }}
                className="absolute -translate-x-1/2 -translate-y-1/2 flex flex-col items-center gap-1 focus:outline-none"
              >
                {isSelected && !isCleared ? (
                  <motion.span
                    animate={{ y: [0, -5, 0] }}
                    transition={{ duration: 1.2, repeat: Infinity }}
                    className="rounded-full bg-[#EF4444] px-2.5 py-0.5 text-[10px] font-black uppercase text-white shadow-md"
                  >
                    PLAY
                  </motion.span>
                ) : null}

                <div
                  className={`flex h-12 w-12 items-center justify-center rounded-full border-4 shadow-lg transition sm:h-14 sm:w-14 ${
                    isCleared
                      ? "border-white bg-[#22C55E] text-white"
                      : isSelected
                        ? "border-[#FEF08A] bg-[#2563EB] text-white ring-4 ring-[#FDE047]/60"
                        : isUnlocked
                          ? "border-white bg-[#F59E0B] text-white"
                          : "cursor-not-allowed border-white/70 bg-[#64748B]/90 text-white/80"
                  }`}
                >
                  {isCleared ? (
                    <CheckCircle2 className="h-6 w-6" />
                  ) : isUnlocked ? (
                    <span className="text-xl">{pt.emoji}</span>
                  ) : (
                    <Lock className="h-5 w-5" />
                  )}
                </div>

                <span className="max-w-[100px] truncate rounded-full bg-white/95 px-2.5 py-0.5 text-[10px] font-black text-[#0F172A] shadow-sm">
                  {st.stage_number}. {st.location}
                </span>
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Final Treasure Chest Unlocked Celebration */}
      {treasureUnlocked ? (
        <motion.div initial={{ scale: 0.92, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}>
          <Card className="rounded-[28px] border-4 border-[#FBB03B] bg-gradient-to-br from-[#FEF08A] via-[#FFFBEB] to-[#FFEDD5] p-7 text-center shadow-xl">
            <div className="mx-auto max-w-lg space-y-3">
              <motion.div
                animate={{ y: [0, -8, 0], rotate: [-4, 4, -4] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                <Trophy className="mx-auto h-14 w-14 text-[#D97706]" />
              </motion.div>
              <h3 className="font-heading text-2xl font-black text-[#1E3A8A]">
                {isUrdu ? "مبارک ہو! خزانہ کھل گیا!" : "TREASURE VAULT UNLOCKED!"}
              </h3>
              <p className="text-sm font-black text-[#78350F]">👑 {treasureTitle}</p>
              <Button
                type="button"
                onClick={onAllComplete}
                className="rounded-full bg-[#16A34A] px-8 font-black text-white shadow-md hover:bg-[#15803D]"
              >
                <Sparkles className="h-4 w-4" />
                {isUrdu ? "انعام اور ستارے حاصل کریں" : "Claim Treasure & Stars"}
              </Button>
            </div>
          </Card>
        </motion.div>
      ) : activeStage ? (
        <motion.div key={activeStage.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <Card className="rounded-[28px] border-2 border-[#FDE68A] bg-gradient-to-br from-[#FFFBEB] via-white to-[#F0FDF4] shadow-soft">
            <CardContent className="space-y-4 p-5 sm:p-7">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant="blue">
                  🗺️ {activeStage.location} · Stage {activeStage.stage_number}
                </Badge>
                <Badge variant="yellow" className="capitalize">
                  {activeStage.stage_type.replace("_", " ")}
                </Badge>
              </div>

              {activeStage.diagram_key ? (
                <div className="mx-auto max-w-md overflow-hidden rounded-3xl border-2 border-white shadow-md">
                  <DiagramSvgArtwork diagramKey={activeStage.diagram_key} />
                </div>
              ) : null}

              <h3 className="font-heading text-lg font-black text-[#1F1D36] sm:text-xl">
                {activeStage.prompt}
              </h3>

              {clearedStages.includes(activeStage.stage_number) ? (
                <div className="rounded-2xl border-2 border-[#22C55E] bg-[#DCFCE7] p-4 text-sm font-black text-[#14532D]">
                  ✓{" "}
                  {isUrdu
                    ? "یہ مرحلہ مکمل ہو چکا ہے۔ نقشے پر اگلا کھلا ہوا مرحلہ منتخب کریں!"
                    : "Checkpoint cleared! Tap the glowing PLAY landmark on the island map!"}
                </div>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeStage.options.map((opt, idx) => (
                    <motion.button
                      key={`${opt}-${idx}`}
                      type="button"
                      whileHover={{ y: -2, scale: 1.02 }}
                      whileTap={{ scale: 0.96 }}
                      disabled={submitting}
                      onClick={() => void handleSubmitOption(opt)}
                      className="flex items-center gap-3 rounded-2xl border-2 border-[#FDE68A] bg-white px-4 py-3.5 text-left text-sm font-black text-[#1F1D36] shadow-2xs transition hover:border-[#F59E0B] hover:bg-[#FEF9C3]"
                    >
                      <span
                        dir="ltr"
                        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#F59E0B] text-xs font-black text-white shadow-2xs"
                      >
                        {String.fromCharCode(65 + idx)}
                      </span>
                      <span dir="auto">{opt}</span>
                    </motion.button>
                  ))}
                </div>
              )}

              {feedback ? (
                <motion.div
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`rounded-2xl border-2 p-3.5 text-xs font-extrabold ${
                    feedback.ok
                      ? "border-[#22C55E] bg-[#DCFCE7] text-[#14532D]"
                      : "border-[#EF4444] bg-[#FEE2E2] text-[#991B1B]"
                  }`}
                >
                  {feedback.text}
                </motion.div>
              ) : null}
            </CardContent>
          </Card>
        </motion.div>
      ) : null}
    </div>
  );
}
