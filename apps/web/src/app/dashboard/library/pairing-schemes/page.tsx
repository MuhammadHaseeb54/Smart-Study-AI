"use client";

import type { AcademicSession, PairingSchemeItem, Subject } from "@smartstudy/shared-types";
import {
  ArrowLeft,
  Bookmark,
  BookmarkCheck,
  Download,
  Eye,
  ShieldCheck,
} from "lucide-react";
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
import { formatDateReadable } from "@/lib/utils";

export default function StudentPairingSchemesPage() {
  const [schemes, setSchemes] = useState<PairingSchemeItem[]>([]);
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
  const [previewScheme, setPreviewScheme] = useState<PairingSchemeItem | null>(null);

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

  const loadSchemes = useCallback(async () => {
    if (!boardId || !classId) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listPairingSchemes({
        board_id: boardId,
        class_id: classId,
        subject_id: subjectId || undefined,
        academic_session_id: sessionId || undefined,
        page,
        page_size: 12,
      });
      setSchemes(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [boardId, classId, subjectId, sessionId, page]);

  useEffect(() => {
    void loadSchemes();
  }, [loadSchemes]);

  const toggleBookmark = async (scheme: PairingSchemeItem) => {
    try {
      if (scheme.is_bookmarked && scheme.bookmark_id) {
        await contentApi.removeBookmark(scheme.bookmark_id);
      } else {
        await contentApi.addBookmark("pairing_scheme", scheme.id);
      }
      await loadSchemes();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <section className="rounded-3xl border border-brand-blue/20 bg-brand-blue p-6 text-white shadow-soft">
          <Link
            href="/dashboard/library"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-white/85 hover:text-white hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Digital Library
          </Link>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="font-heading text-2xl font-extrabold tracking-tight sm:text-3xl">
                Pairing Schemes
              </h1>
              <p className="mt-1 max-w-2xl text-sm text-white/90">
                Chapter-wise MCQ, Short Question, and Long Question distribution schemes linked to
                your board, class, and academic session.
              </p>
            </div>
            <Badge variant="yellow" className="text-xs font-extrabold">
              Verified Schemes ({total})
            </Badge>
          </div>
        </section>

        <Alert variant="info" title="Board & Class Structure Notice">
          Always confirm the <strong>academic session</strong>, <strong>scheme year</strong>, and{" "}
          <strong>official verification badge</strong> below. Each Punjab BISE board publishes
          verified subject pairing distributions for <strong>Class 9 &amp; Class 10 (Matric)</strong>.
        </Alert>

        {error ? <Alert variant="error">{error}</Alert> : null}

        <Card>
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <CardTitle>Published Pairing Schemes ({total})</CardTitle>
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
              <Spinner label="Loading pairing schemes..." />
            ) : schemes.length === 0 ? (
              <div className="flex flex-col items-center gap-3 py-12 text-center">
                <StudyMascot mood="encouraging" size="md" compact />
                <p className="max-w-md text-sm font-semibold text-brand-ink">
                  No verified{" "}
                  {subjects.find((s) => s.id === subjectId)?.name
                    ? `${subjects.find((s) => s.id === subjectId)?.name} `
                    : ""}
                  pairing schemes are available for this class and board yet.
                </p>
                <p className="text-xs text-brand-muted">
                  SmartStudy AI never shows outdated or unverified schemes as current. Check back
                  once verified schemes are published.
                </p>
              </div>
            ) : (
              <>
                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                  {schemes.map((scheme) => (
                    <div
                      key={scheme.id}
                      className="group flex flex-col justify-between overflow-hidden rounded-2xl border border-brand-cream-dark bg-white shadow-card transition-all hover:-translate-y-0.5 hover:border-brand-blue hover:shadow-soft"
                    >
                      {/* Real Starting Page (Page 1) Preview Image of Pairing Scheme PDF */}
                      <button
                        type="button"
                        onClick={() => setPreviewScheme(scheme)}
                        className="relative flex h-56 w-full items-center justify-center overflow-hidden bg-brand-blue-soft/60 p-3 text-left"
                      >
                        {scheme.cover_url ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={resolveBackendAssetUrl(scheme.cover_url)}
                            alt={`${scheme.title} page 1 preview`}
                            className="h-full max-w-full rounded-lg object-contain shadow-md ring-1 ring-black/10 transition-transform duration-300 group-hover:scale-105"
                          />
                        ) : null}
                        <span className="absolute left-3 top-3 rounded-full bg-brand-ink/85 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                          Pairing Scheme {scheme.scheme_year}
                        </span>
                        <span className="absolute right-3 top-3 rounded-full bg-brand-green-dark px-2.5 py-0.5 text-[10px] font-extrabold text-white shadow-sm">
                          {scheme.subject_name}
                        </span>
                      </button>

                      <div className="flex flex-1 flex-col justify-between space-y-3 p-4">
                        <div className="space-y-2">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex flex-wrap gap-1.5">
                              <Badge variant="blue">Year {scheme.scheme_year}</Badge>
                              {scheme.session_name ? (
                                <Badge variant="cream">Session {scheme.session_name}</Badge>
                              ) : null}
                              {scheme.is_verified ? (
                                <Badge variant="green">
                                  <ShieldCheck className="h-3 w-3" />
                                  Verified
                                </Badge>
                              ) : null}
                            </div>
                            <button
                              type="button"
                              onClick={() => void toggleBookmark(scheme)}
                              className="text-brand-muted hover:text-brand-coral"
                              aria-label="Bookmark pairing scheme"
                            >
                              {scheme.is_bookmarked ? (
                                <BookmarkCheck className="h-5 w-5 text-brand-coral" />
                              ) : (
                                <Bookmark className="h-5 w-5" />
                              )}
                            </button>
                          </div>
                          <h3 className="font-bold text-brand-ink group-hover:text-brand-blue">
                            {scheme.title}
                          </h3>
                          <p className="text-xs font-semibold text-brand-muted">
                            {scheme.board_name} • {scheme.class_name} • {scheme.subject_name}
                          </p>
                          {scheme.description ? (
                            <p className="line-clamp-2 text-xs text-brand-muted">
                              {scheme.description}
                            </p>
                          ) : null}
                          <p className="text-[11px] text-brand-muted">
                            Source: {scheme.source_name || "Official Board"} • Published{" "}
                            {formatDateReadable(scheme.published_at)}
                          </p>
                        </div>

                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            variant="primary"
                            className="flex-1"
                            onClick={() => setPreviewScheme(scheme)}
                          >
                            <Eye className="h-4 w-4" />
                            Open PDF
                          </Button>
                          {scheme.download_allowed ? (
                            <Button size="sm" variant="green" asChild>
                              <a
                                href={`${resolveBackendAssetUrl(scheme.file_url)}?download=1`}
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
          open={Boolean(previewScheme)}
          onClose={() => setPreviewScheme(null)}
          title={previewScheme?.title ?? ""}
          subtitle={
            previewScheme
              ? `Pairing Scheme (${previewScheme.scheme_year}) • ${previewScheme.board_name} • ${previewScheme.subject_name}`
              : undefined
          }
          fileUrl={previewScheme?.file_url ?? ""}
          downloadAllowed={previewScheme?.download_allowed ?? true}
        />
      </div>
    </StudentShell>
  );
}
