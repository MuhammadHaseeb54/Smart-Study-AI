"use client";

import { motion, useReducedMotion } from "framer-motion";
import {
  Award,
  BookOpen,
  BrainCircuit,
  Building2,
  Calendar,
  CheckSquare,
  ClipboardList,
  Coins,
  Database,
  FileSearch,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  Gamepad2,
  GraduationCap,
  Layers,
  LayoutDashboard,
  ListOrdered,
  LogOut,
  Menu,
  Settings,
  Shield,
  SlidersHorizontal,
  Trophy,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode, useState } from "react";

import { RouteGuard } from "@/components/auth/route-guard";
import { Logo } from "@/components/brand/logo";
import { ThemeAmbientBackdrop } from "@/components/theme/theme-ambient-backdrop";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/store/auth-store";

const NAV_GROUPS = [
  {
    heading: "Overview",
    items: [{ href: "/admin", label: "Dashboard", icon: LayoutDashboard }],
  },
  {
    heading: "Content CMS",
    items: [
      { href: "/admin/content", label: "Content Hub & Import", icon: FolderKanban },
      { href: "/admin/content/textbooks", label: "Textbooks", icon: BookOpen },
      { href: "/admin/content/chapters", label: "Chapters", icon: ListOrdered },
      { href: "/admin/content/materials", label: "Learning Materials", icon: FolderKanban },
      { href: "/admin/content/past-papers", label: "Past Papers", icon: FileText },
      { href: "/admin/content/model-papers", label: "Model Papers", icon: FileSpreadsheet },
      { href: "/admin/content/pairing-schemes", label: "Pairing Schemes", icon: Layers },
      { href: "/admin/content/review", label: "Content Review", icon: CheckSquare },
    ],
  },
  {
    heading: "AI & RAG",
    items: [
      { href: "/admin/ai-knowledge-base", label: "AI Knowledge Base", icon: BrainCircuit },
    ],
  },
  {
    heading: "Exams & Question Bank",
    items: [
      { href: "/admin/past-paper-analysis", label: "Past Paper Analysis", icon: FileSearch },
      { href: "/admin/question-bank", label: "Question Bank", icon: Database },
      { href: "/admin/quizzes", label: "Quizzes & Mocks", icon: ClipboardList },
    ],
  },
  {
    heading: "Gamification & Fun",
    items: [
      { href: "/admin/gamification", label: "Gamification Hub", icon: Trophy },
      { href: "/admin/points-rules", label: "Points Rules", icon: Coins },
      { href: "/admin/achievements", label: "Achievements", icon: Award },
      { href: "/admin/activities", label: "Fun Activities", icon: Gamepad2 },
      { href: "/admin/flashcards", label: "Flashcards Review", icon: Layers },
      { href: "/admin/leaderboard-settings", label: "Leaderboard Settings", icon: SlidersHorizontal },
    ],
  },
  {
    heading: "Academic & Users",
    items: [
      { href: "/admin/students", label: "Students", icon: Users },
      { href: "/admin/boards", label: "Boards", icon: Building2 },
      { href: "/admin/classes", label: "Classes", icon: GraduationCap },
      { href: "/admin/subjects", label: "Subjects", icon: BookOpen },
      { href: "/admin/sessions", label: "Sessions", icon: Calendar },
      { href: "/admin/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function AdminShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const reduceMotion = useReducedMotion();

  const handleLogout = async () => {
    await logout();
    router.replace("/admin/login");
  };

  const renderNav = (onSelect?: () => void) => (
    <div className="space-y-5">
      {NAV_GROUPS.map((group) => (
        <div key={group.heading} className="space-y-1">
          <p className="px-3 text-[11px] font-bold uppercase tracking-wider text-brand-muted">
            {group.heading}
          </p>
          {group.items.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onSelect}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2 text-sm font-semibold transition-colors ${
                  active
                    ? "bg-brand-blue text-white shadow-sm"
                    : "text-brand-muted hover:bg-brand-cream hover:text-brand-ink"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </div>
      ))}
    </div>
  );

  return (
    <RouteGuard mode="admin">
      <div className="app-workspace-canvas relative min-h-screen text-brand-ink lg:flex">
        <ThemeAmbientBackdrop />
        {/* Desktop Sidebar */}
        <aside className="relative z-10 hidden w-64 shrink-0 flex-col border-r border-brand-cream-dark bg-white lg:flex">
          <div className="border-b border-brand-cream-dark p-5 space-y-3">
            <Logo href="/admin" size="sm" subtitle="Admin CMS" />
            <ThemeSwitcher />
          </div>

          <nav className="flex-1 overflow-y-auto p-4">{renderNav()}</nav>

          <div className="border-t border-brand-cream-dark p-4 space-y-3">
            <div className="rounded-xl bg-brand-cream/70 p-3">
              <div className="flex items-center gap-1.5">
                <Shield className="h-3.5 w-3.5 text-brand-coral" />
                <Badge variant="coral" className="px-2 py-0.5 text-[10px]">
                  Administrator
                </Badge>
              </div>
              <p className="mt-1.5 truncate text-sm font-bold text-brand-ink">
                {user?.full_name}
              </p>
              <p className="truncate text-xs text-brand-muted">{user?.email}</p>
            </div>
            <Button variant="outline" size="sm" className="w-full" onClick={handleLogout}>
              <LogOut className="h-4 w-4" />
              Sign Out
            </Button>
          </div>
        </aside>

        {/* Mobile Header */}
        <div className="min-w-0 flex-1">
          <header className="app-header-surface sticky top-0 z-30 flex items-center justify-between gap-2 border-b px-4 py-3 lg:hidden">
            <Logo href="/admin" size="sm" subtitle="Admin CMS" />
            <div className="flex items-center gap-2">
              <ThemeSwitcher compact />
              <button
              type="button"
              onClick={() => setDrawerOpen((prev) => !prev)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-brand-cream-dark"
              aria-label="Toggle admin navigation"
            >
              {drawerOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            </div>
          </header>

          {drawerOpen ? (
            <div className="max-h-[75vh] overflow-y-auto border-b border-brand-cream-dark bg-white px-4 py-4 lg:hidden">
              {renderNav(() => setDrawerOpen(false))}
              <button
                type="button"
                onClick={handleLogout}
                className="mt-4 flex w-full items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold text-brand-coral"
              >
                <LogOut className="h-4 w-4" />
                Sign Out
              </button>
            </div>
          ) : null}

          <main className="relative z-10 mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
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
      </div>
    </RouteGuard>
  );
}
