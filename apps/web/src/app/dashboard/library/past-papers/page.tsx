"use client";

import type {
  AcademicClass,
  ContentLanguage,
  EducationBoard,
  ExamType,
  PastPaperItem,
  Subject,
} from "@smartstudy/shared-types";
import { ArrowLeft, Bookmark, BookmarkCheck, Download, Eye, Search } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { PaginationControls } from "@/components/admin/content-status-badge";
import { StudyMascot } from "@/components/brand/study-mascot";
import { StudentShell } from "@/components/layout/student-shell";
import { PdfPreviewModal } from "@/components/pdf/pdf-preview-modal";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { contentApi, resolveBackendAssetUrl } from "@/lib/content-api";

export default function StudentPastPapersPage() {
  const [papers, setPapers] = useState<PastPaperItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);

  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [examYear, setExamYear] = useState("");
  const [examType, setExamType] = useState<ExamType | "">("");
  const [language, setLanguage] = useState<ContentLanguage | "">("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [previewPaper, setPreviewPaper] = useState<PastPaperItem | null>(null);

  useEffect(() => {
    void Promise.all([
      studentsApi.getProfile(),
      academicsApi.getBoards(),
      academicsApi.getClasses(),
    ])
      .then(([profile, bList, cList]) => {
        setBoards(bList);
        setClasses(cList);
        setBoardId(profile.board_id);
        setClassId(profile.class_id);
      })
      .catch((err) => setError(getApiErrorMessage(err)));
  }, []);

  useEffect(() => {
    if (!classId) return;
    void academicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then(setSubjects);
  }, [classId, boardId]);

  const loadPapers = useCallback(async () => {
    if (!boardId && !classId) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listPastPapers({
        search: search.trim() || undefined,
        board_id: boardId || undefined,
        class_id: classId || undefined,
        subject_id: subjectId || undefined,
        exam_year: examYear.trim() ? Number(examYear) : undefined,
        exam_type: examType || undefined,
        language: language || undefined,
        page,
        page_size: 12,
      });
      setPapers(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, boardId, classId, subjectId, examYear, examType, language, page]);

  useEffect(() => {
    void loadPapers();
  }, [loadPapers]);

  const toggleBookmark = async (paper: PastPaperItem) => {
    try {
      if (paper.is_bookmarked && paper.bookmark_id) {
        await contentApi.removeBookmark(paper.bookmark_id);
      } else {
        await contentApi.addBookmark("past_paper", paper.id);
      }
      await loadPapers();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <section className="rounded-3xl bg-brand-coral p-6 text-white shadow-soft">
          <Link
            href="/dashboard/library"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-white/85 hover:text-white hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Digital Library
          </Link>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
                Board Past Papers
              </h1>
              <p className="mt-1 max-w-2xl text-sm text-white/90">
                Historical Punjab BISE examination papers filtered to your board and class — filter
                by subject, exam year, annual/supplementary type, or medium.
              </p>
            </div>
            <Badge variant="yellow" className="text-xs font-extrabold">
              Historical Board Archive ({total})
            </Badge>
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        <Card>
          <CardHeader className="space-y-3">
            <CardTitle>Published Past Papers ({total})</CardTitle>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  placeholder="Search paper..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                  className="h-10 pl-9"
                />
              </div>
              <select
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
              <Input
                type="number"
                placeholder="Year (e.g. 2024)"
                value={examYear}
                onChange={(e) => {
                  setExamYear(e.target.value);
                  setPage(1);
                }}
                className="h-10"
              />
              <select
                value={examType}
                onChange={(e) => {
                  setExamType(e.target.value as ExamType | "");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Exam Types</option>
                <option value="annual">Annual</option>
                <option value="supplementary">Supplementary</option>
                <option value="other">Other</option>
              </select>
              <select
                value={language}
                onChange={(e) => {
                  setLanguage(e.target.value as ContentLanguage | "");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Languages</option>
                <option value="english">English</option>
                <option value="urdu">Urdu</option>
              </select>
              <select
                value={boardId}
                onChange={(e) => {
                  setBoardId(e.target.value);
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                {boards.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-brand-muted">Class:</span>
              <select
                value={classId}
                onChange={(e) => {
                  setClassId(e.target.value);
                  setSubjectId("");
                  setPage(1);
                }}
                className="h-8 rounded-lg border border-brand-cream-dark bg-white px-2.5 text-xs font-semibold"
              >
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading past papers..." />
            ) : papers.length === 0 ? (
              <div className="flex flex-col items-center gap-3 py-12 text-center">
                <StudyMascot mood="encouraging" size="md" compact />
                <p className="max-w-md text-sm font-semibold text-brand-ink">
                  No verified{" "}
                  {subjects.find((s) => s.id === subjectId)?.name
                    ? `${subjects.find((s) => s.id === subjectId)?.name} `
                    : ""}
                  past papers are available for this class and board yet.
                </p>
                <p className="text-xs text-brand-muted">
                  Try another year/subject filter, or check back once your administrator uploads and
                  verifies official board papers.
                </p>
              </div>
            ) : (
              <>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {papers.map((paper) => (
                    <div
                      key={paper.id}
                      className="flex flex-col justify-between rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-4 space-y-3"
                    >
                      <div className="space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex flex-wrap gap-1.5">
                            <Badge variant="blue">{paper.exam_year}</Badge>
                            <Badge variant="coral">{paper.exam_type}</Badge>
                            <Badge variant="cream">{paper.paper_type}</Badge>
                          </div>
                          <button
                            type="button"
                            onClick={() => void toggleBookmark(paper)}
                            className="text-brand-muted hover:text-brand-coral"
                            aria-label="Bookmark past paper"
                          >
                            {paper.is_bookmarked ? (
                              <BookmarkCheck className="h-5 w-5 text-brand-coral" />
                            ) : (
                              <Bookmark className="h-5 w-5" />
                            )}
                          </button>
                        </div>
                        <h3 className="font-bold text-brand-ink">{paper.title}</h3>
                        <p className="text-xs font-semibold text-brand-muted">
                          {paper.board_name} • {paper.class_name} • {paper.subject_name}
                        </p>
                        <p className="text-xs text-brand-muted">
                          Language: {paper.language === "urdu" ? "Urdu" : "English"}
                          {paper.session ? ` • ${paper.session}` : ""}
                          {paper.total_marks ? ` • ${paper.total_marks} marks` : ""}
                        </p>
                      </div>

                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          className="flex-1"
                          onClick={() => setPreviewPaper(paper)}
                        >
                          <Eye className="h-4 w-4" />
                          Open PDF
                        </Button>
                        {paper.download_allowed ? (
                          <Button size="sm" variant="outline" asChild>
                            <a
                              href={`${resolveBackendAssetUrl(paper.file_url)}?download=1`}
                              target="_blank"
                              rel="noopener noreferrer"
                              download
                            >
                              <Download className="h-4 w-4" />
                            </a>
                          </Button>
                        ) : null}
                      </div>
                    </div>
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
          open={Boolean(previewPaper)}
          onClose={() => setPreviewPaper(null)}
          title={previewPaper?.title ?? ""}
          subtitle={
            previewPaper
              ? `${previewPaper.board_name} • ${previewPaper.class_name} • ${previewPaper.subject_name} (${previewPaper.exam_year})`
              : undefined
          }
          fileUrl={previewPaper?.file_url ?? ""}
          downloadAllowed={previewPaper?.download_allowed ?? true}
        />
      </div>
    </StudentShell>
  );
}
