"use client";

import { motion } from "framer-motion";
import {
  ArrowLeft,
  BookOpen,
  Bot,
  CheckCircle2,
  Sparkles,
  Trophy,
  Volume2,
} from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { Logo } from "@/components/brand/logo";

export type AuthVariant = "login" | "register" | "forgot" | "admin";

const VARIANT_CONFIG: Record<
  AuthVariant,
  {
    mascotImg: string;
    mascotAlt: string;
    badgeText: string;
    badgeBg: string;
    panelBg: string;
    panelBorder: string;
    bubbleText: string;
    headline: string;
    subtext: string;
    ribbon: string;
    cardBorder: string;
    perks: Array<{ icon: typeof BookOpen; label: string; bg: string; iconColor: string }>;
  }
> = {
  login: {
    mascotImg: "/images/zuno/zuno-waving.jpg",
    mascotAlt: "Zuno AI waving hello",
    badgeText: "Welcome Back, Superstar!",
    badgeBg: "bg-brand-yellow text-brand-ink",
    panelBg: "bg-gradient-to-br from-[#EEEBFF] via-[#FFF6EA] to-[#FCEBFF]",
    panelBorder: "border-[#5B44C6]/20",
    bubbleText: "Hey! I'm Zuno 👋 I saved your books, streak & quizzes!",
    headline: "Jump right back into learning with Zuno.",
    subtext:
      "Sign in to open your PTB digital textbooks, voice-enabled Zuno AI Tutor, weekly planner, FunZone, and book-based quizzes.",
    ribbon: "from-[#5B44C6] via-[#E255EA] to-[#FBB03B]",
    cardBorder: "border-brand-blue/20",
    perks: [
      {
        icon: Volume2,
        label: "Voice Welcome by Name",
        bg: "bg-brand-blue-soft",
        iconColor: "text-brand-blue",
      },
      {
        icon: BookOpen,
        label: "PTB Books & Pairing Schemes",
        bg: "bg-brand-green-soft",
        iconColor: "text-brand-green-dark",
      },
      {
        icon: Bot,
        label: "Zuno — Your AI Companion",
        bg: "bg-brand-yellow-soft",
        iconColor: "text-brand-yellow-dark",
      },
      {
        icon: Trophy,
        label: "Streaks, Badges & Quizzes",
        bg: "bg-brand-coral-soft",
        iconColor: "text-brand-coral",
      },
    ],
  },
  register: {
    mascotImg: "/images/zuno/zuno-grad.jpg",
    mascotAlt: "Happy Zuno AI cheering for new student",
    badgeText: "Free for Class 9 & 10!",
    badgeBg: "bg-brand-coral text-white",
    panelBg: "bg-gradient-to-br from-[#FCEBFF] via-[#FFF6EA] to-[#EBF9EF]",
    panelBorder: "border-[#E255EA]/25",
    bubbleText: "Hey! I'm Zuno 👋 Let's set up your study desk in 60 seconds!",
    headline: "Learn Smarter. Achieve More!",
    subtext:
      "Join Class 9 & 10 students across all 9 Punjab BISE boards with interactive E-Books, FunZone, book-based quizzes in Urdu & English, and Zuno AI.",
    ribbon: "from-[#E255EA] via-[#FBB03B] to-[#5B44C6]",
    cardBorder: "border-brand-coral/25",
    perks: [
      {
        icon: Sparkles,
        label: "100% Free Student Account",
        bg: "bg-brand-yellow-soft",
        iconColor: "text-brand-yellow-dark",
      },
      {
        icon: BookOpen,
        label: "All 9 Punjab BISE Boards",
        bg: "bg-brand-blue-soft",
        iconColor: "text-brand-blue",
      },
      {
        icon: Bot,
        label: "English, Roman Urdu & اردو",
        bg: "bg-brand-green-soft",
        iconColor: "text-brand-green-dark",
      },
      {
        icon: Trophy,
        label: "Earn Badges & Daily Streaks",
        bg: "bg-brand-coral-soft",
        iconColor: "text-brand-coral",
      },
    ],
  },
  forgot: {
    mascotImg: "/images/zuno/zuno-glasses.jpg",
    mascotAlt: "Zuno AI wearing glasses to help reset password",
    badgeText: "Quick Account Recovery",
    badgeBg: "bg-brand-blue-soft text-brand-blue",
    panelBg: "bg-gradient-to-br from-[#E4F1E7] via-[#E8F0FF] to-[#FFF1BD]",
    panelBorder: "border-[#718875]/30",
    bubbleText: "No worries! Even geniuses forget passwords — let's fix it!",
    headline: "Back to your books in a few seconds.",
    subtext:
      "Enter your email address and we'll help you securely reset your password so you never lose your study streak.",
    ribbon: "from-[#718875] via-[#2547C7] to-[#F5C443]",
    cardBorder: "border-brand-green/30",
    perks: [
      {
        icon: CheckCircle2,
        label: "Safe Encrypted Reset Flow",
        bg: "bg-brand-green-soft",
        iconColor: "text-brand-green-dark",
      },
      {
        icon: Trophy,
        label: "Your Streaks Stay Saved",
        bg: "bg-brand-yellow-soft",
        iconColor: "text-brand-yellow-dark",
      },
    ],
  },
  admin: {
    mascotImg: "/images/zuno/zuno-reading.jpg",
    mascotAlt: "Zuno AI reading textbook for Admin CMS",
    badgeText: "Admin Content Studio",
    badgeBg: "bg-brand-coral-soft text-brand-coral-dark",
    panelBg: "bg-gradient-to-br from-[#FFE5DF] via-[#E8F0FF] to-[#F3F0E8]",
    panelBorder: "border-brand-coral/30",
    bubbleText: "Authorized Portal — manage Punjab textbooks, papers & RAG!",
    headline: "SmartStudy AI Administration & CMS.",
    subtext:
      "Upload verified textbooks, past papers, model papers, pairing schemes, and oversee RAG knowledge indexing across all Punjab boards.",
    ribbon: "from-[#E65B45] via-[#2547C7] to-[#1D3AA8]",
    cardBorder: "border-brand-coral/30",
    perks: [
      {
        icon: BookOpen,
        label: "Bulk CSV + PDF Uploads",
        bg: "bg-brand-blue-soft",
        iconColor: "text-brand-blue",
      },
      {
        icon: Bot,
        label: "RAG Indexing & Review Queue",
        bg: "bg-brand-green-soft",
        iconColor: "text-brand-green-dark",
      },
    ],
  },
};

