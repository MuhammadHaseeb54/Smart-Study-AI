"use client";

import type {
  AcademicClass,
  AcademicSession,
  BookItem,
  BookmarkItem,
  ContentLanguage,
  EducationBoard,
  LibraryResourceSummary,
  ResourceType,
  StudentLibraryOverview,
  Subject,
} from "@smartstudy/shared-types";
import {
  BookmarkCheck,
  Building2,
  Eye,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  LayoutGrid,
  Layers,
  List,
  RotateCcw,
  Search,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import { PaginationControls } from "@/components/admin/content-status-badge";
import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentShell } from "@/components/layout/student-shell";
import { BookCoverCard } from "@/components/library/book-cover-card";
import { PdfPreviewModal } from "@/components/pdf/pdf-preview-modal";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage } from "@/lib/api-client";
import { contentApi, formatResourceType } from "@/lib/content-api";

type LibraryTab =
  | "all"
  | "books"
  | "notes"
  | "past_papers"
  | "model_papers"
  | "pairing_schemes"
  | "bookmarks";

const TABS: Array<{ id: LibraryTab; label: string; resourceType?: ResourceType }> = [
  { id: "all", label: "All Resources" },
  { id: "books", label: "Textbooks", resourceType: "book" },
  { id: "notes", label: "Notes", resourceType: "learning_material" },
  { id: "past_papers", label: "Past Papers", resourceType: "past_paper" },
  { id: "model_papers", label: "Model Papers", resourceType: "model_paper" },
  { id: "pairing_schemes", label: "Pairing Schemes", resourceType: "pairing_scheme" },
  { id: "bookmarks", label: "Bookmarks" },
];

