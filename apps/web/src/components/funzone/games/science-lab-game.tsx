"use client";

import { motion } from "framer-motion";
import {
  CheckCircle2,
  FlaskConical,
  RotateCcw,
  Sparkles,
  Wrench,
  XCircle,
} from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { FunZoneEventResponse, FunZoneSessionState } from "@/lib/funzone-api";

interface ScienceLabGameProps {
  session: FunZoneSessionState;
  onSubmitEvent: (
    eventType: "simulation_step" | "answer",
    payload: Record<string, unknown>,
    eventKey: string
  ) => Promise<FunZoneEventResponse | null>;
  onAllComplete: () => void;
}

const EQUIPMENT_BY_EXPERIMENT: Record<string, Array<{ icon: string; name: string }>> = {
  circuit_builder: [
    { icon: "🔋", name: "DC Battery" },
    { icon: "💡", name: "Light Bulb" },
    { icon: "⚡", name: "Resistor (Ω)" },
    { icon: "🔌", name: "Switch Key" },
    { icon: "📟", name: "Ammeter" },
  ],
  states_of_matter: [
    { icon: "🔥", name: "Heat Burner" },
    { icon: "❄️", name: "Ice Cooler" },
    { icon: "🌡️", name: "Thermometer" },
    { icon: "💧", name: "H₂O Chamber" },
  ],
  magnet_explorer: [
    { icon: "🧲", name: "Bar Magnets" },
    { icon: "🔩", name: "Iron & Steel" },
    { icon: "📏", name: "Distance Scale" },
  ],
  plant_growth: [
    { icon: "☀️", name: "Sun Lamp" },
    { icon: "💧", name: "Water Tank" },
    { icon: "🫧", name: "CO₂ Supply" },
  ],
  microscope_explorer: [
    { icon: "🔬", name: "4×/10×/40× Lens" },
    { icon: "🎚️", name: "Focus Knob" },
    { icon: "🧫", name: "Cell Slides" },
  ],
  acid_base_lab: [
    { icon: "🍋", name: "Acid Dropper" },
    { icon: "🧪", name: "Base Dropper" },
    { icon: "🌈", name: "pH Meter" },
  ],
};

