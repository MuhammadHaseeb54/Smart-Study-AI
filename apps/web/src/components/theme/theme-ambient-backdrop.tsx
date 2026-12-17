"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";

import { useThemeStore } from "@/store/theme-store";

export function ThemeAmbientBackdrop() {
  const mode = useThemeStore((s) => s.mode);
  const reduceMotion = useReducedMotion();

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
    >
      <AnimatePresence mode="wait">
        {mode === "colorful" ? (
          <motion.div
            key="ambient-colorful"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.45 }}
            className="absolute inset-0"
          >
            <div
              className={`absolute -left-20 -top-20 h-80 w-80 rounded-full bg-[#E9D5FF]/55 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float"
              }`}
            />
            <div
              className={`absolute right-[-5rem] top-1/4 h-96 w-96 rounded-full bg-[#FFE4C4]/55 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-delayed"
              }`}
            />
            <div
              className={`absolute bottom-[-6rem] left-1/3 h-80 w-80 rounded-full bg-[#C7F5DA]/55 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-slow"
              }`}
            />
            <div
              className={`absolute bottom-10 right-1/4 h-64 w-64 rounded-full bg-[#FBCFE8]/45 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float"
              }`}
            />
          </motion.div>
        ) : null}

        {mode === "dark" ? (
          <motion.div
            key="ambient-dark"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.45 }}
            className="absolute inset-0"
          >
            <div
              className={`absolute -left-24 top-0 h-96 w-96 rounded-full bg-[#4F46E5]/20 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float"
              }`}
            />
            <div
              className={`absolute right-[-4rem] top-1/3 h-80 w-80 rounded-full bg-[#C026D3]/15 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-delayed"
              }`}
            />
            <div
              className={`absolute bottom-[-5rem] left-1/3 h-80 w-80 rounded-full bg-[#06B6D4]/15 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-slow"
              }`}
            />
            {/* Subtle twinkling stars */}
            <span className="animate-twinkle absolute left-[18%] top-[22%] h-1.5 w-1.5 rounded-full bg-indigo-200/70" />
            <span className="animate-twinkle-delayed absolute left-[72%] top-[16%] h-1 w-1 rounded-full bg-cyan-200/75" />
            <span className="animate-twinkle absolute left-[46%] top-[68%] h-1.5 w-1.5 rounded-full bg-fuchsia-200/65" />
            <span className="animate-twinkle-delayed absolute left-[84%] top-[62%] h-1 w-1 rounded-full bg-amber-200/70" />
          </motion.div>
        ) : null}

        {mode === "light" ? (
          <motion.div
            key="ambient-light"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.45 }}
            className="absolute inset-0"
          >
            <div
              className={`absolute -right-24 -top-24 h-80 w-80 rounded-full bg-[#FFF1BD]/50 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-slow"
              }`}
            />
            <div
              className={`absolute bottom-[-6rem] left-[-4rem] h-72 w-72 rounded-full bg-[#E8F0FF]/45 blur-3xl ${
                reduceMotion ? "" : "animate-orb-float-delayed"
              }`}
            />
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
