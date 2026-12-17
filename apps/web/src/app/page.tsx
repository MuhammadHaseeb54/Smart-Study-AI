import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Bot,
  CalendarClock,
  ClipboardCheck,
  Gamepad2,
  GraduationCap,
  Sparkles,
} from "lucide-react";

import { ThemeAmbientBackdrop } from "@/components/theme/theme-ambient-backdrop";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { Button } from "@/components/ui/button";

const CORE_FEATURES = [
  {
    title: "Digital Library",
    desc: "PTB Class 9 & 10 E-Books, past papers & pairing schemes.",
    icon: BookOpen,
    bg: "bg-[#EEEBFF] border-[#5B44C6]/25",
    iconBg: "bg-[#5B44C6] text-white",
  },
  {
    title: "Zuno AI Tutor",
    desc: "Voice-enabled textbook tutor in Urdu, Roman Urdu & English.",
    icon: Bot,
    bg: "bg-[#FCEBFF] border-[#E255EA]/25",
    iconBg: "bg-[#E255EA] text-white",
  },
  {
    title: "Smart Study Planner",
    desc: "Color-coded weekly timetable with daily goals & streaks.",
    icon: CalendarClock,
    bg: "bg-[#FFF6EA] border-[#FBB03B]/45",
    iconBg: "bg-[#FBB03B] text-[#1F1D36]",
  },
  {
    title: "Interactive Quizzes",
    desc: "Strict textbook-based quizzes & instant explanations.",
    icon: ClipboardCheck,
    bg: "bg-[#EBF9EF] border-[#52C072]/35",
    iconBg: "bg-[#52C072] text-white",
  },
  {
    title: "FunZone",
    desc: "Brain Blast, Memory Match, Math Puzzles & Picture Learning.",
    icon: Gamepad2,
    bg: "bg-[#EEEBFF] border-[#5B44C6]/25",
    iconBg: "bg-[#5B44C6] text-white",
  },
];

const HOW_IT_WORKS = [
  {
    num: "1",
    title: "Select your class and board",
    desc: "Pick Class 9 or 10, your Punjab BISE board, and Urdu or English medium.",
    bg: "bg-[#EEEBFF] border-[#5B44C6]/20",
    pill: "bg-[#5B44C6] text-white",
  },
  {
    num: "2",
    title: "Explore books and learning resources",
    desc: "Open official digital textbooks, pairing schemes, and ask Zuno anything.",
    bg: "bg-[#FFF6EA] border-[#FBB03B]/45",
    pill: "bg-[#FBB03B] text-[#1F1D36]",
  },
  {
    num: "3",
    title: "Learn, practise and track progress",
    desc: "Play FunZone games, take textbook quizzes, and watch your mastery grow.",
    bg: "bg-[#EBF9EF] border-[#52C072]/35",
    pill: "bg-[#52C072] text-white",
  },
];