export function ScienceLabGame({
  session,
  onSubmitEvent,
  onAllComplete,
}: ScienceLabGameProps) {
  const isUrdu = session.content_language === "urdu";
  const experimentKey: string = session.game_state.experiment_key ?? "circuit_builder";
  const objectives: string[] = session.game_state.objectives ?? [];
  const assessment = session.game_state.assessment ?? { prompt: "", options: [] };

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const controls: Record<string, any> = session.progress_state.controls ?? {};
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const sim: Record<string, any> = session.progress_state.simulation ?? {};
  const assessmentAnswered = Boolean(session.progress_state.assessment_answered);

  const [running, setRunning] = useState(false);
  const [assessFeedback, setAssessFeedback] = useState<{
    correct: boolean;
    correctAnswer: string;
    explanation: string;
  } | null>(null);

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const updateControls = async (patch: Record<string, any>) => {
    if (running) return;
    setRunning(true);
    const nextControls = { ...controls, ...patch };
    await onSubmitEvent(
      "simulation_step",
      { controls: nextControls },
      `lab_${experimentKey}_${Date.now()}`
    );
    setRunning(false);
  };

  const resetExperiment = async () => {
    const defaults: Record<string, Record<string, unknown>> = {
      circuit_builder: { voltage: 6, resistance: 3, switch_closed: false },
      magnet_explorer: { left_pole: "N", right_pole: "S", distance_cm: 4, material: "iron" },
      plant_growth: { sunlight: 70, water: 65, co2: 65 },
      states_of_matter: { temperature_c: 25 },
      microscope_explorer: { objective: 10, focus: 40, specimen: "onion_cell" },
      acid_base_lab: { acid_drops: 0, base_drops: 0 },
    };
    await updateControls(defaults[experimentKey] ?? {});
  };

  const handleAssessmentAnswer = async (option: string) => {
    if (assessmentAnswered || running) return;
    setRunning(true);
    const res = await onSubmitEvent(
      "answer",
      { answer: option },
      `lab_assess_${experimentKey}`
    );
    setRunning(false);
    if (res) {
      setAssessFeedback({
        correct: Boolean(res.is_correct),
        correctAnswer: String(res.feedback?.correct_answer ?? ""),
        explanation: String(res.feedback?.explanation ?? ""),
      });
    }
  };

  const observationText = isUrdu
    ? sim.observation_ur ?? ""
    : sim.observation_en ?? "";
  const equipment = EQUIPMENT_BY_EXPERIMENT[experimentKey] ?? EQUIPMENT_BY_EXPERIMENT.circuit_builder;

  return (
    <div dir={isUrdu ? "rtl" : "ltr"} className={`space-y-5 ${isUrdu ? "urdu-text" : ""}`}>
      {/* 3-PANEL INTERACTIVE LABORATORY WORKBENCH (Exact Template Image 8!) */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* LEFT SHELF: Equipment & Experiment Components */}
        <div className="rounded-[26px] border-2 border-[#CBD5E1] bg-gradient-to-b from-[#F1F5F9] to-white p-3.5 shadow-sm lg:col-span-2">
          <p className="flex items-center gap-1.5 text-[11px] font-black uppercase tracking-wider text-[#334155]">
            <Wrench className="h-3.5 w-3.5 text-[#2563EB]" />
            {isUrdu ? "آلات (Lab Kit)" : "Equipment"}
          </p>
          <div className="mt-3 grid grid-cols-3 gap-2 lg:grid-cols-1">
            {equipment.map((eq) => (
              <div
                key={eq.name}
                className="flex flex-col items-center justify-center rounded-2xl border border-[#CBD5E1] bg-white px-2 py-2.5 text-center shadow-2xs"
              >
                <span className="text-xl">{eq.icon}</span>
                <span className="mt-1 text-[10px] font-extrabold text-[#334155]">{eq.name}</span>
              </div>
            ))}
          </div>
        </div>

        {/* CENTER WORKSPACE: PhET-Style Live Experiment Canvas */}
        <Card className="rounded-[28px] border-2 border-[#93C5FD] bg-white shadow-lg lg:col-span-7">
          <CardContent className="space-y-4 p-4 sm:p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Badge variant="blue">
                <FlaskConical className="mr-1 inline h-3.5 w-3.5" />
                {isUrdu ? "انٹرایکٹو ورچوئل لیب" : "Interactive Lab Workspace"}
              </Badge>
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => void resetExperiment()}
                className="rounded-xl font-extrabold"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                {isUrdu ? "ری سیٹ" : "Reset"}
              </Button>
            </div>

            {/* 1. PhET-STYLE CIRCUIT BUILDER (Template Image 8 Center!) */}
            {experimentKey === "circuit_builder" ? (
              <div className="space-y-4">
                <div dir="ltr" className="relative overflow-hidden rounded-3xl border-2 border-[#60A5FA] bg-[#9BB8FF] p-4 shadow-inner">
                  <svg viewBox="0 0 420 220" className="h-52 w-full" role="img" aria-label="Interactive DC Circuit Board">
                    {/* Copper wire rectangle */}
                    <rect x="60" y="58" width="260" height="122" rx="16" fill="none" stroke="#B45309" strokeWidth="8" />
                    {/* Animated flowing electrons when switch CLOSED */}
                    {sim.switch_closed ? (
                      <rect
                        x="60"
                        y="58"
                        width="260"
                        height="122"
                        rx="16"
                        fill="none"
                        stroke="#38BDF8"
                        strokeWidth="4"
                        strokeDasharray="6 14"
                      >
                        <animate attributeName="stroke-dashoffset" from="40" to="0" dur="0.9s" repeatCount="indefinite" />
                      </rect>
                    ) : null}

                    {/* Glowing Light Bulb on top */}
                    {sim.switch_closed ? (
                      <g stroke="#FEF08A" strokeWidth="3" strokeLinecap="round" opacity={Math.max(0.35, (sim.bulb_brightness_pct || 40) / 100)}>
                        <line x1="190" y1="8" x2="190" y2="24" />
                        <line x1="150" y1="22" x2="164" y2="34" />
                        <line x1="230" y1="22" x2="216" y2="34" />
                        <line x1="138" y1="54" x2="154" y2="54" />
                        <line x1="242" y1="54" x2="226" y2="54" />
                      </g>
                    ) : null}
                    <circle
                      cx="190"
                      cy="54"
                      r="22"
                      fill={sim.switch_closed ? "#FEF08A" : "#E2E8F0"}
                      stroke="#475569"
                      strokeWidth="3"
                    />
                    <path d="M182 54 Q190 42 198 54" stroke="#B45309" strokeWidth="2.5" fill="none" />

                    {/* Battery on bottom */}
                    <rect x="145" y="164" width="90" height="30" rx="6" fill="#1E293B" stroke="#F59E0B" strokeWidth="2.5" />
                    <rect x="214" y="164" width="21" height="30" rx="4" fill="#F59E0B" />
                    <text x="180" y="183" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">
                      {sim.voltage_v ?? 6}V
                    </text>

                    {/* Resistor on left */}
                    <rect x="44" y="96" width="32" height="48" rx="6" fill="#FDE68A" stroke="#78350F" strokeWidth="2.5" />
                    <text x="60" y="124" textAnchor="middle" fontSize="11" fontWeight="900" fill="#78350F">
                      {sim.resistance_ohm ?? 3}Ω
                    </text>

                    {/* Yellow Digital Multimeter on right (Exact Image 8 center!) */}
                    <rect x="332" y="70" width="78" height="106" rx="12" fill="#F59E0B" stroke="#78350F" strokeWidth="3" />
                    <rect x="342" y="84" width="58" height="36" rx="5" fill="#FEFCE8" stroke="#78350F" strokeWidth="2" />
                    <text x="371" y="100" textAnchor="middle" fontSize="9" fontWeight="800" fill="#475569">CURRENT</text>
                    <text x="371" y="114" textAnchor="middle" fontSize="13" fontWeight="900" fill="#15803D">
                      {sim.current_a ?? 0} A
                    </text>
                    <text x="371" y="142" textAnchor="middle" fontSize="10" fontWeight="900" fill="#451A03">
                      {sim.power_w ?? 0} W
                    </text>
                    <circle cx="371" cy="160" r="8" fill="#1E293B" />
                  </svg>
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-3">
                    <p className="text-xs font-black">{isUrdu ? "سوئچ (Switch)" : "Circuit Switch"}</p>
                    <Button
                      type="button"
                      size="sm"
                      onClick={() => void updateControls({ switch_closed: !controls.switch_closed })}
                      className={`mt-2 w-full rounded-xl font-black ${
                        controls.switch_closed ? "bg-[#16A34A] text-white" : "bg-[#DC2626] text-white"
                      }`}
                    >
                      {controls.switch_closed
                        ? isUrdu
                          ? "بند / ON"
                          : "CLOSED (ON)"
                        : isUrdu
                          ? "کھلا / OFF"
                          : "OPEN (OFF)"}
                    </Button>
                  </div>
                  <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-3">
                    <label className="text-xs font-black">
                      {isUrdu ? "وولٹیج" : "Voltage"}: <span dir="ltr">{controls.voltage ?? 6} V</span>
                    </label>
                    <input
                      type="range"
                      min={3}
                      max={15}
                      step={3}
                      value={controls.voltage ?? 6}
                      onChange={(e) => void updateControls({ voltage: Number(e.target.value) })}
                      className="mt-2 w-full accent-[#2563EB]"
                    />
                  </div>
                  <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-3">
                    <label className="text-xs font-black">
                      {isUrdu ? "مزاحمت" : "Resistance"}: <span dir="ltr">{controls.resistance ?? 3} Ω</span>
                    </label>
                    <input
                      type="range"
                      min={1}
                      max={10}
                      step={1}
                      value={controls.resistance ?? 3}
                      onChange={(e) => void updateControls({ resistance: Number(e.target.value) })}
                      className="mt-2 w-full accent-[#7C3AED]"
                    />
                  </div>
                </div>
              </div>
            ) : null}

            {/* 2. PhET-STYLE DARK THERMAL CHAMBER FOR STATES OF MATTER (Template Image 8 Right!) */}
            {experimentKey === "states_of_matter" ? (
              <div className="space-y-4">
                <div dir="ltr" className="relative flex flex-col items-center rounded-3xl border-2 border-[#334155] bg-[#0B0F1A] p-5 text-white shadow-inner">
                  <div className="flex w-full items-center justify-around gap-4">
                    {/* Mercury Thermometer */}
                    <div className="flex flex-col items-center gap-1">
                      <span className="rounded bg-[#1E293B] px-2 py-0.5 font-mono text-xs font-black text-[#38BDF8]">
                        {sim.temperature_c ?? 25}°C
                      </span>
                      <div className="relative h-28 w-4 overflow-hidden rounded-full border-2 border-white/60 bg-[#1E293B]">
                        <div
                          className="absolute bottom-0 w-full bg-[#EF4444] transition-all duration-300"
                          style={{
                            height: `${Math.max(10, Math.min(100, (((sim.temperature_c ?? 25) + 20) / 150) * 100))}%`,
                          }}
                        />
                      </div>
                    </div>

                    {/* Steel Particle Chamber */}
                    <div className="flex flex-col items-center">
                      <div className="flex h-36 w-44 flex-wrap items-center justify-center gap-2.5 rounded-xl border-4 border-[#64748B] bg-[#111827] p-3 shadow-inner">
                        {Array.from({ length: 12 }).map((_, i) => (
                          <motion.span
                            key={i}
                            animate={
                              sim.state === "gas"
                                ? { y: [0, -14, 4, 0], x: [0, i % 2 === 0 ? 8 : -8, 0] }
                                : sim.state === "liquid"
                                  ? { y: [0, 4, 0], x: [0, i % 2 === 0 ? 2 : -2, 0] }
                                  : { scale: [1, 1.06, 1] }
                            }
                            transition={{
                              duration: sim.state === "gas" ? 0.55 : sim.state === "liquid" ? 1.3 : 2.1,
                              repeat: Infinity,
                              delay: i * 0.04,
                            }}
                            className="h-4 w-4 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]"
                          />
                        ))}
                      </div>
                      {/* Burner Flame / Ice Bucket underneath */}
                      <div className="mt-2 flex flex-col items-center">
                        <motion.span
                          animate={{ scale: [1, 1.15, 1] }}
                          transition={{ duration: 0.7, repeat: Infinity }}
                          className="text-2xl leading-none"
                        >
                          {(sim.temperature_c ?? 25) >= 60 ? "🔥" : (sim.temperature_c ?? 25) < 0 ? "❄️" : "🌡️"}
                        </motion.span>
                        <span className="mt-1 rounded-full bg-[#1E293B] px-3 py-0.5 text-xs font-black text-[#FDE047]">
                          {isUrdu ? sim.state_ur : sim.state_en}
                        </span>
                      </div>
                    </div>

                    {/* Quick Solid / Liquid / Gas Preset Buttons */}
                    <div className="flex flex-col gap-1.5">
                      {(
                        [
                          [-15, "Solid"],
                          [25, "Liquid"],
                          [120, "Gas"],
                        ] as const
                      ).map(([temp, label]) => (
                        <button
                          key={label}
                          type="button"
                          onClick={() => void updateControls({ temperature_c: temp })}
                          className="rounded-lg border border-[#F5DE93] bg-[#FDE68A] px-3 py-1.5 text-xs font-black text-[#451A03] hover:bg-[#FEF08A]"
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-3.5">
                  <label className="text-xs font-black">
                    {isUrdu ? "درجہ حرارت کنٹرول" : "Heat / Cool Slider"}:{" "}
                    <span dir="ltr">{controls.temperature_c ?? 25}°C</span>
                  </label>
                  <input
                    type="range"
                    min={-20}
                    max={130}
                    step={5}
                    value={controls.temperature_c ?? 25}
                    onChange={(e) => void updateControls({ temperature_c: Number(e.target.value) })}
                    className="mt-1.5 w-full accent-[#EF4444]"
                  />
                </div>
              </div>
            ) : null}

            {/* 3. MAGNET EXPLORER */}
            {experimentKey === "magnet_explorer" ? (
              <div className="space-y-4">
                <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-[#93C5FD] bg-[#DBEAFE] p-5">
                  <div dir="ltr" className="flex flex-wrap items-center justify-center gap-4">
                    <motion.div
                      animate={sim.interaction === "attract" ? { x: [0, 5, 0] } : { x: [0, -6, 0] }}
                      transition={{ duration: 1.4, repeat: Infinity }}
                      className="flex overflow-hidden rounded-xl border-2 border-[#1E293B] font-black text-white shadow-md"
                    >
                      <span className="bg-[#DC2626] px-4 py-2">{controls.left_pole === "N" ? "S" : "N"}</span>
                      <span className="bg-[#2563EB] px-4 py-2">{controls.left_pole ?? "N"}</span>
                    </motion.div>
                    <span className="rounded-full bg-white px-3.5 py-1.5 text-xs font-black text-[#1E3A8A] shadow-sm">
                      {sim.interaction === "attract" ? "⇄ ATTRACT" : "⇎ REPEL"} ({sim.force_units ?? 6.3})
                    </span>
                    <motion.div
                      animate={sim.interaction === "attract" ? { x: [0, -5, 0] } : { x: [0, 6, 0] }}
                      transition={{ duration: 1.4, repeat: Infinity }}
                      className="flex overflow-hidden rounded-xl border-2 border-[#1E293B] font-black text-white shadow-md"
                    >
                      <span className="bg-[#2563EB] px-4 py-2">{controls.right_pole ?? "S"}</span>
                      <span className="bg-[#DC2626] px-4 py-2">{controls.right_pole === "S" ? "N" : "S"}</span>
                    </motion.div>
                  </div>
                  <p className="text-xs font-black text-[#1E293B]">
                    {isUrdu ? "ٹیسٹ مواد:" : "Material:"}{" "}
                    <span className="uppercase text-[#2563EB]">{sim.material ?? "iron"}</span> —{" "}
                    {sim.material_attracted
                      ? isUrdu
                        ? "مقناطیسی کشش!"
                        : "Magnetic (Attracted!)"
                      : isUrdu
                        ? "غیر مقناطیسی"
                        : "Non-Magnetic"}
                  </p>
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() =>
                      void updateControls({
                        left_pole: controls.left_pole === "N" ? "S" : "N",
                      })
                    }
                    className="rounded-2xl font-extrabold"
                  >
                    {isUrdu ? "بایاں قطب بدلیں" : `Flip Pole (${controls.left_pole ?? "N"})`}
                  </Button>
                  <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-2.5">
                    <label className="text-xs font-black">
                      {isUrdu ? "فاصلہ" : "Distance"}: <span dir="ltr">{controls.distance_cm ?? 4} cm</span>
                    </label>
                    <input
                      type="range"
                      min={1}
                      max={10}
                      value={controls.distance_cm ?? 4}
                      onChange={(e) => void updateControls({ distance_cm: Number(e.target.value) })}
                      className="mt-1 w-full accent-[#2563EB]"
                    />
                  </div>
                  <select
                    value={controls.material ?? "iron"}
                    onChange={(e) => void updateControls({ material: e.target.value })}
                    className="rounded-2xl border-2 border-[#CBD5E1] bg-white px-3 py-2 text-xs font-extrabold"
                  >
                    <option value="iron">Iron Nail (لوہا)</option>
                    <option value="steel">Steel Clip (اسٹیل)</option>
                    <option value="copper">Copper Wire (تانبا)</option>
                    <option value="plastic">Plastic Ruler (پلاسٹک)</option>
                  </select>
                </div>
              </div>
            ) : null}

            {/* 4. PLANT GROWTH */}
            {experimentKey === "plant_growth" ? (
              <div className="space-y-4">
                <div className="flex flex-col items-center justify-end rounded-3xl border-2 border-[#86EFAC] bg-gradient-to-b from-[#BAE6FD] via-[#DCFCE7] to-[#BBF7D0] p-5">
                  <div className="flex items-end gap-6">
                    <div className="flex flex-col items-center">
                      <motion.div
                        animate={{ scale: [1, 1.06, 1] }}
                        transition={{ duration: 2, repeat: Infinity }}
                        className="mb-1 text-3xl"
                      >
                        🌿
                      </motion.div>
                      <div
                        className="w-6 rounded-t-full bg-[#16A34A] transition-all duration-500"
                        style={{ height: `${Math.max(24, (sim.plant_height_cm ?? 12) * 3.8)}px` }}
                      />
                      <div className="h-8 w-16 rounded-b-xl bg-[#9A3412]" />
                    </div>
                    <div dir="ltr" className="space-y-1.5 rounded-2xl bg-white/95 p-3.5 text-xs font-black text-[#1E293B] shadow-sm">
                      <p>Photosynthesis: <span className="text-[#15803D]">{sim.photosynthesis_rate_pct ?? 65}%</span></p>
                      <p>O₂ Bubbles: <span className="text-[#2563EB]">{sim.oxygen_bubbles_per_min ?? 6}/min</span></p>
                      <p>Height: <span className="text-[#DC2626]">{sim.plant_height_cm ?? 20} cm</span></p>
                    </div>
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  {(
                    [
                      ["sunlight", isUrdu ? "روشنی" : "Sunlight"],
                      ["water", isUrdu ? "پانی" : "Water"],
                      ["co2", "CO₂"],
                    ] as const
                  ).map(([key, lbl]) => (
                    <div key={key} className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-3">
                      <label className="text-xs font-black">
                        {lbl}: <span dir="ltr">{controls[key] ?? 65}%</span>
                      </label>
                      <input
                        type="range"
                        min={0}
                        max={100}
                        step={5}
                        value={controls[key] ?? 65}
                        onChange={(e) => void updateControls({ [key]: Number(e.target.value) })}
                        className="mt-1.5 w-full accent-[#16A34A]"
                      />
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            {/* 5. MICROSCOPE EXPLORER */}
            {experimentKey === "microscope_explorer" ? (
              <div className="space-y-4">
                <div className="flex flex-col items-center gap-3 rounded-3xl bg-[#0F172A] p-6 text-white">
                  <div
                    className="flex h-36 w-36 items-center justify-center rounded-full border-4 border-[#4ADE80] bg-[#DCFCE7] text-center text-xs font-black text-[#14532D] shadow-lg transition-all"
                    style={{ filter: `blur(${sim.blur_px ?? 3}px)` }}
                  >
                    {controls.specimen === "stomata"
                      ? "Leaf Stomata & Guard Cells"
                      : "Onion Cell Wall & Nucleus"}
                  </div>
                  <p dir="ltr" className="rounded-full bg-white/10 px-3.5 py-1 text-xs font-black text-[#FDE047]">
                    Magnification: {sim.total_magnification ?? 100}×{" "}
                    {sim.is_sharp ? "· SHARP FOCUS ✓" : "· Adjust Focus"}
                  </p>
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="flex gap-1.5">
                    {[4, 10, 40].map((obj) => (
                      <Button
                        key={obj}
                        type="button"
                        size="sm"
                        variant={controls.objective === obj ? "primary" : "outline"}
                        onClick={() => void updateControls({ objective: obj })}
                        className="flex-1 rounded-xl font-black"
                      >
                        {obj}×
                      </Button>
                    ))}
                  </div>
                  <div className="rounded-2xl border border-[#CBD5E1] bg-[#F8FAFC] p-2.5">
                    <label className="text-xs font-black">
                      {isUrdu ? "فوکس" : "Focus"}: <span dir="ltr">{controls.focus ?? 40}</span>
                    </label>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      value={controls.focus ?? 40}
                      onChange={(e) => void updateControls({ focus: Number(e.target.value) })}
                      className="mt-1 w-full accent-[#2563EB]"
                    />
                  </div>
                  <select
                    value={controls.specimen ?? "onion_cell"}
                    onChange={(e) => void updateControls({ specimen: e.target.value })}
                    className="rounded-2xl border-2 border-[#CBD5E1] bg-white px-3 py-2 text-xs font-extrabold"
                  >
                    <option value="onion_cell">Onion Epidermis</option>
                    <option value="stomata">Leaf Stomata</option>
                  </select>
                </div>
              </div>
            ) : null}

            {/* 6. SAFE ACID-BASE INDICATOR LAB */}
            {experimentKey === "acid_base_lab" ? (
              <div className="space-y-4">
                <div className="flex flex-col items-center gap-3 rounded-3xl border-2 border-[#CBD5E1] bg-[#F8FAFC] p-6">
                  <motion.div
                    animate={{ scale: [1, 1.03, 1] }}
                    transition={{ duration: 2, repeat: Infinity }}
                    className="flex h-32 w-32 items-center justify-center rounded-b-[36px] rounded-t-xl border-4 border-[#334155]/25 text-white shadow-md transition-colors duration-300"
                    style={{ backgroundColor: sim.indicator_color ?? "#16A34A" }}
                  >
                    <span dir="ltr" className="text-xl font-black">
                      pH {sim.ph ?? 7}
                    </span>
                  </motion.div>
                  <p className="font-heading text-sm font-black text-[#1E293B]">
                    {isUrdu ? sim.nature_ur : sim.nature_en}
                  </p>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl border border-[#FCA5A5] bg-[#FEE2E2]/80 p-3">
                    <label className="text-xs font-black text-[#991B1B]">
                      {isUrdu ? "لیموں کا رس (تیزاب)" : "Acid Drops"}:{" "}
                      <span dir="ltr">{controls.acid_drops ?? 0}</span>
                    </label>
                    <input
                      type="range"
                      min={0}
                      max={10}
                      value={controls.acid_drops ?? 0}
                      onChange={(e) => void updateControls({ acid_drops: Number(e.target.value) })}
                      className="mt-1.5 w-full accent-[#DC2626]"
                    />
                  </div>
                  <div className="rounded-2xl border border-[#93C5FD] bg-[#DBEAFE]/80 p-3">
                    <label className="text-xs font-black text-[#1E40AF]">
                      {isUrdu ? "بیکنگ سوڈا (اساس)" : "Base Drops"}:{" "}
                      <span dir="ltr">{controls.base_drops ?? 0}</span>
                    </label>
                    <input
                      type="range"
                      min={0}
                      max={10}
                      value={controls.base_drops ?? 0}
                      onChange={(e) => void updateControls({ base_drops: Number(e.target.value) })}
                      className="mt-1.5 w-full accent-[#2563EB]"
                    />
                  </div>
                </div>
              </div>
            ) : null}

            {/* Live Observation Telemetry */}
            {observationText ? (
              <div className="rounded-2xl border-2 border-[#BFDBFE] bg-[#EFF6FF] p-3.5 text-xs font-extrabold text-[#1E3A8A]">
                <Sparkles className="mr-1.5 inline h-4 w-4 text-[#2563EB]" />
                {observationText}
              </div>
            ) : null}
          </CardContent>
        </Card>

        {/* RIGHT PANEL: Objectives & Lab Observation Checkpoint */}
        <div className="space-y-4 lg:col-span-3">
          <Card className="rounded-[24px] border-2 border-[#86EFAC] bg-[#F0FDF4]">
            <CardContent className="space-y-2 p-4">
              <h3 className="font-heading text-xs font-black uppercase tracking-wider text-[#15803D]">
                {isUrdu ? "تجربے کے مقاصد" : "Lab Objectives"}
              </h3>
              <ul className="space-y-1.5 text-xs font-bold text-[#1E293B]">
                {objectives.map((obj, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="text-[#16A34A]">✓</span>
                    <span>{obj}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card className="rounded-[24px] border-2 border-[#C4B5FD] bg-gradient-to-b from-[#F5F3FF] to-white shadow-sm">
            <CardContent className="space-y-3 p-4">
              <h3 className="font-heading text-xs font-black uppercase tracking-wider text-[#5B21B6]">
                {isUrdu ? "لیب سوال" : "Lab Checkpoint"}
              </h3>
              <p className="text-xs font-extrabold leading-relaxed text-[#1E293B]">
                {assessment.prompt}
              </p>
              <div className="space-y-2">
                {(assessment.options ?? []).map((opt: string, i: number) => (
                  <button
                    key={`${opt}-${i}`}
                    type="button"
                    disabled={assessmentAnswered || running}
                    onClick={() => void handleAssessmentAnswer(opt)}
                    className="w-full rounded-xl border-2 border-[#DDD6FE] bg-white px-3 py-2 text-left text-xs font-black text-[#1E293B] shadow-2xs transition hover:border-[#6D28D9] hover:bg-[#EDE9FE] disabled:opacity-70"
                  >
                    {opt}
                  </button>
                ))}
              </div>

              {assessFeedback ? (
                <div
                  className={`space-y-1.5 rounded-2xl border-2 p-3 text-xs font-extrabold ${
                    assessFeedback.correct
                      ? "border-[#22C55E] bg-[#DCFCE7] text-[#14532D]"
                      : "border-[#EF4444] bg-[#FEE2E2] text-[#991B1B]"
                  }`}
                >
                  <div className="flex items-center gap-1.5">
                    {assessFeedback.correct ? (
                      <CheckCircle2 className="h-4 w-4" />
                    ) : (
                      <XCircle className="h-4 w-4" />
                    )}
                    <span>
                      {assessFeedback.correct
                        ? isUrdu
                          ? "درست مشاہدہ!"
                          : "Correct!"
                        : isUrdu
                          ? `درست جواب: ${assessFeedback.correctAnswer}`
                          : `Answer: ${assessFeedback.correctAnswer}`}
                    </span>
                  </div>
                  <p className="font-semibold text-[#1E293B]">{assessFeedback.explanation}</p>
                  <Button
                    type="button"
                    size="sm"
                    onClick={onAllComplete}
                    className="mt-1 w-full rounded-xl bg-[#2563EB] font-black"
                  >
                    {isUrdu ? "لیب مکمل کریں" : "Complete Lab"}
                  </Button>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
