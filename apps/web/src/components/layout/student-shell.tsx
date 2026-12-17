"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  Award,
  BarChart3,
  Bell,
  BookOpen,
  Bot,
  Calculator,
  CalendarClock,
  ClipboardCheck,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  Sparkles,
  Table2,
  Volume2,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type FormEvent, type ReactNode, useEffect, useState } from "react";

import { RouteGuard } from "@/components/auth/route-guard";
import { StudyMascot } from "@/components/brand/study-mascot";
import { ThemeAmbientBackdrop } from "@/components/theme/theme-ambient-backdrop";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { Button } from "@/components/ui/button";
import { triggerWelcomeVoice } from "@/lib/voice";
import { useAuthStore } from "@/store/auth-store";

interface NavItem {
  href: string;
  label: string;
  icon: typeof LayoutDashboard;
  exact?: boolean;
}

const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: "Learn",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, exact: true },
      { href: "/dashboard/progress", label: "My Subjects", icon: GraduationCap },
      { href: "/dashboard/library", label: "E-Books", icon: BookOpen, exact: true },
      { href: "/dashboard/library/past-papers", label: "Past Papers", icon: FileText },
      { href: "/dashboard/library/model-papers", label: "Model Papers", icon: FileSpreadsheet },
      { href: "/dashboard/library/pairing-schemes", label: "Pairing Schemes", icon: Table2 },
    ],
  },
  {
    title: "AI & Practice",
    items: [
      { href: "/dashboard/ai-tutor", label: "Zuno AI Tutor", icon: Bot },
      { href: "/dashboard/study-planner", label: "Study Planner", icon: CalendarClock },
      { href: "/dashboard/practice", label: "Quizzes", icon: ClipboardCheck },
      { href: "/dashboard/funzone", label: "FunZone", icon: Sparkles },
      { href: "/dashboard/fun-learning", label: "Math Challenge", icon: Calculator },
      { href: "/dashboard/flashcards", label: "Flashcards", icon: Layers },
    ],
  },
  {
    title: "Progress",
    items: [
      { href: "/dashboard/achievements", label: "Achievements", icon: Award },
      { href: "/dashboard/analytics", label: "My Progress", icon: BarChart3 },
      { href: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

function isRouteActive(pathname: string, item: NavItem): boolean {
  if (item.exact) {
    if (item.href === "/dashboard/library") {
      return (
        pathname === "/dashboard/library" || pathname.startsWith("/dashboard/library/books/")
      );
    }
    return pathname === item.href;
  }
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}

export function StudentShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState("");
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (user?.full_name) {
      triggerWelcomeVoice(user.full_name, false);
    }
  }, [user?.full_name]);

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  const handleQuickSearch = (e: FormEvent) => {
    e.preventDefault();
    const q = quickSearch.trim();
    if (q) {
      router.push(`/dashboard/library?q=${encodeURIComponent(q)}`);
      setQuickSearch("");
    } else {
      router.push("/dashboard/library");
    }
  };

  const activeNavItem = NAV_GROUPS.flatMap((g) => g.items).find((item) =>
    isRouteActive(pathname, item)
  );
  const PageIcon = activeNavItem?.icon ?? LayoutDashboard;
  const pageTitle = activeNavItem?.label ?? "Dashboard";

  const renderSidebarNav = (onItemClick?: () => void) => (
    <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="Student Navigation">
      {NAV_GROUPS.map((group) => (
        <div key={group.title} className="space-y-1">
          <p className="px-3 text-[10px] font-extrabold uppercase tracking-widest text-white/60">
            {group.title}
          </p>
          {group.items.map((item) => {
            const Icon = item.icon;
            const active = isRouteActive(pathname, item);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onItemClick}
                className={`relative flex items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white ${
                  active
                    ? "bg-white text-brand-blue shadow-sm"
                    : "text-white/85 hover:bg-white/15 hover:text-white"
                }`}
              >
                <Icon
                  className={`h-4 w-4 shrink-0 ${
                    active ? "text-brand-blue" : "text-white/85"
                  }`}
                />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );

  const onAiTutorPage = pathname.startsWith("/dashboard/ai-tutor");

  return (
    <RouteGuard mode="student-app">
      <div className="flex min-h-screen bg-[#523BBF] text-brand-ink">
        {/* Vibrant Violet-Indigo Desktop Sidebar (Matching Reference Template) */}
        <aside className="bg-eduplay-sidebar sticky top-0 hidden h-screen w-64 shrink-0 flex-col text-white lg:flex">
          <div className="flex items-center gap-3 border-b border-white/15 px-5 py-4">
            <Link
              href="/dashboard"
              className="flex items-center gap-3 rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white text-brand-blue shadow-sm">
                <GraduationCap className="h-5 w-5" />
              </span>
              <div>
                <p className="font-heading text-base font-extrabold leading-tight tracking-tight text-white">
                  SmartStudy <span className="text-[#FBB03B]">AI</span>
                </p>
                <p className="text-[11px] font-semibold text-white/75">
                  Learn Smart. Play More.
                </p>
              </div>
            </Link>
          </div>

          {renderSidebarNav()}

          <div className="border-t border-white/15 p-3">
            <div className="mb-2 flex items-center gap-2.5 rounded-2xl border border-white/15 bg-white/10 px-3 py-2">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white text-xs font-extrabold text-brand-blue">
                {(user?.full_name ?? "S").slice(0, 1).toUpperCase()}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-extrabold text-white">
                  {user?.full_name ?? "Student"}
                </p>
                <p className="truncate text-[10px] text-white/70">{user?.email}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-xs font-extrabold text-white transition hover:bg-white hover:text-brand-blue"
            >
              <LogOut className="h-3.5 w-3.5" />
              Log Out
            </button>
          </div>
        </aside>

        {/* Crisp Rounded Main Workspace Canvas (adapts to Light, Dark & Colorful) */}
        <div className="app-workspace-canvas relative flex min-w-0 flex-1 flex-col lg:my-2.5 lg:mr-2.5 lg:overflow-hidden lg:rounded-[2rem] lg:shadow-2xl">
          <ThemeAmbientBackdrop />
          {/* Clean Top Navigation */}
          <header className="app-header-surface sticky top-0 z-30 border-b backdrop-blur">
            <div className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setMobileOpen((prev) => !prev)}
                  className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-brand-ink lg:hidden"
                  aria-label="Toggle menu"
                >
                  {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
                </button>
                <Link href="/dashboard" className="flex items-center gap-2 lg:hidden">
                  <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-blue-dark text-white">
                    <GraduationCap className="h-4 w-4" />
                  </span>
                  <span className="text-sm font-extrabold text-brand-ink">
                    SmartStudy <span className="text-brand-blue">AI</span>
                  </span>
                </Link>

                {/* Active Page Title Indicator (Desktop) */}
                <div className="hidden items-center gap-2.5 lg:flex">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-blue-soft text-brand-blue">
                    <PageIcon className="h-4 w-4" />
                  </span>
                  <span className="text-sm font-extrabold text-brand-ink">{pageTitle}</span>
                </div>

                {/* Quick Search Bar */}
                <form
                  onSubmit={handleQuickSearch}
                  className="relative hidden w-64 md:block xl:w-80"
                  role="search"
                >
                  <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                  <input
                    type="search"
                    value={quickSearch}
                    onChange={(e) => setQuickSearch(e.target.value)}
                    placeholder="Search textbooks, chapters, past papers..."
                    aria-label="Search learning resources"
                    className="h-9 w-full rounded-xl border border-slate-200 bg-slate-50/80 pl-10 pr-3 text-sm text-brand-ink placeholder:text-brand-muted focus:border-brand-blue focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue/20"
                  />
                </form>
              </div>

              <div className="flex items-center gap-2.5">
                <nav className="hidden items-center gap-4 pr-2 text-xs font-semibold text-slate-600 xl:flex">
                  <Link href="/dashboard/progress" className="transition hover:text-brand-blue">
                    Subjects
                  </Link>
                  <Link href="/dashboard/mock-tests" className="transition hover:text-brand-blue">
                    Mock Exams
                  </Link>
                  <Link href="/dashboard/analytics" className="transition hover:text-brand-blue">
                    Reports
                  </Link>
                  <Link href="/dashboard/leaderboard" className="transition hover:text-brand-blue">
                    Leaderboard
                  </Link>
                </nav>
                <ThemeSwitcher />
                <button
                  type="button"
                  onClick={() => {
                    if (user?.full_name) {
                      triggerWelcomeVoice(user.full_name, true);
                    }
                  }}
                  aria-label="Play voice welcome"
                  title="Hear Zuno welcome you by voice!"
                  className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-brand-yellow-soft px-3 text-xs font-extrabold text-brand-ink shadow-xs ring-1 ring-brand-yellow/60 transition hover:bg-brand-yellow"
                >
                  <Volume2 className="h-3.5 w-3.5 text-brand-blue" />
                  <span className="hidden sm:inline">Voice Hi!</span>
                </button>
                <Link
                  href="/dashboard/notifications"
                  aria-label="Study Notifications"
                  className={`inline-flex h-9 w-9 items-center justify-center rounded-xl border transition-colors ${
                    pathname.startsWith("/dashboard/notifications")
                      ? "border-brand-blue bg-brand-blue-soft text-brand-blue"
                      : "border-slate-200 bg-white text-slate-500 hover:border-slate-300 hover:text-brand-ink"
                  }`}
                >
                  <Bell className="h-4 w-4" />
                </Link>
                <Link
                  href="/profile"
                  aria-label="Academic Profile"
                  className={`inline-flex items-center gap-2 rounded-full border py-1 pl-1.5 pr-3 text-xs font-bold transition-colors ${
                    pathname.startsWith("/profile")
                      ? "border-brand-blue bg-brand-blue-soft text-brand-blue"
                      : "border-slate-200 bg-white text-brand-ink hover:border-brand-blue/40"
                  }`}
                >
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-blue-dark text-[11px] font-extrabold text-white">
                    {(user?.full_name ?? "S").slice(0, 1).toUpperCase()}
                  </span>
                  <span className="hidden max-w-[110px] truncate sm:inline">
                    {user?.full_name ?? "Student"}
                  </span>
                </Link>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleLogout}
                  className="hidden sm:inline-flex lg:hidden"
                >
                  <LogOut className="h-4 w-4" />
                  Log Out
                </Button>
              </div>
            </div>
          </header>

          {/* Mobile Slide-Over Drawer (Matching Vibrant Violet Sidebar) */}
          <AnimatePresence>
            {mobileOpen ? (
              <div className="fixed inset-0 z-50 flex lg:hidden">
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  className="fixed inset-0 bg-[#1F1D36]/50 backdrop-blur-xs"
                  onClick={() => setMobileOpen(false)}
                  aria-hidden="true"
                />
                <motion.div
                  initial={reduceMotion ? { opacity: 0 } : { x: -290 }}
                  animate={reduceMotion ? { opacity: 1 } : { x: 0 }}
                  exit={reduceMotion ? { opacity: 0 } : { x: -290 }}
                  transition={{ type: "spring", stiffness: 360, damping: 32 }}
                  className="bg-eduplay-sidebar relative z-50 flex w-72 max-w-[85vw] flex-col text-white shadow-2xl"
                >
                  <div className="flex items-center justify-between border-b border-white/15 px-4 py-3.5">
                    <span className="font-heading text-base font-extrabold text-white">
                      SmartStudy <span className="text-[#FBB03B]">AI</span>
                    </span>
                    <button
                      type="button"
                      onClick={() => setMobileOpen(false)}
                      aria-label="Close navigation drawer"
                      className="rounded-lg p-1.5 text-white/80 hover:bg-white/15 hover:text-white"
                    >
                      <X className="h-5 w-5" />
                    </button>
                  </div>
                  {renderSidebarNav(() => setMobileOpen(false))}
                  <div className="border-t border-white/15 p-3">
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="flex w-full items-center justify-center gap-2 rounded-xl bg-white px-3 py-2.5 text-sm font-extrabold text-brand-blue"
                    >
                      <LogOut className="h-4 w-4" />
                      Log Out
                    </button>
                  </div>
                </motion.div>
              </div>
            ) : null}
          </AnimatePresence>

          <main className="relative z-10 mx-auto w-full max-w-6xl flex-1 px-3.5 pb-28 pt-4 sm:px-6 lg:px-8 lg:pb-10 lg:pt-7">
            <motion.div
              key={pathname}
              initial={reduceMotion ? false : { opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.24, ease: "easeOut" }}
            >
              {children}
            </motion.div>
          </main>
        </div>

        {/* Lumina-Style Mobile Bottom Navigation Bar (Mobile-First Ergonomics) */}
        <nav
          aria-label="Mobile Bottom Navigation"
          className="fixed inset-x-3 bottom-3 z-40 flex items-center justify-around rounded-full border border-indigo-100/90 bg-white/95 px-2 py-2 shadow-xl backdrop-blur-xl lg:hidden"
        >
          {[
            { href: "/dashboard", label: "Home", icon: LayoutDashboard, exact: true },
            { href: "/dashboard/library", label: "Library", icon: BookOpen, exact: true },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = isRouteActive(pathname, tab);
            return (
              <Link
                key={tab.href}
                href={tab.href}
                className={`flex flex-col items-center gap-0.5 rounded-2xl px-3 py-1 text-[10px] font-extrabold transition ${
                  active ? "text-indigo-600" : "text-slate-400 hover:text-slate-700"
                }`}
              >
                <Icon className="h-5 w-5" />
                <span>{tab.label}</span>
              </Link>
            );
          })}

          {/* Elevated Center Zuno AI Orb */}
          <Link
            href="/dashboard/ai-tutor"
            aria-label="Open Zuno AI Tutor"
            className="animate-zuno-glow -mt-7 flex h-14 w-14 flex-col items-center justify-center rounded-full border-4 border-white bg-gradient-to-br from-[#5B44C6] to-[#E255EA] text-white transition active:scale-95"
          >
            <Sparkles className="h-6 w-6" />
          </Link>

          {[
            { href: "/dashboard/practice", label: "Quizzes", icon: ClipboardCheck },
            { href: "/dashboard/analytics", label: "Progress", icon: BarChart3 },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = isRouteActive(pathname, tab);
            return (
              <Link
                key={tab.href}
                href={tab.href}
                className={`flex flex-col items-center gap-0.5 rounded-2xl px-3 py-1 text-[10px] font-extrabold transition ${
                  active ? "text-indigo-600" : "text-slate-400 hover:text-slate-700"
                }`}
              >
                <Icon className="h-5 w-5" />
                <span>{tab.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Floating "Ask Zuno" Companion Pill (Desktop Only) */}
        {!onAiTutorPage ? (
          <Link
            href="/dashboard/ai-tutor"
            aria-label="Ask Zuno AI Tutor"
            className="animate-gentle-float fixed bottom-5 right-5 z-30 hidden items-center gap-2 rounded-full border-2 border-white bg-gradient-to-r from-[#5B44C6] to-[#7C3AED] px-3.5 py-2 text-white shadow-soft transition-transform hover:scale-105 hover:brightness-110 lg:flex"
          >
            <StudyMascot mood="happy" size="sm" compact />
            <div className="pr-1">
              <p className="text-xs font-extrabold leading-none">Meet Zuno</p>
              <p className="text-[10px] text-white/85">AI Learning Companion</p>
            </div>
          </Link>
        ) : null}
      </div>
    </RouteGuard>
  );
}