export function AuthShell({
  variant,
  title,
  description,
  subtitle,
  children,
}: {
  variant: AuthVariant;
  title: string;
  description: string;
  subtitle?: string;
  children: ReactNode;
}) {
  const cfg = VARIANT_CONFIG[variant];

  return (
    <div className="relative flex min-h-screen flex-col justify-center overflow-x-hidden bg-brand-cream px-4 py-6 sm:px-6 sm:py-10">
      {/* Soft Decorative Pastel Background Blobs */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 overflow-hidden"
      >
        <div className="absolute -left-24 -top-24 h-80 w-80 rounded-full bg-[#E8F0FF] opacity-80 blur-3xl" />
        <div className="absolute -right-20 top-12 h-72 w-72 rounded-full bg-[#FFE5DF] opacity-80 blur-3xl" />
        <div className="absolute bottom-0 left-1/3 h-72 w-72 rounded-full bg-[#FFF1BD] opacity-75 blur-3xl" />
        <div className="absolute -bottom-16 right-1/4 h-64 w-64 rounded-full bg-[#E4F1E7] opacity-80 blur-3xl" />
      </div>

      <div className="relative z-10 mx-auto w-full max-w-5xl space-y-5">
        {/* Top Bar with Back Home Link & Logo */}
        <div className="flex items-center justify-between gap-3">
          <Logo href="/" size="md" subtitle={subtitle} />
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 rounded-full border border-brand-cream-dark bg-white/90 px-3.5 py-2 text-xs font-extrabold text-brand-ink shadow-xs transition hover:-translate-y-0.5 hover:border-brand-blue hover:text-brand-blue"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Home
          </Link>
        </div>

        {/* Main Split Container */}
        <div className="grid items-stretch gap-6 lg:grid-cols-12">
          {/* Left Colorful Buddie Showcase Panel (Desktop Full + Mobile Cute Banner) */}
          <div
            className={`relative flex flex-col justify-between overflow-hidden rounded-[2rem] border-2 ${cfg.panelBorder} ${cfg.panelBg} p-5 shadow-soft sm:p-7 lg:col-span-6`}
          >
            {/* Floating Cute Sparkle Dots */}
            <span
              aria-hidden="true"
              className="pointer-events-none absolute right-5 top-5 flex h-10 w-10 items-center justify-center rounded-2xl bg-white/80 text-lg shadow-sm"
            >
              ✨
            </span>

            <div className="space-y-4">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1 text-xs font-extrabold shadow-xs ${cfg.badgeBg}`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                {cfg.badgeText}
              </span>

              {/* Cute Buddie Mascot + Speech Bubble */}
              <div className="flex items-center gap-4 pt-1">
                <motion.div
                  animate={{ y: [0, -6, 0], rotate: [0, -2, 2, 0] }}
                  transition={{ repeat: Infinity, duration: 3.2, ease: "easeInOut" }}
                  className="relative h-20 w-20 shrink-0 overflow-hidden rounded-3xl border-4 border-white bg-white shadow-soft sm:h-28 sm:w-28"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={cfg.mascotImg}
                    alt={cfg.mascotAlt}
                    className="h-full w-full object-cover object-top"
                  />
                </motion.div>

                <div className="relative rounded-2xl rounded-tl-sm border border-white/80 bg-white/95 px-4 py-3 shadow-sm">
                  <p className="text-[11px] font-extrabold uppercase tracking-wider text-brand-blue">
                    Zuno says:
                  </p>
                  <p className="mt-0.5 text-xs font-bold leading-snug text-brand-ink sm:text-sm">
                    &ldquo;{cfg.bubbleText}&rdquo;
                  </p>
                </div>
              </div>

              <div className="hidden space-y-2 pt-2 lg:block">
                <h2 className="font-heading text-2xl font-extrabold leading-tight text-brand-ink xl:text-3xl">
                  {cfg.headline}
                </h2>
                <p className="text-sm leading-relaxed text-brand-ink/80">{cfg.subtext}</p>
              </div>
            </div>

            {/* Colorful Pastel Feature Pills (Visible on md/lg) */}
            <div className="mt-5 hidden grid-cols-2 gap-2.5 sm:grid">
              {cfg.perks.map((perk) => {
                const Icon = perk.icon;
                return (
                  <div
                    key={perk.label}
                    className="flex items-center gap-2.5 rounded-2xl border border-white/80 bg-white/90 px-3 py-2.5 shadow-xs"
                  >
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl ${perk.bg}`}
                    >
                      <Icon className={`h-4 w-4 ${perk.iconColor}`} />
                    </span>
                    <span className="text-xs font-extrabold leading-tight text-brand-ink">
                      {perk.label}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right Form Card with Colorful Pastel Top Ribbon */}
          <div
            className={`relative overflow-hidden rounded-[2rem] border-2 ${cfg.cardBorder} bg-white shadow-soft lg:col-span-6`}
          >
            <div className={`h-2.5 w-full bg-gradient-to-r ${cfg.ribbon}`} />
            <div className="p-6 sm:p-8">
              <div className="mb-6 text-center sm:text-left">
                <h1 className="font-heading text-2xl font-extrabold tracking-tight text-brand-ink sm:text-3xl">
                  {title}
                </h1>
                <p className="mt-1 text-sm text-brand-muted">{description}</p>
              </div>
              {children}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
