"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Sparkles } from "lucide-react";
import { useState } from "react";

import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface WordEntry {
  id: string;
  word: string;
  clue: string;
  found: boolean;
  coords: Array<[number, number]>;
}

interface WordHuntGameProps {
  session: FunZoneSessionState;
  highlightCell?: [number, number] | null;
  onSubmitEvent: (
    eventType: "word_found",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

const FOUND_RIBBON_COLORS = [
  "border-[#22C55E] bg-[#4ADE80] text-[#052E16]",
  "border-[#EC4899] bg-[#F472B6] text-white",
  "border-[#06B6D4] bg-[#22D3EE] text-[#083344]",
  "border-[#A855F7] bg-[#C084FC] text-white",
  "border-[#F97316] bg-[#FB923C] text-white",
  "border-[#EAB308] bg-[#FACC15] text-[#422006]",
];

function getLineCells(start: [number, number], end: [number, number]): Array<[number, number]> {
  const [r1, c1] = start;
  const [r2, c2] = end;
  const dr = r2 - r1;
  const dc = c2 - c1;
  const steps = Math.max(Math.abs(dr), Math.abs(dc));
  if (steps === 0) return [[r1, c1]];
  if (dr !== 0 && dc !== 0 && Math.abs(dr) !== Math.abs(dc)) {
    return [];
  }
  const stepR = dr === 0 ? 0 : dr / Math.abs(dr);
  const stepC = dc === 0 ? 0 : dc / Math.abs(dc);
  const cells: Array<[number, number]> = [];
  for (let i = 0; i <= steps; i++) {
    cells.push([r1 + stepR * i, c1 + stepC * i]);
  }
  return cells;
}

export function WordHuntGame({
  session,
  highlightCell,
  onSubmitEvent,
  onAllComplete,
}: WordHuntGameProps) {
  const isRtl: boolean = Boolean(session.game_state.is_rtl || session.content_language === "urdu");
  const grid: string[][] = session.game_state.grid ?? [];
  const words: WordEntry[] = session.game_state.words ?? [];
  const foundCellsMap: Record<string, Array<[number, number]>> =
    session.progress_state.found_cells ?? {};

  const [dragStart, setDragStart] = useState<[number, number] | null>(null);
  const [dragCurrent, setDragCurrent] = useState<[number, number] | null>(null);
  const [tapStart, setTapStart] = useState<[number, number] | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [checking, setChecking] = useState(false);

  // Assign each found word its own distinct vibrant highlighter color (like Template Image 3 right!)
  const foundCellColor = new Map<string, string>();
  words.forEach((w, idx) => {
    const colorCls = FOUND_RIBBON_COLORS[idx % FOUND_RIBBON_COLORS.length];
    const coordsList = foundCellsMap[w.id] ?? (w.found ? w.coords : []);
    coordsList?.forEach(([r, c]) => foundCellColor.set(`${r}-${c}`, colorCls));
  });

  const activeLine =
    dragStart && dragCurrent ? getLineCells(dragStart, dragCurrent) : tapStart ? [tapStart] : [];
  const activeSet = new Set(activeLine.map(([r, c]) => `${r}-${c}`));

  const evaluateSelection = async (cells: Array<[number, number]>) => {
    if (cells.length < 2 || checking) return;
    setChecking(true);
    const selectedStr = cells.map(([r, c]) => grid[r]?.[c] ?? "").join("");
    const key = `wh_${cells.map((p) => p.join("_")).join("-")}_${Date.now()}`;
    const res = await onSubmitEvent(
      "word_found",
      { coords: cells, word: selectedStr },
      key
    );
    setChecking(false);
    if (res?.is_correct) {
      setStatusMsg({
        ok: true,
        text: isRtl
          ? `شاباش! لفظ "${res.feedback?.word}" مل گیا!`
          : `EXCELLENT! Found "${res.feedback?.word}"!`,
      });
      if (res.feedback?.all_found) {
        setTimeout(() => onAllComplete(), 650);
      }
    } else if (res) {
      setStatusMsg({
        ok: false,
        text:
          res.feedback?.message ||
          (isRtl ? "یہ درست لفظ نہیں — دوبارہ کوشش کریں۔" : "Not a target word — try again!"),
      });
    }
  };

  const handleCellTap = async (r: number, c: number) => {
    if (!tapStart) {
      setTapStart([r, c]);
      return;
    }
    if (tapStart[0] === r && tapStart[1] === c) {
      setTapStart(null);
      return;
    }
    const line = getLineCells(tapStart, [r, c]);
    setTapStart(null);
    if (line.length >= 2) {
      await evaluateSelection(line);
    } else {
      setTapStart([r, c]);
    }
  };

  const handlePointerUp = async () => {
    if (dragStart && dragCurrent) {
      const line = getLineCells(dragStart, dragCurrent);
      setDragStart(null);
      setDragCurrent(null);
      if (line.length >= 2) {
        setTapStart(null);
        await evaluateSelection(line);
      }
    } else {
      setDragStart(null);
      setDragCurrent(null);
    }
  };

  return (
    <div
      dir={isRtl ? "rtl" : "ltr"}
      className={`relative overflow-hidden rounded-[30px] border-4 border-[#8CE06C] bg-gradient-to-b from-[#6ED3FF] via-[#A9E8FF] to-[#8CE06C] p-4 shadow-xl sm:p-6 ${
        isRtl ? "urdu-text" : ""
      }`}
    >
      {/* Decorative smiling jungle sun & foliage */}
      <div className="pointer-events-none absolute -right-4 -top-4 text-5xl opacity-80">☀️</div>
      <div className="pointer-events-none absolute bottom-1 left-3 text-4xl opacity-80">🌿</div>

      <div className="relative grid gap-5 lg:grid-cols-3">
        {/* Left Jungle Word List Panel (Template Image 3 center!) */}
        <div className="order-2 space-y-3 rounded-[24px] border-2 border-white/70 bg-[#7ED957]/85 p-4 shadow-md backdrop-blur lg:order-1">
          <div className="flex items-center justify-between">
            <h3 className="font-heading text-base font-black text-white drop-shadow-xs">
              {isRtl ? "ورڈ سرچ جنگل" : "Word Search Jungle"}
            </h3>
            <span dir="ltr" className="rounded-full bg-white px-2.5 py-0.5 text-xs font-black text-[#15803D]">
              {words.filter((w) => w.found).length}/{words.length}
            </span>
          </div>

          <div className="space-y-2">
            {words.map((w, idx) => (
              <motion.div
                key={w.id}
                animate={w.found ? { scale: [1, 1.04, 1] } : undefined}
                className={`rounded-2xl border-2 px-3.5 py-2.5 shadow-2xs transition ${
                  w.found
                    ? FOUND_RIBBON_COLORS[idx % FOUND_RIBBON_COLORS.length]
                    : "border-white bg-white text-[#1F1D36]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className={`text-sm font-black ${w.found ? "line-through" : ""}`}>
                    {w.word}
                  </span>
                  {w.found ? <CheckCircle2 className="h-4 w-4 shrink-0" /> : null}
                </div>
                <p className={`mt-0.5 text-[11px] font-semibold ${w.found ? "opacity-90" : "text-[#475569]"}`}>
                  {w.clue}
                </p>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Right Crisp White Word Grid Board with Rainbow Highlight Strips */}
        <div className="order-1 space-y-3.5 rounded-[26px] border-4 border-white bg-white p-4 shadow-lg sm:p-5 lg:order-2 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="rounded-full bg-[#E0F2FE] px-3.5 py-1 text-xs font-black text-[#0369A1]">
              {isRtl
                ? "پہلے اور آخری حرف پر ٹیپ کریں (یا انگلی پھیریں)"
                : "Tap first & last letter, or drag across letters!"}
            </span>
            {statusMsg ? (
              <motion.span
                key={statusMsg.text}
                initial={{ scale: 0.7, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1 text-xs font-black shadow-sm ${
                  statusMsg.ok
                    ? "bg-gradient-to-r from-[#EC4899] to-[#DB2777] text-white"
                    : "bg-[#FFE7DF] text-[#B83B26]"
                }`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                {statusMsg.text}
              </motion.span>
            ) : null}
          </div>

          <div
            dir="ltr"
            onMouseUp={() => void handlePointerUp()}
            onMouseLeave={() => {
              if (dragStart) void handlePointerUp();
            }}
            className="mx-auto grid w-full max-w-md select-none gap-1.5 rounded-2xl bg-[#F8FAFC] p-2.5 ring-2 ring-[#E2E8F0]"
            style={{
              gridTemplateColumns: `repeat(${grid[0]?.length || 8}, minmax(0, 1fr))`,
            }}
          >
            {grid.map((row, r) =>
              row.map((letter, c) => {
                const cellKey = `${r}-${c}`;
                const foundCls = foundCellColor.get(cellKey);
                const isSelected = activeSet.has(cellKey);
                const isHinted =
                  highlightCell && highlightCell[0] === r && highlightCell[1] === c;

                return (
                  <motion.button
                    key={cellKey}
                    type="button"
                    whileTap={{ scale: 0.88 }}
                    onMouseDown={() => {
                      setDragStart([r, c]);
                      setDragCurrent([r, c]);
                    }}
                    onMouseEnter={() => {
                      if (dragStart) setDragCurrent([r, c]);
                    }}
                    onClick={() => void handleCellTap(r, c)}
                    className={`flex aspect-square items-center justify-center rounded-xl border-2 font-black transition ${
                      isRtl ? "font-urdu text-base sm:text-lg" : "text-sm sm:text-base"
                    } ${
                      isSelected
                        ? "scale-105 border-[#DB2777] bg-[#EC4899] text-white shadow-md"
                        : foundCls
                          ? `${foundCls} shadow-xs`
                          : isHinted
                            ? "animate-pulse border-[#E65B45] bg-[#FEF08A] text-[#B83B26]"
                            : "border-transparent bg-white text-[#1E293B] shadow-2xs hover:border-[#38BDF8] hover:bg-[#E0F2FE]"
                    }`}
                  >
                    {letter}
                  </motion.button>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
