"use client";

import { motion } from "framer-motion";
import {
  Atom,
  BookOpen,
  Calculator,
  Cpu,
  Dna,
  Feather,
  FlaskConical,
  Globe,
  Microscope,
  Sparkles,
  type LucideIcon,
} from "lucide-react";

export type MascotMood = "waving" | "happy" | "thinking" | "cheering" | "encouraging";

interface StudyMascotProps {
  mood?: MascotMood;
  size?: "sm" | "md" | "lg";
  speechBubble?: string;
  compact?: boolean;
  className?: string;
}

const SIZE_PX: Record<"sm" | "md" | "lg", number> = {
  sm: 44,
  md: 72,
  lg: 96,
};

const MOOD_IMAGE: Record<MascotMood, string> = {
  happy: "/images/zuno/zuno-grad.jpg",
  cheering: "/images/zuno/zuno-glasses.jpg",
  waving: "/images/zuno/zuno-waving.jpg",
  thinking: "/images/zuno/zuno-reading.jpg",
  encouraging: "/images/zuno/zuno-kawaii.jpg",
};

const MOOD_RING: Record<MascotMood, string> = {
  happy: "border-[#5B44C6] bg-[#EEEBFF]",
  cheering: "border-[#FBB03B] bg-[#FFF6EA]",
  waving: "border-[#5B44C6] bg-[#EEEBFF]",
  thinking: "border-[#52C072] bg-[#EBF9EF]",
  encouraging: "border-[#E255EA] bg-[#FCEBFF]",
};

/**
 * Zuno — SmartStudy AI's friendly white-and-blue AI robot learning companion.
 */
export function StudyMascot({
  mood = "happy",
  size = "md",
  speechBubble,
  compact = false,
  className = "",
}: StudyMascotProps) {
  const px = SIZE_PX[size];
  const imgSrc = MOOD_IMAGE[mood];
  const ringClass = MOOD_RING[mood];

  return (
    <div className={`inline-flex items-center gap-3 ${className}`}>
      <motion.div
        initial={{ y: 0 }}
        animate={{
          y: mood === "cheering" ? [0, -5, 0] : [0, -2.5, 0],
          rotate: mood === "waving" ? [0, -3, 3, 0] : 0,
        }}
        transition={{
          duration: mood === "cheering" ? 1.5 : 3.0,
          repeat: Infinity,
          ease: "easeInOut",
        }}
        style={{ width: px, height: px }}
        className={`relative shrink-0 overflow-hidden rounded-full border-2 p-0.5 shadow-sm ${ringClass}`}
        aria-label={`Zuno study companion feeling ${mood}`}
      >
        <div className="flex h-full w-full items-center justify-center overflow-hidden rounded-full bg-white">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={imgSrc}
            alt={`Zuno AI mascot (${mood})`}
            className="h-full w-full object-cover object-top"
          />
        </div>
      </motion.div>

      {speechBubble && !compact ? (
        <div className="relative rounded-2xl border border-brand-cream-dark bg-white px-3.5 py-2 text-xs font-semibold text-brand-ink shadow-sm">
          <span className="font-extrabold text-brand-blue">Zuno: </span>
          {speechBubble}
        </div>
      ) : null}
    </div>
  );
}

export const ZunoMascot = StudyMascot;
export const BuddyMascot = StudyMascot;

export interface StudentLevelInfo {
  level: number;
  title: string;
  currentPoints: number;
  nextLevelPoints: number;
  progressPercent: number;
}

const LEVEL_THRESHOLDS: Array<{ level: number; title: string; min: number; max: number }> = [
  { level: 1, title: "Curious Explorer", min: 0, max: 100 },
  { level: 2, title: "Rising Learner", min: 100, max: 250 },
  { level: 3, title: "Concept Achiever", min: 250, max: 500 },
  { level: 4, title: "Board Scholar", min: 500, max: 1000 },
  { level: 5, title: "Syllabus Champion", min: 1000, max: 2000 },
  { level: 6, title: "SmartStudy Master", min: 2000, max: 4000 },
];

export function getStudentLevel(totalPoints: number): StudentLevelInfo {
  const safePts = Math.max(0, totalPoints);
  const tier =
    LEVEL_THRESHOLDS.find((t) => safePts < t.max) ?? LEVEL_THRESHOLDS[LEVEL_THRESHOLDS.length - 1];
  const span = Math.max(1, tier.max - tier.min);
  const progressPercent = Math.min(100, Math.round(((safePts - tier.min) / span) * 100));
  return {
    level: tier.level,
    title: tier.title,
    currentPoints: safePts,
    nextLevelPoints: tier.max,
    progressPercent,
  };
}

export interface SubjectTheme {
  icon: LucideIcon;
  stripClass: string;
  iconBgClass: string;
  iconTextClass: string;
  progressBarClass: string;
}

export function getSubjectTheme(subjectName: string): SubjectTheme {
  const name = subjectName.toLowerCase();
  if (name.includes("physics")) {
    return {
      icon: Atom,
      stripClass: "bg-brand-blue",
      iconBgClass: "bg-brand-blue-soft",
      iconTextClass: "text-brand-blue",
      progressBarClass: "bg-brand-blue",
    };
  }
  if (name.includes("chem")) {
    return {
      icon: FlaskConical,
      stripClass: "bg-brand-coral",
      iconBgClass: "bg-brand-coral-soft",
      iconTextClass: "text-brand-coral",
      progressBarClass: "bg-brand-coral",
    };
  }
  if (name.includes("bio")) {
    return {
      icon: Dna,
      stripClass: "bg-brand-green",
      iconBgClass: "bg-brand-green-soft",
      iconTextClass: "text-brand-green-dark",
      progressBarClass: "bg-brand-green",
    };
  }
  if (name.includes("math")) {
    return {
      icon: Calculator,
      stripClass: "bg-brand-blue",
      iconBgClass: "bg-brand-blue-soft",
      iconTextClass: "text-brand-blue",
      progressBarClass: "bg-brand-blue",
    };
  }
  if (name.includes("computer")) {
    return {
      icon: Cpu,
      stripClass: "bg-brand-coral",
      iconBgClass: "bg-brand-coral-soft",
      iconTextClass: "text-brand-coral",
      progressBarClass: "bg-brand-coral",
    };
  }
  if (name.includes("science")) {
    return {
      icon: Microscope,
      stripClass: "bg-brand-green",
      iconBgClass: "bg-brand-green-soft",
      iconTextClass: "text-brand-green-dark",
      progressBarClass: "bg-brand-green",
    };
  }
  if (name.includes("urdu")) {
    return {
      icon: Feather,
      stripClass: "bg-brand-green",
      iconBgClass: "bg-brand-green-soft",
      iconTextClass: "text-brand-green-dark",
      progressBarClass: "bg-brand-green",
    };
  }
  if (name.includes("social") || name.includes("pakistan")) {
    return {
      icon: Globe,
      stripClass: "bg-brand-coral",
      iconBgClass: "bg-brand-coral-soft",
      iconTextClass: "text-brand-coral",
      progressBarClass: "bg-brand-coral",
    };
  }
  if (name.includes("islam") || name.includes("quran")) {
    return {
      icon: Sparkles,
      stripClass: "bg-brand-green",
      iconBgClass: "bg-brand-green-soft",
      iconTextClass: "text-brand-green-dark",
      progressBarClass: "bg-brand-green",
    };
  }
  return {
    icon: BookOpen,
    stripClass: "bg-brand-blue",
    iconBgClass: "bg-brand-blue-soft",
    iconTextClass: "text-brand-blue",
    progressBarClass: "bg-brand-blue",
  };
}
