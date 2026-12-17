"use client";

import type { AcademicSession, ModelPaperItem, Subject } from "@smartstudy/shared-types";
import { ArrowLeft, Bookmark, BookmarkCheck, Download, Eye } from "lucide-react";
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
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { contentApi, resolveBackendAssetUrl } from "@/lib/content-api";

export default function StudentModelPapersPage() {
  const [papers, setPapers] = useState<ModelPaperItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjectId, setSubjectId] = useState("");
  const [sessionId, setSessionId] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [previewPaper, setPreviewPaper] = useState<ModelPaperItem | null>(null);

  useEffect(() => {
    void Promise.all([studentsApi.getProfile(), academicsApi.getSessions()])
      .then(async ([profile, sessList]) => {
        setBoardId(profile.board_id);
        setClassId(profile.class_id);
        setSessions(sessList);
        const subList = await academicsApi.getSubjects({
          class_id: profile.class_id,
          board_id: profile.board_id,
        });
        setSubjects(subList);
      })
      .catch((err) => setError(getApiErrorMessage(err)));
  }, []);

  const loadPapers = useCallback(async () => {
    if (!boardId || !classId) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listModelPapers({
        board_id: boardId,
        class_id: classId,
        subject_id: subjectId || undefined,
        academic_session_id: sessionId || undefined,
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
  }, [boardId, classId, subjectId, sessionId, page]);

  useEffect(() => {
    void loadPapers();
  }, [loadPapers]);

  const toggleBookmark = async (paper: ModelPaperItem) => {
    try {
      if (paper.is_bookmarked && paper.bookmark_id) {
        await contentApi.removeBookmark(paper.bookmark_id);
      } else {
        await contentApi.addBookmark("model_paper", paper.id);
      }
      await loadPapers();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <section className="rounded-3xl bg-brand-green-dark p-6 text-white shadow-soft">
          <Link
            href="/dashboard/library"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-white/85 hover:text-white hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Digital Library
          </Link>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">Model Papers</h1>
              <p className="mt-1 max-w-2xl text-sm text-white/90">
                Board-pattern practice sample papers (kept distinct from historical past papers)
                with marks, duration, and objective/subjective structure.
              </p>
            </div>
            <Badge variant="yellow" className="text-xs font-extrabold">
              Exam Pattern Samples ({total})
            </Badge>
          </div>
        </section>

        {error ? <Alert variant="error">{error}</Alert> : null}

        <Card>
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <CardTitle>Published Model Papers ({total})</CardTitle>
            <div className="flex flex-wrap gap-2">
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
              <select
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
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading model papers..." />
            ) : papers.length === 0 ? (
              <div className="flex flex-col items-center gap-3 py-12 text-center">
                <StudyMascot mood="encouraging" size="md" compact />
                <p className="max-w-md text-sm font-semibold text-brand-ink">
                  No verified{" "}
                  {subjects.find((s) => s.id === subjectId)?.name
                    ? `${subjects.find((s) => s.id === subjectId)?.name} `
                    : ""}
                  model papers are available for this class and board yet.
                </p>
                <p className="text-xs text-brand-muted">
                  Check back once your school or platform administrator uploads and verifies them.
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
                            <Badge variant="green">Model Paper</Badge>
                            {paper.session_name ? (
                              <Badge variant="blue">{paper.session_name}</Badge>
                            ) : null}
                            <Badge variant="cream">{paper.paper_type}</Badge>
                          </div>
                          <button
                            type="button"
                            onClick={() => void toggleBookmark(paper)}
                            className="text-brand-muted hover:text-brand-coral"
                            aria-label="Bookmark model paper"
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
                          {paper.total_marks ? `${paper.total_marks} marks` : "Pattern sample"}
                          {paper.duration_minutes ? ` • ${paper.duration_minutes} mins` : ""}
                        </p>
                      </div>

                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          className="flex-1"
                          onClick={() => setPreviewPaper(paper)}
                        >
                          <Eye className="h-4 w-4" />
                          View PDF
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
              ? `Model Paper • ${previewPaper.board_name} • ${previewPaper.class_name} • ${previewPaper.subject_name}`
              : undefined
          }
          fileUrl={previewPaper?.file_url ?? ""}
          downloadAllowed={previewPaper?.download_allowed ?? true}
        />
      </div>
    </StudentShell>
  );
}
