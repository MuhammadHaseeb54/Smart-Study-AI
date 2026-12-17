"use client";

import { motion } from "framer-motion";
import { CheckCircle2, RotateCcw, Sparkles, XCircle } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface DiagramMarker {
  id: string;
  number: number;
  x: number;
  y: number;
  correct_label?: string;
  explanation?: string;
}

interface LabelOption {
  label_id: string;
  text: string;
}

interface LabelDiagramGameProps {
  session: FunZoneSessionState;
  highlightMarkerId?: string | null;
  onSubmitEvent: (
    eventType: "diagram_label" | "diagram_check",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

export function DiagramSvgArtwork({ diagramKey }: { diagramKey: string }) {
  if (diagramKey === "electric_circuit") {
    return (
      <svg viewBox="0 0 400 260" className="h-full w-full" role="img" aria-label="Simple DC Electric Circuit Diagram">
        <rect width="400" height="260" rx="18" fill="#FFFFFF" />
        <rect x="64" y="48" width="272" height="164" rx="14" fill="none" stroke="#1E40AF" strokeWidth="4" />
        <rect x="44" y="102" width="40" height="56" rx="8" fill="#FEF08A" stroke="#DC2626" strokeWidth="2.5" />
        <line x1="54" y1="120" x2="74" y2="120" stroke="#1E293B" strokeWidth="4" />
        <line x1="59" y1="138" x2="69" y2="138" stroke="#1E293B" strokeWidth="2.5" />
        <circle cx="180" cy="48" r="22" fill="#DBEAFE" stroke="#1D4ED8" strokeWidth="3" />
        <text x="180" y="53" textAnchor="middle" fontSize="15" fontWeight="900" fill="#1D4ED8">A</text>
        <rect x="268" y="34" width="68" height="28" rx="6" fill="#DCFCE7" stroke="#16A34A" strokeWidth="3" />
        <polyline points="274,48 282,40 292,56 302,40 312,56 322,40 330,48" fill="none" stroke="#15803D" strokeWidth="2.5" />
        <polyline points="256,48 256,136 348,136 348,48" fill="none" stroke="#64748B" strokeWidth="2.5" strokeDasharray="5 4" />
        <circle cx="302" cy="136" r="21" fill="#FEE2E2" stroke="#DC2626" strokeWidth="3" />
        <text x="302" y="141" textAnchor="middle" fontSize="15" fontWeight="900" fill="#DC2626">V</text>
        <rect x="160" y="198" width="68" height="26" rx="8" fill="#FEF9C3" stroke="#CA8A04" strokeWidth="2.5" />
        <circle cx="176" cy="211" r="4" fill="#1E293B" />
        <circle cx="212" cy="211" r="4" fill="#1E293B" />
        <line x1="178" y1="210" x2="210" y2="201" stroke="#1E293B" strokeWidth="3" />
      </svg>
    );
  }

  if (diagramKey === "atom_model") {
    return (
      <svg viewBox="0 0 400 260" className="h-full w-full" role="img" aria-label="Bohr Atomic Structure Diagram">
        <rect width="400" height="260" rx="18" fill="#FFFFFF" />
        <circle cx="200" cy="130" r="56" fill="none" stroke="#2563EB" strokeWidth="2" strokeDasharray="5 4" />
        <circle cx="200" cy="130" r="98" fill="none" stroke="#4F46E5" strokeWidth="2.5" />
        <circle cx="200" cy="130" r="26" fill="#FEE2E2" stroke="#EF4444" strokeWidth="2.5" />
        <circle cx="192" cy="124" r="9" fill="#EF4444" />
        <text x="192" y="128" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">+</text>
        <circle cx="209" cy="124" r="9" fill="#64748B" />
        <circle cx="196" cy="139" r="9" fill="#64748B" />
        <circle cx="210" cy="138" r="9" fill="#EF4444" />
        <text x="210" y="142" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">+</text>
        <circle cx="256" cy="130" r="8" fill="#2563EB" />
        <text x="256" y="134" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">−</text>
        <circle cx="144" cy="130" r="8" fill="#2563EB" />
        <text x="144" y="134" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">−</text>
        <circle cx="288" cy="84" r="9" fill="#2563EB" />
        <text x="288" y="88" textAnchor="middle" fontSize="12" fontWeight="900" fill="#FFF">−</text>
        <circle cx="112" cy="176" r="9" fill="#2563EB" />
        <text x="112" y="180" textAnchor="middle" fontSize="12" fontWeight="900" fill="#FFF">−</text>
      </svg>
    );
  }

  return (
    <svg viewBox="0 0 400 260" className="h-full w-full" role="img" aria-label="Plant Cell Structure Diagram">
      <rect width="400" height="260" rx="18" fill="#FFFFFF" />
      <rect x="28" y="24" width="344" height="212" rx="34" fill="#A3D977" stroke="#4D7C0F" strokeWidth="7" />
      <rect x="44" y="38" width="312" height="184" rx="26" fill="#ECFCCB" stroke="#65A30D" strokeWidth="3" />
      <ellipse cx="222" cy="128" rx="76" ry="52" fill="#BAE6FD" stroke="#0284C7" strokeWidth="2.5" />
      <circle cx="112" cy="116" r="30" fill="#DDD6FE" stroke="#6D28D9" strokeWidth="3" />
      <circle cx="112" cy="116" r="11" fill="#6D28D9" />
      <ellipse cx="304" cy="84" rx="24" ry="13" fill="#16A34A" stroke="#14532D" strokeWidth="2" />
      <ellipse cx="130" cy="186" rx="22" ry="12" fill="#16A34A" stroke="#14532D" strokeWidth="2" />
      <ellipse cx="292" cy="184" rx="24" ry="13" fill="#FCA5A5" stroke="#DC2626" strokeWidth="2.5" />
      <polyline points="274,184 282,179 288,189 296,179 304,189 310,184" fill="none" stroke="#991B1B" strokeWidth="2" />
    </svg>
  );
}

export function LabelDiagramGame({
  session,
  highlightMarkerId,
  onSubmitEvent,
  onAllComplete,
}: LabelDiagramGameProps) {
  const isUrdu = session.content_language === "urdu";
  const diagramKey: string = session.game_state.diagram_key ?? "plant_cell";
  const markers: DiagramMarker[] = session.game_state.markers ?? [];
  const labelTray: LabelOption[] = session.game_state.label_tray ?? [];
  const placements: Record<string, string> = session.progress_state.placements ?? {};
  const checked: boolean = Boolean(session.progress_state.checked);
  const verifiedMarkers: Record<string, boolean> = session.progress_state.verified_markers ?? {};

  const [selectedLabelId, setSelectedLabelId] = useState<string | null>(null);
  const [draggingLabelId, setDraggingLabelId] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [checkDetails, setCheckDetails] = useState<
    Array<{
      marker_id: string;
      number: number;
      correct: boolean;
      expected_label: string;
      explanation: string;
    }>
  >([]);

  const labelById = Object.fromEntries(labelTray.map((l) => [l.label_id, l.text]));
  const usedLabelIds = new Set(Object.values(placements));

  const assignLabelToMarker = async (markerId: string, labelId: string) => {
    if (checked) return;
    setSelectedLabelId(null);
    await onSubmitEvent(
      "diagram_label",
      { marker_id: markerId, label_id: labelId },
      `dl_${markerId}_${labelId}_${Date.now()}`
    );
  };

  const handleMarkerClick = async (markerId: string) => {
    if (checked) return;
    if (selectedLabelId) {
      await assignLabelToMarker(markerId, selectedLabelId);
    } else if (placements[markerId]) {
      await onSubmitEvent(
        "diagram_label",
        { marker_id: markerId, label_id: "" },
        `dl_clear_${markerId}_${Date.now()}`
      );
    }
  };

  const handleVerifyDiagram = async () => {
    if (checking) return;
    setChecking(true);
    const res = await onSubmitEvent(
      "diagram_check",
      { placements },
      `diag_check_${Date.now()}`
    );
    setChecking(false);
    if (res?.feedback?.details) {
      setCheckDetails(res.feedback.details);
    }
  };

  return (
    <div dir={isUrdu ? "rtl" : "ltr"} className={`space-y-4 ${isUrdu ? "urdu-text" : ""}`}>
      {/* DIGITAL SCIENCE STUDIO BOARD (Exact Template Image 5 — Top Navy LABELS Bank + Crisp Diagram Board!) */}
      <div className="overflow-hidden rounded-[28px] border-2 border-[#CBD5E1] bg-white shadow-lg">
        {/* Top Navy LABELS Header & Draggable/Tappable Label Bank */}
        <div className="bg-gradient-to-r from-[#163A63] via-[#1E4B7E] to-[#2547C7] px-5 py-4 text-white">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-heading text-sm font-black uppercase tracking-widest text-white">
                {isUrdu ? "لیبل بینک (LABELS)" : "LABELS — DIGITAL SCIENCE BOARD"}
              </h2>
              <p className="text-xs font-semibold text-[#BFDBFE]">
                {isUrdu
                  ? "لیبل منتخب کریں یا کھینچیں اور ڈایاگرام کے درست نمبر والے باکس میں رکھیں۔"
                  : "Drag and drop all labels into the numbered boxes — or tap a label then tap a box!"}
              </p>
            </div>
            <span dir="ltr" className="rounded-full bg-white/15 px-3 py-1 text-xs font-black text-white">
              {Object.keys(placements).length} / {markers.length} Placed
            </span>
          </div>

          <div className="mt-3.5 flex flex-wrap gap-2">
            {labelTray.map((lbl) => {
              const isSelected = selectedLabelId === lbl.label_id;
              const isUsed = usedLabelIds.has(lbl.label_id);
              return (
                <button
                  key={lbl.label_id}
                  type="button"
                  draggable={!checked}
                  disabled={checked}
                  onDragStart={(e) => {
                    setDraggingLabelId(lbl.label_id);
                    e.dataTransfer.setData("text/plain", lbl.label_id);
                  }}
                  onClick={() =>
                    setSelectedLabelId((prev) =>
                      prev === lbl.label_id ? null : lbl.label_id
                    )
                  }
                  className={`rounded-xl border-2 px-3.5 py-2 text-xs font-black shadow-sm transition ${
                    isSelected
                      ? "scale-105 border-[#FDE047] bg-[#FACC15] text-[#1E293B]"
                      : isUsed
                        ? "border-[#4ADE80] bg-[#16A34A] text-white"
                        : "border-white/30 bg-white text-[#1E3A8A] hover:border-[#FDE047] hover:bg-[#EFF6FF]"
                  }`}
                >
                  {lbl.text}
                </button>
              );
            })}
          </div>
        </div>

        {/* Crisp Science Diagram Canvas + Numbered Drop Boxes */}
        <div className="grid gap-5 bg-[#F8FAFC] p-5 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <div className="preserve-light-canvas relative mx-auto aspect-[400/260] w-full max-w-2xl overflow-hidden rounded-2xl border-2 border-[#CBD5E1] bg-white shadow-sm">
              <DiagramSvgArtwork diagramKey={diagramKey} />

              {markers.map((m) => {
                const placedId = placements[m.id];
                const placedText = placedId ? labelById[placedId] : null;
                const isHinted = highlightMarkerId === m.id;
                const isVerifiedOk = verifiedMarkers[m.id] === true;
                const isVerifiedBad = checked && verifiedMarkers[m.id] === false;

                return (
                  <button
                    key={m.id}
                    type="button"
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      const dropped = draggingLabelId || e.dataTransfer.getData("text/plain");
                      if (dropped) void assignLabelToMarker(m.id, dropped);
                      setDraggingLabelId(null);
                    }}
                    onClick={() => void handleMarkerClick(m.id)}
                    style={{ left: `${m.x}%`, top: `${m.y}%` }}
                    className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-lg border-2 px-2.5 py-1 text-xs font-black shadow-md transition ${
                      isVerifiedOk
                        ? "border-[#15803D] bg-[#22C55E] text-white"
                        : isVerifiedBad
                          ? "border-[#B91C1C] bg-[#EF4444] text-white"
                          : placedText
                            ? "border-[#1D4ED8] bg-[#2563EB] text-white"
                            : isHinted
                              ? "animate-bounce border-[#D97706] bg-[#FEF08A] text-[#78350F]"
                              : selectedLabelId
                                ? "animate-pulse border-[#2563EB] bg-[#DBEAFE] text-[#1E3A8A]"
                                : "border-[#1E3A8A] bg-white text-[#1E3A8A] hover:scale-110"
                    }`}
                  >
                    <span dir="ltr">#{m.number}</span>
                    {placedText ? (
                      <span className="ml-1 hidden max-w-[115px] truncate sm:inline">
                        {placedText}
                      </span>
                    ) : null}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Structured Drop-Box Checklist Column (Template Image 5!) */}
          <div className="flex flex-col justify-between space-y-3 rounded-2xl border border-[#CBD5E1] bg-white p-4 shadow-2xs">
            <div className="space-y-2.5">
              <p className="text-xs font-black uppercase tracking-wider text-[#163A63]">
                {isUrdu ? "نمبر کے باکسز:" : "Numbered Label Boxes:"}
              </p>
              {markers.map((m) => {
                const placedId = placements[m.id];
                const isOk = verifiedMarkers[m.id] === true;
                const isBad = checked && verifiedMarkers[m.id] === false;
                return (
                  <button
                    key={m.id}
                    type="button"
                    disabled={checked}
                    onClick={() => void handleMarkerClick(m.id)}
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      const dropped = draggingLabelId || e.dataTransfer.getData("text/plain");
                      if (dropped) void assignLabelToMarker(m.id, dropped);
                      setDraggingLabelId(null);
                    }}
                    className={`flex w-full items-center justify-between gap-2 rounded-xl border-2 px-3 py-2.5 text-xs font-extrabold transition ${
                      isOk
                        ? "border-[#22C55E] bg-[#DCFCE7] text-[#14532D]"
                        : isBad
                          ? "border-[#EF4444] bg-[#FEE2E2] text-[#991B1B]"
                          : placedId
                            ? "border-[#2563EB] bg-[#EFF6FF] text-[#1E3A8A]"
                            : selectedLabelId
                              ? "border-dashed border-[#2563EB] bg-[#F8FAFC] text-[#2563EB]"
                              : "border-[#CBD5E1] bg-[#F8FAFC] text-[#64748B] hover:border-[#2563EB]"
                    }`}
                  >
                    <span dir="ltr" className="rounded bg-[#163A63] px-2 py-0.5 font-black text-white">
                      #{m.number}
                    </span>
                    <span className="truncate">
                      {placedId
                        ? labelById[placedId]
                        : selectedLabelId
                          ? isUrdu
                            ? "یہاں ٹیپ کریں"
                            : "Tap to drop here"
                          : isUrdu
                            ? "خالی باکس"
                            : "Empty box"}
                    </span>
                  </button>
                );
              })}
            </div>

            {!checked ? (
              <div className="flex gap-2 pt-2">
                <Button
                  type="button"
                  disabled={checking || Object.keys(placements).length === 0}
                  onClick={() => void handleVerifyDiagram()}
                  className="flex-1 rounded-xl bg-[#2563EB] font-black text-white hover:bg-[#1D4ED8]"
                >
                  <Sparkles className="h-4 w-4" />
                  {isUrdu ? "جانچ کریں" : "Verify Board"}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setSelectedLabelId(null)}
                  className="rounded-xl"
                  aria-label="Clear selection"
                >
                  <RotateCcw className="h-4 w-4" />
                </Button>
              </div>
            ) : (
              <Button
                type="button"
                onClick={onAllComplete}
                className="w-full rounded-xl bg-[#16A34A] font-black text-white hover:bg-[#15803D]"
              >
                {isUrdu ? "اسکور محفوظ کریں" : "Complete & Claim Stars"}
              </Button>
            )}
          </div>
        </div>
      </div>

      {/* Verified Explanations After Check */}
      {checked && (checkDetails.length > 0 || markers.some((m) => m.explanation)) ? (
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <Card className="rounded-[24px] border-2 border-[#CBD5E1] bg-white">
            <CardContent className="space-y-2.5 p-5">
              <h3 className="font-heading text-base font-black text-[#163A63]">
                {isUrdu ? "ڈایاگرام کے حصوں کی وضاحت" : "Verified Diagram Key & Explanations"}
              </h3>
              <div className="grid gap-2.5 sm:grid-cols-2">
                {markers.map((m) => {
                  const detail = checkDetails.find((d) => d.marker_id === m.id);
                  const isOk = detail ? detail.correct : verifiedMarkers[m.id];
                  const labelTxt = detail?.expected_label ?? m.correct_label ?? "";
                  const expTxt = detail?.explanation ?? m.explanation ?? "";
                  return (
                    <div
                      key={m.id}
                      className={`rounded-2xl border-2 p-3 ${
                        isOk
                          ? "border-[#4ADE80] bg-[#DCFCE7]"
                          : "border-[#FCA5A5] bg-[#FEE2E2]"
                      }`}
                    >
                      <div className="flex items-center gap-2 text-xs font-black">
                        {isOk ? (
                          <CheckCircle2 className="h-4 w-4 text-[#15803D]" />
                        ) : (
                          <XCircle className="h-4 w-4 text-[#B91C1C]" />
                        )}
                        <span dir="ltr">#{m.number}</span>
                        <span>{labelTxt}</span>
                      </div>
                      {expTxt ? (
                        <p className="mt-1 text-xs font-medium text-[#1E293B]">{expTxt}</p>
                      ) : null}
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      ) : null}
    </div>
  );
}
