"use client";

import { motion, useReducedMotion } from "framer-motion";
import { Moon, Palette, Sun } from "lucide-react";
import { useId } from "react";

import { type AppThemeMode, useThemeStore } from "@/store/theme-store";

const OPTIONS: Array<{
  value: AppThemeMode;
  label: string;
  icon: typeof Sun;
  pillClass: string;
  activeTextClass: string;
}> = [
  {
    value: "light",
    label: "Light",
    icon: Sun,
    pillClass: "bg-[#FFF2C2] ring-1 ring-[#F5DE93] shadow-xs",
    activeTextClass: "text-[#7A5400]",
  },
  {
    value: "dark",
    label: "Dark",
    icon: Moon,
    pillClass: "bg-[#1E2448] ring-1 ring-[#60A5FA]/50 shadow-xs",
    activeTextClass: "text-[#BAE6FD]",
  },
  {
    value: "colorful",
    label: "Colorful",
    icon: Palette,
    pillClass:
      "bg-gradient-to-r from-[#5B44C6] via-[#E255EA] to-[#FBB03B] shadow-xs",
    activeTextClass: "text-white",
  },
];

export function ThemeSwitcher({
  compact = false,
  className = "",
}: {
  compact?: boolean;
  className?: string;
}) {
  const mode = useThemeStore((s) => s.mode);
  const setMode = useThemeStore((s) => s.setMode);
  const reduceMotion = useReducedMotion();
  const groupId = useId();

  return (
    <div
      role="group"
      aria-label="Theme Mode"
      className={`theme-switcher inline-flex items-center gap-0.5 rounded-full border border-brand-cream-dark bg-white/90 p-0.5 shadow-2xs backdrop-blur ${className}`}
    >
      {OPTIONS.map((opt) => {
        const Icon = opt.icon;
        const active = mode === opt.value;
        return (
          <motion.button
            key={opt.value}
            type="button"
            onClick={() => setMode(opt.value)}
            aria-pressed={active}
            title={`${opt.label} mode`}
            whileHover={reduceMotion ? undefined : { scale: 1.04 }}
            whileTap={reduceMotion ? undefined : { scale: 0.94 }}
            className={`relative inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-extrabold transition-colors ${
              active
                ? opt.activeTextClass
                : "text-[#475569] hover:text-[#1F1D36]"
            }`}
          >
            {active ? (
              <motion.span
                layoutId={`theme-pill-${groupId}`}
                transition={
                  reduceMotion
                    ? { duration: 0.01 }
                    : { type: "spring", stiffness: 460, damping: 32 }
                }
                className={`absolute inset-0 rounded-full ${opt.pillClass}`}
              />
            ) : null}
            <motion.span
              className="relative z-10 inline-flex items-center"
              animate={
                reduceMotion || !active
                  ? { rotate: 0, scale: 1 }
                  : opt.value === "light"
                    ? { rotate: [0, 22, 0], scale: [1, 1.15, 1] }
                    : opt.value === "dark"
                      ? { rotate: [0, -18, 0], scale: [1, 1.12, 1] }
                      : { rotate: [0, -12, 12, 0], scale: [1, 1.15, 1] }
              }
              transition={{ duration: 0.45, ease: "easeOut" }}
            >
              <Icon className="h-3.5 w-3.5 shrink-0" />
            </motion.span>
            {!compact ? (
              <span className="relative z-10 hidden sm:inline">{opt.label}</span>
            ) : null}
          </motion.button>
        );
      })}
    </div>
  );
}
