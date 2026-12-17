"use client";

import type { BookItem, ChapterItem, LearningMaterialItem } from "@smartstudy/shared-types";
import {
  ArrowLeft,
  Bookmark,
  BookmarkCheck,
  BookOpen,
  Download,
  Eye,
  FileText,
} from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";

const PdfReader = dynamic(
  () => import("@/components/pdf/pdf-reader").then((mod) => mod.PdfReader),
  {
    ssr: false,
    loading: () => (
      <div className="flex min-h-[420px] items-center justify-center rounded-2xl border border-brand-cream-dark bg-white">
        <Spinner label="Loading interactive PDF reader..." />
      </div>
    ),
  }
);

const PdfPreviewModal = dynamic(
  () => import("@/components/pdf/pdf-preview-modal").then((mod) => mod.PdfPreviewModal),
  { ssr: false }
);
import { getApiErrorMessage } from "@/lib/api-client";
import {
  contentApi,
  formatMaterialType,
  resolveBackendAssetUrl,
} from "@/lib/content-api";

export default function DigitalBookReaderPage() {
  const params = useParams<{ bookId: string }>();
  const bookId = params?.bookId;

  const [book, setBook] = useState<BookItem | null>(null);
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [materials, setMaterials] = useState<LearningMaterialItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [currentPage, setCurrentPage] = useState(1);
  const [jumpTargetPage, setJumpTargetPage] = useState<number | null>(null);
  const [resumedPageNotice, setResumedPageNotice] = useState<number | null>(null);
  const [bookmarkBusy, setBookmarkBusy] = useState(false);
  const [previewMaterial, setPreviewMaterial] = useState<LearningMaterialItem | null>(null);

  const loadBook = useCallback(async () => {
    if (!bookId) return;
    setLoading(true);
    setError(null);
    try {
      const [bookData, chapterList, matResp] = await Promise.all([
        contentApi.getBook(bookId),
        contentApi.getBookChapters(bookId),
        contentApi.listMaterials({ book_id: bookId, page: 1, page_size: 50 }),
      ]);
      setBook(bookData);
      setChapters(chapterList);
      setMaterials(matResp.items);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to open this textbook."));
    } finally {
      setLoading(false);
    }
  }, [bookId]);

  useEffect(() => {
    void loadBook();
  }, [loadBook]);

  // Honor ?page=N query parameter (e.g. AI Tutor citation), or resume last-read reading page
  useEffect(() => {
    if (typeof window === "undefined" || !bookId) return;
    const rawPage = new URLSearchParams(window.location.search).get("page");
    if (rawPage) {
      const parsed = Number.parseInt(rawPage, 10);
      if (!Number.isNaN(parsed) && parsed >= 1) {
        setJumpTargetPage(parsed);
        setCurrentPage(parsed);
        return;
      }
    }
    try {
      const saved = window.localStorage.getItem(`smartstudy_last_page_${bookId}`);
      if (saved) {
        const parsed = Number.parseInt(saved, 10);
        if (!Number.isNaN(parsed) && parsed > 1) {
          setJumpTargetPage(parsed);
          setCurrentPage(parsed);
          setResumedPageNotice(parsed);
        }
      }
    } catch {
      // Ignore storage access errors in private mode
    }
  }, [bookId]);

  useEffect(() => {
    if (typeof window === "undefined" || !bookId || currentPage < 1) return;
    try {
      window.localStorage.setItem(`smartstudy_last_page_${bookId}`, String(currentPage));
    } catch {
      // Ignore storage access errors
    }
  }, [bookId, currentPage]);

  const activeChapterId = useMemo(() => {
    const matched = chapters.find(
      (ch) =>
        ch.start_page !== null &&
        currentPage >= ch.start_page &&
        (ch.end_page === null || currentPage <= ch.end_page)
    );
    return matched?.id ?? null;
  }, [chapters, currentPage]);

  const handleBookmarkToggle = async () => {
    if (!book) return;
    setBookmarkBusy(true);
    try {
      if (book.is_bookmarked && book.bookmark_id) {
        await contentApi.removeBookmark(book.bookmark_id);
        setBook({ ...book, is_bookmarked: false, bookmark_id: null });
      } else {
        const bm = await contentApi.addBookmark("book", book.id);
        setBook({ ...book, is_bookmarked: true, bookmark_id: bm.id });
      }
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBookmarkBusy(false);
    }
  };

  return (
    <StudentShell>
      {loading ? (
        <div className="py-24">
          <Spinner label="Opening digital textbook..." />
        </div>
      ) : error || !book ? (
        <Card className="mx-auto max-w-lg">
          <CardContent className="space-y-4 p-6 text-center">
            <Alert variant="error">{error ?? "Textbook not found."}</Alert>
            <Button asChild>
              <Link href="/dashboard/library">Return to Library</Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Top Reader Header */}
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-2">
              <Link
                href="/dashboard/library"
                className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-blue hover:underline"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Digital Library
              </Link>
              <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">{book.title}</h1>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="blue">{book.board_name}</Badge>
                <Badge variant="green">{book.class_name}</Badge>
                <Badge variant="coral">{book.subject_name}</Badge>
                {book.session_name ? <Badge variant="cream">{book.session_name}</Badge> : null}
                <Badge variant="cream">{book.language === "urdu" ? "Urdu" : "English"}</Badge>
                {resumedPageNotice ? (
                  <Badge variant="yellow">Resumed Page {resumedPageNotice}</Badge>
                ) : null}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant={book.is_bookmarked ? "coral" : "outline"}
                size="sm"
                disabled={bookmarkBusy}
                onClick={() => void handleBookmarkToggle()}
              >
                {book.is_bookmarked ? (
                  <>
                    <BookmarkCheck className="h-4 w-4" />
                    Bookmarked
                  </>
                ) : (
                  <>
                    <Bookmark className="h-4 w-4" />
                    Bookmark Book
                  </>
                )}
              </Button>
              {book.download_allowed ? (
                <Button variant="primary" size="sm" asChild>
                  <a
                    href={`${resolveBackendAssetUrl(book.file_url)}?download=1`}
                    target="_blank"
                    rel="noopener noreferrer"
                    download
                  >
                    <Download className="h-4 w-4" />
                    Download PDF
                  </a>
                </Button>
              ) : null}
            </div>
          </div>

          {/* Two-column Reader Layout */}
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Left Chapter Sidebar */}
            <aside className="space-y-4 lg:col-span-4 xl:col-span-3">
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <BookOpen className="h-4 w-4 text-brand-blue" />
                    Chapters ({chapters.length})
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-1.5">
                  {chapters.length === 0 ? (
                    <p className="text-xs text-brand-muted">
                      Chapters have not been indexed for this textbook yet. Use the page controls
                      to navigate directly.
                    </p>
                  ) : (
                    chapters.map((ch) => {
                      const isActive = ch.id === activeChapterId;
                      return (
                        <button
                          key={ch.id}
                          type="button"
                          onClick={() => {
                            if (ch.start_page) {
                              setJumpTargetPage(ch.start_page);
                            }
                          }}
                          className={`w-full rounded-xl border p-3 text-left transition-all ${
                            isActive
                              ? "border-brand-blue bg-brand-blue-soft/70"
                              : "border-transparent bg-brand-cream/40 hover:border-brand-cream-dark hover:bg-brand-cream"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-extrabold text-brand-blue">
                              Chapter {ch.chapter_number}
                            </span>
                            {ch.start_page ? (
                              <span className="text-[11px] font-semibold text-brand-muted">
                                p. {ch.start_page}
                                {ch.end_page ? `–${ch.end_page}` : ""}
                              </span>
                            ) : null}
                          </div>
                          <p className="mt-0.5 text-sm font-bold text-brand-ink">{ch.title}</p>
                        </button>
                      );
                    })
                  )}
                </CardContent>
              </Card>

              {/* Chapter-Linked Notes & Materials */}
              {materials.length > 0 ? (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2 text-base">
                      <FileText className="h-4 w-4 text-brand-coral" />
                      Chapter Notes ({materials.length})
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {materials.map((mat) => (
                      <div
                        key={mat.id}
                        className="rounded-xl border border-brand-cream-dark bg-brand-cream/35 p-3 space-y-2"
                      >
                        <div className="flex items-center justify-between gap-1">
                          <Badge variant="green">{formatMaterialType(mat.material_type)}</Badge>
                          {mat.chapter_number ? (
                            <span className="text-[11px] font-bold text-brand-muted">
                              Ch. {mat.chapter_number}
                            </span>
                          ) : null}
                        </div>
                        <p className="text-xs font-bold text-brand-ink">{mat.title}</p>
                        <Button
                          variant="outline"
                          size="sm"
                          className="w-full"
                          onClick={() => setPreviewMaterial(mat)}
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Open Note
                        </Button>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              ) : null}

              {/* Attribution Metadata */}
              {(book.publisher || book.source_name || book.attribution) ? (
                <Card>
                  <CardContent className="space-y-1.5 p-4 text-xs text-brand-muted">
                    {book.publisher ? (
                      <p>
                        <strong className="text-brand-ink">Publisher:</strong> {book.publisher}
                      </p>
                    ) : null}
                    {book.source_name ? (
                      <p>
                        <strong className="text-brand-ink">Source:</strong> {book.source_name}
                      </p>
                    ) : null}
                    {book.attribution ? <p className="italic">{book.attribution}</p> : null}
                  </CardContent>
                </Card>
              ) : null}
            </aside>

            {/* Main PDF Viewer */}
            <div className="lg:col-span-8 xl:col-span-9">
              <PdfReader
                fileUrl={book.file_url}
                title={book.title}
                targetPage={jumpTargetPage}
                downloadAllowed={book.download_allowed}
                onPageChange={setCurrentPage}
              />
            </div>
          </div>

          <PdfPreviewModal
            open={Boolean(previewMaterial)}
            onClose={() => setPreviewMaterial(null)}
            title={previewMaterial?.title ?? ""}
            subtitle={
              previewMaterial
                ? `${formatMaterialType(previewMaterial.material_type)} • ${previewMaterial.subject_name}`
                : undefined
            }
            fileUrl={previewMaterial?.file_url ?? ""}
            downloadAllowed={previewMaterial?.download_allowed ?? true}
          />
        </div>
      )}
    </StudentShell>
  );
}