function StudentLibraryContent() {
  const searchParams = useSearchParams();
  const initialTab = (searchParams.get("tab") as LibraryTab) || "all";
  const initialQuery = searchParams.get("q") || "";
  const initialSubject = searchParams.get("subject_id") || "";

  const [overview, setOverview] = useState<StudentLibraryOverview | null>(null);
  const [loadingOverview, setLoadingOverview] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filter catalog
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);

  // Active filters (defaulted to student profile!)
  const [activeTab, setActiveTab] = useState<LibraryTab>(initialTab);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [search, setSearch] = useState(initialQuery);
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState(initialSubject);
  const [sessionId, setSessionId] = useState("");
  const [language, setLanguage] = useState<ContentLanguage | "">("");
  const [examYear, setExamYear] = useState("");
  const [page, setPage] = useState(1);

  // Results
  const [results, setResults] = useState<LibraryResourceSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loadingResults, setLoadingResults] = useState(false);
  const [bookmarks, setBookmarks] = useState<BookmarkItem[]>([]);
  const [loadingBookmarks, setLoadingBookmarks] = useState(false);

  // Preview Modal
  const [previewDoc, setPreviewDoc] = useState<{
    title: string;
    subtitle: string;
    fileUrl: string;
    downloadAllowed: boolean;
  } | null>(null);

  const loadInitial = useCallback(async () => {
    setLoadingOverview(true);
    setError(null);
    try {
      const [ov, bList, cList, sList] = await Promise.all([
        contentApi.getLibraryOverview(),
        academicsApi.getBoards(),
        academicsApi.getClasses(),
        academicsApi.getSessions(),
      ]);
      setOverview(ov);
      setBoards(bList);
      setClasses(cList);
      setSessions(sList);
      setBoardId(ov.board.id);
      setClassId(ov.academic_class.id);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your digital library."));
    } finally {
      setLoadingOverview(false);
    }
  }, []);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    if (!classId) {
      setSubjects([]);
      return;
    }
    void academicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then(setSubjects);
  }, [classId, boardId]);

  const loadResults = useCallback(async () => {
    if (!boardId && !classId) return;
    if (activeTab === "bookmarks") {
      setLoadingBookmarks(true);
      try {
        setBookmarks(await contentApi.listBookmarks());
      } catch (err) {
        setError(getApiErrorMessage(err));
      } finally {
        setLoadingBookmarks(false);
      }
      return;
    }

    setLoadingResults(true);
    try {
      const tabConfig = TABS.find((t) => t.id === activeTab);
      const resp = await contentApi.searchLibrary({
        search: search.trim() || undefined,
        board_id: boardId || undefined,
        class_id: classId || undefined,
        subject_id: subjectId || undefined,
        academic_session_id: sessionId || undefined,
        language: language || undefined,
        resource_type: tabConfig?.resourceType,
        exam_year: examYear.trim() ? Number(examYear) : undefined,
        page,
        page_size: 12,
      });
      setResults(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoadingResults(false);
    }
  }, [activeTab, search, boardId, classId, subjectId, sessionId, language, examYear, page]);

  useEffect(() => {
    void loadResults();
  }, [loadResults]);

  const handleToggleBookmark = async (
    resourceType: ResourceType,
    resourceId: string,
    existingBookmarkId?: string | null
  ) => {
    try {
      if (existingBookmarkId) {
        await contentApi.removeBookmark(existingBookmarkId);
      } else {
        await contentApi.addBookmark(resourceType, resourceId);
      }
      await Promise.all([loadResults(), loadInitial()]);
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  if (loadingOverview && !overview) {
    return (
      <div className="py-24">
        <Spinner label="Opening your SmartStudy Digital Library..." />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {error ? <Alert variant="error">{error}</Alert> : null}

      {/* DIKSHA Golden-Yellow Digital Textbooks Hero Banner (Image 7 Template) */}
      {overview ? (
        <section className="bg-diksha-banner relative overflow-hidden rounded-3xl p-5 text-[#1B3668] shadow-soft sm:p-8">
          <div className="pointer-events-none absolute -right-10 -top-10 h-44 w-44 rounded-full bg-white/30 blur-2xl" />
          <div className="pointer-events-none absolute -bottom-12 left-1/3 h-40 w-40 rounded-full bg-amber-200/40 blur-2xl" />

          <div className="relative flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#1B3668] px-3 py-1 text-xs font-bold text-white shadow-xs">
                  <GraduationCap className="h-3.5 w-3.5 text-amber-300" />
                  {overview.academic_class.name}
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-bold text-[#1B3668] shadow-xs">
                  <Building2 className="h-3.5 w-3.5 text-blue-600" />
                  {overview.board.name}
                </span>
                {overview.academic_session ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-white/85 px-3 py-1 text-xs font-bold text-[#1B3668] shadow-xs">
                    Session {overview.academic_session.name}
                  </span>
                ) : null}
              </div>
              <h1 className="text-2xl font-extrabold tracking-tight text-[#1B3668] sm:text-3xl">
                {overview.student_first_name}&apos;s Digital Library
              </h1>
              <p className="max-w-2xl text-sm font-semibold text-[#1B3668]/85">
                Official Class 9 &amp; 10 Punjab textbooks, notes, BISE past papers, model papers,
                and pairing schemes with real Page-1 covers.
              </p>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button variant="primary" size="sm" className="rounded-xl bg-[#1B3668] text-white shadow-sm hover:bg-blue-800" asChild>
                <Link href="/dashboard/library/past-papers">
                  <FileText className="h-4 w-4" />
                  Past Papers
                </Link>
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="rounded-xl border-white bg-white/90 text-[#1B3668] shadow-xs hover:bg-white"
                asChild
              >
                <Link href="/dashboard/library/model-papers">
                  <FileSpreadsheet className="h-4 w-4" />
                  Model Papers
                </Link>
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="rounded-xl border-white bg-white/90 text-[#1B3668] shadow-xs hover:bg-white"
                asChild
              >
                <Link href="/dashboard/library/pairing-schemes">
                  <Layers className="h-4 w-4" />
                  Pairing Schemes
                </Link>
              </Button>
            </div>
          </div>

          <div className="relative mt-5 flex max-w-2xl items-center rounded-full bg-white p-1.5 shadow-md">
            <Search className="pointer-events-none ml-3 h-5 w-5 shrink-0 text-slate-400" />
            <Input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search textbooks, chapter names, notes, past papers..."
              className="h-10 border-0 bg-transparent pl-3 text-slate-900 shadow-none focus-visible:ring-0"
            />
            <span className="hidden rounded-full bg-slate-900 px-5 py-2 text-xs font-extrabold text-white sm:inline-flex">
              Search
            </span>
          </div>
        </section>
      ) : null}

      {/* Subject Cards with Live Backend Counts */}
      {overview && overview.subject_cards.length > 0 ? (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-extrabold text-brand-ink">Your Subjects</h2>
            {subjectId ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setSubjectId("");
                  setPage(1);
                }}
              >
                Show All Subjects
              </Button>
            ) : null}
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {overview.subject_cards.map((card) => {
              const selected = subjectId === card.subject_id;
              return (
                <button
                  key={card.subject_id}
                  type="button"
                  onClick={() => {
                    setSubjectId(selected ? "" : card.subject_id);
                    if (activeTab === "bookmarks") setActiveTab("all");
                    setPage(1);
                  }}
                  className={`rounded-2xl border-2 p-4 text-left transition-all ${
                    selected
                      ? "border-brand-blue bg-brand-blue-soft/60 shadow-soft"
                      : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <p className="font-extrabold text-brand-ink">{card.subject_name}</p>
                    {card.subject_code ? <Badge variant="cream">{card.subject_code}</Badge> : null}
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-1.5 text-xs text-brand-muted">
                    <span>Books: <strong className="text-brand-ink">{card.books_count}</strong></span>
                    <span>Notes: <strong className="text-brand-ink">{card.materials_count}</strong></span>
                    <span>Past: <strong className="text-brand-ink">{card.past_papers_count}</strong></span>
                    <span>Model: <strong className="text-brand-ink">{card.model_papers_count}</strong></span>
                    <span className="col-span-2">
                      Pairing Schemes: <strong className="text-brand-ink">{card.pairing_schemes_count}</strong>
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>
      ) : null}

      {/* Featured Textbooks */}
      {overview && overview.featured_books.length > 0 && activeTab === "all" && !search ? (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-extrabold text-brand-ink">Featured Textbooks</h2>
            <Button variant="ghost" size="sm" onClick={() => setActiveTab("books")}>
              View All Textbooks &rarr;
            </Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {overview.featured_books.map((book: BookItem) => (
              <BookCoverCard
                key={book.id}
                id={book.id}
                resourceType="book"
                title={book.title}
                subtitle={[book.publisher, book.edition].filter(Boolean).join(" • ") || null}
                subjectName={book.subject_name}
                classNameLabel={book.class_name}
                boardName={book.board_name}
                language={book.language}
                fileUrl={book.file_url}
                coverImageUrl={book.cover_url}
                downloadAllowed={book.download_allowed}
                isBookmarked={book.is_bookmarked}
                metaExtra={`${book.chapters_count} chapters${book.total_pages ? ` • ${book.total_pages}p` : ""}`}
                viewMode="grid"
                onToggleBookmark={() =>
                  void handleToggleBookmark("book", book.id, book.bookmark_id)
                }
              />
            ))}
          </div>
        </section>
      ) : null}

      {/* Main Library Navigation Tabs & DIKSHA/Opiq-Inspired Filter Bar */}
      <Card>
        <CardHeader className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              {TABS.map((tab) => {
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(tab.id);
                      setPage(1);
                    }}
                    className={`rounded-xl px-4 py-2 text-xs font-bold transition-colors ${
                      active
                        ? "bg-brand-blue text-white shadow-sm"
                        : "bg-brand-cream text-brand-ink hover:bg-brand-cream-dark"
                    }`}
                  >
                    {tab.label}
                    {tab.id === "bookmarks" && overview ? ` (${overview.bookmarks_count})` : ""}
                  </button>
                );
              })}
            </div>

            {activeTab !== "bookmarks" ? (
              <div className="flex items-center gap-1.5">
                <div className="inline-flex rounded-xl border border-brand-cream-dark bg-brand-cream/40 p-1">
                  <button
                    type="button"
                    onClick={() => setViewMode("grid")}
                    aria-label="Grid view"
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-bold ${
                      viewMode === "grid"
                        ? "bg-brand-blue text-white"
                        : "text-brand-muted hover:text-brand-ink"
                    }`}
                  >
                    <LayoutGrid className="h-3.5 w-3.5" />
                    Grid
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode("list")}
                    aria-label="List view"
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-bold ${
                      viewMode === "list"
                        ? "bg-brand-blue text-white"
                        : "text-brand-muted hover:text-brand-ink"
                    }`}
                  >
                    <List className="h-3.5 w-3.5" />
                    List
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSearch("");
                    setSubjectId("");
                    setSessionId("");
                    setLanguage("");
                    setExamYear("");
                    if (overview) {
                      setBoardId(overview.board.id);
                      setClassId(overview.academic_class.id);
                    }
                    setPage(1);
                  }}
                  className="inline-flex items-center gap-1 rounded-xl border border-brand-cream-dark bg-white px-2.5 py-1.5 text-xs font-bold text-brand-muted hover:border-brand-blue hover:text-brand-blue"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reset
                </button>
              </div>
            ) : null}
          </div>

          {/* DIKSHA-inspired quick pill filters for Class & Medium */}
          {activeTab !== "bookmarks" ? (
            <div className="flex flex-wrap items-center gap-4 rounded-2xl bg-brand-cream/45 px-4 py-3">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-extrabold uppercase text-brand-muted">
                  Class:
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setClassId("");
                    setSubjectId("");
                    setPage(1);
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-bold transition ${
                    !classId
                      ? "bg-brand-blue text-white"
                      : "bg-white text-brand-ink hover:bg-brand-blue-soft"
                  }`}
                >
                  All
                </button>
                {classes.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => {
                      setClassId(c.id);
                      setSubjectId("");
                      setPage(1);
                    }}
                    className={`rounded-full px-3 py-1 text-xs font-bold transition ${
                      classId === c.id
                        ? "bg-brand-blue text-white"
                        : "bg-white text-brand-ink hover:bg-brand-blue-soft"
                    }`}
                  >
                    {c.name}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-extrabold uppercase text-brand-muted">
                  Medium:
                </span>
                {(
                  [
                    { id: "", label: "All" },
                    { id: "english", label: "English" },
                    { id: "urdu", label: "Urdu (اردو)" },
                  ] as Array<{ id: ContentLanguage | ""; label: string }>
                ).map((m) => (
                  <button
                    key={m.id || "all"}
                    type="button"
                    onClick={() => {
                      setLanguage(m.id);
                      setPage(1);
                    }}
                    className={`rounded-full px-3 py-1 text-xs font-bold transition ${
                      language === m.id
                        ? "bg-brand-coral text-white"
                        : "bg-white text-brand-ink hover:bg-brand-coral-soft"
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
            </div>
          ) : null}

          {activeTab !== "bookmarks" ? (
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
              <select
                aria-label="Filter by board"
                value={boardId}
                onChange={(e) => {
                  setBoardId(e.target.value);
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Boards</option>
                {boards.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by class"
                value={classId}
                onChange={(e) => {
                  setClassId(e.target.value);
                  setSubjectId("");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Classes</option>
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by subject"
                value={subjectId}
                onChange={(e) => {
                  setSubjectId(e.target.value);
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Subjects</option>
                {subjects.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter by language"
                value={language}
                onChange={(e) => {
                  setLanguage(e.target.value as ContentLanguage | "");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Languages</option>
                <option value="english">English</option>
                <option value="urdu">Urdu (اردو)</option>
              </select>
              <select
                aria-label="Filter by session"
                value={sessionId}
                onChange={(e) => {
                  setSessionId(e.target.value);
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Sessions</option>
                {sessions.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <Input
                type="number"
                placeholder="Year (past/scheme)"
                value={examYear}
                onChange={(e) => {
                  setExamYear(e.target.value);
                  setPage(1);
                }}
                className="h-10"
              />
            </div>
          ) : null}
        </CardHeader>

        <CardContent>
          {activeTab === "bookmarks" ? (
            loadingBookmarks ? (
              <Spinner label="Loading saved bookmarks..." />
            ) : bookmarks.length === 0 ? (
              <div className="py-12 text-center space-y-2">
                <p className="font-bold text-brand-ink">No bookmarks yet</p>
                <p className="text-sm text-brand-muted">
                  Click the bookmark icon on any textbook, note, or exam paper to save it here.
                </p>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {bookmarks.map((bm) => (
                  <div
                    key={bm.id}
                    className="flex flex-col justify-between rounded-2xl border border-brand-cream-dark bg-brand-cream/35 p-4 space-y-3"
                  >
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <Badge variant="blue">{formatResourceType(bm.resource_type)}</Badge>
                        <button
                          type="button"
                          onClick={() =>
                            void handleToggleBookmark(bm.resource_type, bm.resource_id, bm.id)
                          }
                          className="text-brand-coral hover:opacity-80"
                          aria-label="Remove bookmark"
                        >
                          <BookmarkCheck className="h-5 w-5" />
                        </button>
                      </div>
                      <h3 className="font-bold text-brand-ink">{bm.title}</h3>
                      <p className="text-xs text-brand-muted">{bm.subtitle}</p>
                      <p className="text-xs font-semibold text-brand-muted">
                        {bm.class_name} • {bm.subject_name} • {bm.board_name}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      {bm.resource_type === "book" ? (
                        <Button size="sm" className="flex-1" asChild>
                          <Link href={`/dashboard/library/books/${bm.resource_id}`}>
                            Open Reader
                          </Link>
                        </Button>
                      ) : (
                        <Button
                          size="sm"
                          className="flex-1"
                          onClick={() =>
                            setPreviewDoc({
                              title: bm.title,
                              subtitle: `${bm.subject_name} • ${bm.board_name}`,
                              fileUrl: bm.file_url,
                              downloadAllowed: bm.download_allowed,
                            })
                          }
                        >
                          <Eye className="h-4 w-4" />
                          Open PDF
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : loadingResults ? (
            <Spinner label="Searching digital library..." />
          ) : results.length === 0 ? (
            <div className="flex flex-col items-center gap-3 py-12 text-center">
              <StudyMascot mood="encouraging" size="md" compact />
              <p className="max-w-md font-bold text-brand-ink">
                {activeTab === "books"
                  ? "No textbooks available yet."
                  : `No verified ${
                      subjects.find((s) => s.id === subjectId)?.name
                        ? `${subjects.find((s) => s.id === subjectId)?.name} `
                        : ""
                    }resources are available for these filters yet.`}
              </p>
              <p className="max-w-md text-xs text-brand-muted">
                {activeTab === "books"
                  ? "Your learning library is being prepared. Check back soon."
                  : "Try clearing a filter or selecting another subject. New textbooks and exam papers appear here automatically once verified and published by an administrator."}
              </p>
            </div>
          ) : (
            <>
              <div
                className={
                  viewMode === "list"
                    ? "space-y-3"
                    : "grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
                }
              >
                {results.map((item) => (
                  <BookCoverCard
                    key={`${item.resource_type}-${item.id}`}
                    id={item.id}
                    resourceType={item.resource_type}
                    title={item.title}
                    subtitle={item.subtitle}
                    subjectName={item.subject_name}
                    classNameLabel={item.class_name}
                    boardName={item.board_name}
                    language={item.language}
                    fileUrl={item.file_url}
                    coverImageUrl={item.cover_url}
                    downloadAllowed={item.download_allowed}
                    isBookmarked={item.is_bookmarked}
                    viewMode={viewMode}
                    onToggleBookmark={() =>
                      void handleToggleBookmark(
                        item.resource_type,
                        item.id,
                        item.bookmark_id
                      )
                    }
                    onPreviewPdf={() =>
                      setPreviewDoc({
                        title: item.title,
                        subtitle: `${item.board_name} • ${item.class_name} • ${item.subject_name}`,
                        fileUrl: item.file_url,
                        downloadAllowed: item.download_allowed,
                      })
                    }
                  />
                ))}
              </div>

              <PaginationControls
                page={page}
                totalPages={totalPages}
                total={total}
                onPageChange={setPage}
              />
            </>
          )}
        </CardContent>
      </Card>

      <PdfPreviewModal
        open={Boolean(previewDoc)}
        onClose={() => setPreviewDoc(null)}
        title={previewDoc?.title ?? ""}
        subtitle={previewDoc?.subtitle}
        fileUrl={previewDoc?.fileUrl ?? ""}
        downloadAllowed={previewDoc?.downloadAllowed ?? true}
      />
    </div>
  );
}

export default function StudentLibraryPage() {
  return (
    <StudentShell>
      <Suspense fallback={<Spinner label="Loading digital library..." />}>
        <StudentLibraryContent />
      </Suspense>
    </StudentShell>
  );
}