export default function LandingPage() {
  return (
    <div className="app-workspace-canvas relative min-h-screen overflow-x-hidden text-brand-ink">
      <ThemeAmbientBackdrop />
      {/* Colorful Top Accent Strip */}
      <div className="relative z-10 h-1.5 w-full bg-gradient-to-r from-[#5B44C6] via-[#E255EA] to-[#FBB03B]" />

      {/* Compact Sticky Header */}
      <header className="app-header-surface sticky top-0 z-30 border-b backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-2 px-4 py-3 sm:px-6">
          <Link href="/" className="flex items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-[#5B44C6] text-white shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </span>
            <span className="font-heading text-base font-extrabold tracking-tight text-[#1F1D36]">
              SmartStudy <span className="text-[#5B44C6]">AI</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-extrabold text-[#7A7894] md:flex">
            <a href="#features" className="transition hover:text-[#5B44C6]">
              Features
            </a>
            <a href="#how-it-works" className="transition hover:text-[#5B44C6]">
              How It Works
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <ThemeSwitcher compact />
            <Button variant="outline" size="sm" className="h-9 rounded-xl font-extrabold" asChild>
              <Link href="/login">Log In</Link>
            </Button>
            <Button
              variant="primary"
              size="sm"
              className="h-9 rounded-xl bg-[#5B44C6] font-extrabold hover:bg-[#4632A8]"
              asChild
            >
              <Link href="/register">Start Learning</Link>
            </Button>
          </div>
        </div>
      </header>

      <main>
        {/* SECTION 1 — COMPACT, COLORFUL, MOBILE-FIRST ANIMATED HERO */}
        <section className="relative mx-auto max-w-6xl px-4 pb-10 pt-6 sm:px-6 lg:pb-14 lg:pt-10">
          {/* Soft Pastel Background Blobs */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -left-16 top-2 h-56 w-56 rounded-full bg-[#EEEBFF] opacity-90 blur-3xl"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-12 top-6 h-56 w-56 rounded-full bg-[#FCEBFF] opacity-85 blur-3xl"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute bottom-0 left-1/3 h-48 w-48 rounded-full bg-[#FFF6EA] opacity-85 blur-3xl"
          />

          <div className="relative grid items-center gap-6 lg:grid-cols-12">
            <div className="space-y-4 text-center lg:col-span-7 lg:text-left">
              <div className="inline-flex items-center gap-1.5 rounded-full border border-[#5B44C6]/20 bg-white px-3.5 py-1 text-xs font-extrabold text-[#5B44C6] shadow-xs">
                <Sparkles className="h-3.5 w-3.5 text-[#FBB03B]" />
                Punjab BISE · Urdu &amp; English Medium
              </div>

              <h1 className="font-heading text-3xl font-extrabold leading-tight tracking-tight text-[#1F1D36] sm:text-5xl">
                Learn Smarter.{" "}
                <span className="bg-gradient-to-r from-[#5B44C6] via-[#E255EA] to-[#F3961C] bg-clip-text text-transparent">
                  Achieve More!
                </span>
              </h1>

              <p className="mx-auto max-w-xl text-sm font-semibold leading-relaxed text-[#646282] sm:text-base lg:mx-0">
                Your personal learning companion for <strong>Classes 9 and 10</strong>. Study with{" "}
                <strong className="text-[#5B44C6]">Zuno AI</strong>, official PTB textbooks,
                book-based quizzes, a smart weekly planner, and FunZone games.
              </p>

              <div className="flex flex-wrap items-center justify-center gap-3 pt-1 lg:justify-start">
                <Button
                  variant="primary"
                  size="lg"
                  className="h-11 rounded-2xl bg-[#5B44C6] px-6 text-sm font-extrabold shadow-soft transition hover:-translate-y-0.5 hover:bg-[#4632A8]"
                  asChild
                >
                  <Link href="/register">
                    Start Learning
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button
                  variant="outline"
                  size="lg"
                  className="h-11 rounded-2xl border-2 bg-white px-5 text-sm font-extrabold hover:border-[#5B44C6] hover:text-[#5B44C6]"
                  asChild
                >
                  <a href="#features">Explore Features</a>
                </Button>
              </div>
            </div>

            {/* Compact Floating Zuno Illustration Card */}
            <div className="mx-auto w-full max-w-xs sm:max-w-sm lg:col-span-5">
              <div className="relative overflow-hidden rounded-[2rem] border-2 border-[#5B44C6]/20 bg-gradient-to-br from-[#EEEBFF] via-white to-[#FFF6EA] p-4 shadow-soft">
                <div className="mb-2.5 flex items-center gap-2 rounded-2xl bg-white/95 px-3 py-2 shadow-xs">
                  <span className="text-base">👋</span>
                  <p className="text-xs font-extrabold text-[#1F1D36]">
                    Hey! I&apos;m <span className="text-[#5B44C6]">Zuno</span> — What are we learning today?
                  </p>
                </div>
                <div className="flex items-center justify-center overflow-hidden rounded-2xl bg-white p-2">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/images/zuno/zuno-grad.jpg"
                    alt="Meet Zuno — SmartStudy AI personal learning companion"
                    className="h-48 w-48 animate-bounce object-contain [animation-duration:3.4s] sm:h-56 sm:w-56"
                  />
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* SECTION 2 — COMPACT 5 CORE FEATURES */}
        <section id="features" className="border-t border-[#E6E4F4] bg-white py-10">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="text-center">
              <h2 className="font-heading text-2xl font-extrabold text-[#1F1D36] sm:text-3xl">
                Everything You Need in One App
              </h2>
            </div>

            <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
              {CORE_FEATURES.map((f) => {
                const Icon = f.icon;
                return (
                  <div
                    key={f.title}
                    className={`rounded-3xl border-2 p-4 shadow-card transition duration-200 hover:-translate-y-1 ${f.bg}`}
                  >
                    <span
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-2xl shadow-xs ${f.iconBg}`}
                    >
                      <Icon className="h-5 w-5" />
                    </span>
                    <h3 className="mt-3 font-heading text-sm font-extrabold text-[#1F1D36] sm:text-base">
                      {f.title}
                    </h3>
                    <p className="mt-1 text-xs leading-snug text-[#646282]">{f.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* SECTION 3 — SIMPLE 3-STEP HOW IT WORKS */}
        <section id="how-it-works" className="border-t border-[#E6E4F4] bg-[#F7F7FC] py-10">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="text-center">
              <h2 className="font-heading text-2xl font-extrabold text-[#1F1D36] sm:text-3xl">
                How It Works
              </h2>
            </div>

            <div className="mt-6 grid gap-3.5 md:grid-cols-3">
              {HOW_IT_WORKS.map((step) => (
                <div
                  key={step.num}
                  className={`flex items-start gap-3.5 rounded-3xl border-2 p-4 shadow-xs ${step.bg}`}
                >
                  <span
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-2xl text-sm font-extrabold shadow-xs ${step.pill}`}
                  >
                    {step.num}
                  </span>
                  <div>
                    <h3 className="font-heading text-base font-extrabold text-[#1F1D36]">
                      {step.title}
                    </h3>
                    <p className="mt-0.5 text-xs leading-relaxed text-[#646282]">{step.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 4 — COMPACT FINAL CALL TO ACTION */}
        <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
          <div className="overflow-hidden rounded-[2rem] bg-gradient-to-r from-[#5B44C6] via-[#7C52E8] to-[#E255EA] p-6 text-center text-white shadow-soft sm:p-8">
            <h2 className="font-heading text-2xl font-extrabold sm:text-3xl">
              Start Your Learning Journey with SmartStudy AI.
            </h2>
            <p className="mx-auto mt-1.5 max-w-lg text-xs text-white/90 sm:text-sm">
              Free for Class 9 &amp; Class 10 students across all 9 Punjab BISE boards — English &amp;
              Urdu medium ready.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <Button
                variant="green"
                size="lg"
                className="h-11 rounded-2xl bg-[#52C072] px-6 text-sm font-extrabold text-white shadow-md hover:bg-[#389A56]"
                asChild
              >
                <Link href="/register">
                  Create Free Account
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button
                variant="outline"
                size="lg"
                className="h-11 rounded-2xl border-white/40 bg-white/15 px-6 text-sm font-extrabold text-white hover:bg-white hover:text-[#5B44C6]"
                asChild
              >
                <Link href="/login">Student Login</Link>
              </Button>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#E6E4F4] bg-white py-5">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-4 text-xs font-bold text-[#7A7894] sm:flex-row sm:px-6">
          <span>SmartStudy AI — Meet Zuno, Your Personal AI Learning Companion</span>
          <div className="flex items-center gap-4">
            <Link href="/login" className="hover:text-[#5B44C6]">
              Login
            </Link>
            <Link href="/register" className="hover:text-[#E255EA]">
              Register
            </Link>
            <Link href="/admin/login" className="hover:text-[#5B44C6]">
              Admin
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
