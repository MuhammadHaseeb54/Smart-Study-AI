"use client";

import type {
  AcademicClass,
  AcademicSession,
  BookItem,
  ContentLanguage,
  ContentStatus,
  CopyrightStatus,
  EducationBoard,
  Subject,
} from "@smartstudy/shared-types";
import {
  Archive,
  CheckCircle2,
  Eye,
  ListOrdered,
  Loader2,
  Pencil,
  Plus,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import {
  COPYRIGHT_OPTIONS,
  ContentStatusBadge,
  PaginationControls,
} from "@/components/admin/content-status-badge";
import { AdminShell } from "@/components/layout/admin-shell";
import { PdfPreviewModal } from "@/components/pdf/pdf-preview-modal";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, adminApi, getApiErrorMessage } from "@/lib/api-client";
import { contentApi, formatFileSize } from "@/lib/content-api";
import { formatDateReadable } from "@/lib/utils";

const MAX_PDF_MB = 50;

export default function AdminBooksPage() {
  const [books, setBooks] = useState<BookItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [filterSubjects, setFilterSubjects] = useState<Subject[]>([]);
  const [formSubjects, setFormSubjects] = useState<Subject[]>([]);

  // Filters
  const [search, setSearch] = useState("");
  const [filterBoard, setFilterBoard] = useState("");
  const [filterClass, setFilterClass] = useState("");
  const [filterSubject, setFilterSubject] = useState("");
  const [filterSession, setFilterSession] = useState("");
  const [filterStatus, setFilterStatus] = useState<ContentStatus | "">("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Add / Edit Form
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [language, setLanguage] = useState<ContentLanguage>("english");
  const [edition, setEdition] = useState("");
  const [publisher, setPublisher] = useState("");
  const [author, setAuthor] = useState("");
  const [sourceName, setSourceName] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [copyrightStatus, setCopyrightStatus] = useState<CopyrightStatus>("official_open");
  const [attribution, setAttribution] = useState("");
  const [downloadAllowed, setDownloadAllowed] = useState(true);
  const [initialStatus, setInitialStatus] = useState<ContentStatus>("draft");
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [coverFile, setCoverFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  // Preview modal
  const [previewBook, setPreviewBook] = useState<BookItem | null>(null);

  const loadCatalog = useCallback(async () => {
    const [bList, cList, sList] = await Promise.all([
      adminApi.listBoards(),
      adminApi.listClasses(),
      adminApi.listSessions(),
    ]);
    setBoards(bList);
    setClasses(cList);
    setSessions(sList);
  }, []);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  // Filter subjects dynamically when filter class/board changes
  useEffect(() => {
    if (!filterClass) {
      setFilterSubjects([]);
      setFilterSubject("");
      return;
    }
    void academicsApi
      .getSubjects({ class_id: filterClass, board_id: filterBoard || undefined })
      .then(setFilterSubjects);
  }, [filterClass, filterBoard]);

  // Form subjects dynamically load when form class/board changes
  useEffect(() => {
    if (!classId) {
      setFormSubjects([]);
      return;
    }
    void academicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then((list) => {
        setFormSubjects(list);
        if (list.length > 0 && !list.some((s) => s.id === subjectId)) {
          setSubjectId(list[0].id);
        }
      });
  }, [classId, boardId, subjectId]);

  const loadBooks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listBooks({
        search: search.trim() || undefined,
        board_id: filterBoard || undefined,
        class_id: filterClass || undefined,
        subject_id: filterSubject || undefined,
        academic_session_id: filterSession || undefined,
        status: filterStatus || undefined,
        page,
        page_size: 15,
      });
      setBooks(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load textbooks."));
    } finally {
      setLoading(false);
    }
  }, [search, filterBoard, filterClass, filterSubject, filterSession, filterStatus, page]);

  useEffect(() => {
    void loadBooks();
  }, [loadBooks]);

  const resetForm = () => {
    setEditingId(null);
    setTitle("");
    setDescription("");
    setBoardId(boards[0]?.id ?? "");
    setClassId(classes[0]?.id ?? "");
    setSubjectId("");
    setSessionId(sessions[0]?.id ?? "");
    setLanguage("english");
    setEdition("");
    setPublisher("");
    setAuthor("");
    setSourceName("");
    setSourceUrl("");
    setCopyrightStatus("official_open");
    setAttribution("");
    setDownloadAllowed(true);
    setInitialStatus("draft");
    setPdfFile(null);
    setCoverFile(null);
    setUploadProgress(0);
  };

  const openCreateForm = () => {
    resetForm();
    setShowForm(true);
    setError(null);
    setSuccess(null);
  };

  const openEditForm = (book: BookItem) => {
    setEditingId(book.id);
    setTitle(book.title);
    setDescription(book.description ?? "");
    setBoardId(book.board_id);
    setClassId(book.class_id);
    setSubjectId(book.subject_id);
    setSessionId(book.academic_session_id ?? "");
    setLanguage(book.language);
    setEdition(book.edition ?? "");
    setPublisher(book.publisher ?? "");
    setAuthor(book.author ?? "");
    setSourceName(book.source_name ?? "");
    setSourceUrl(book.source_url ?? "");
    setCopyrightStatus(book.copyright_status);
    setAttribution(book.attribution ?? "");
    setDownloadAllowed(book.download_allowed);
    setPdfFile(null);
    setCoverFile(null);
    setShowForm(true);
    setError(null);
    setSuccess(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!editingId && !pdfFile) {
      setError("Please select a valid PDF file to upload.");
      return;
    }
    if (pdfFile) {
      if (!pdfFile.name.toLowerCase().endsWith(".pdf")) {
        setError("Only .pdf files are accepted for textbooks.");
        return;
      }
      if (pdfFile.size > MAX_PDF_MB * 1024 * 1024) {
        setError(`PDF file size must not exceed ${MAX_PDF_MB} MB.`);
        return;
      }
    }

    const fd = new FormData();
    fd.append("title", title.trim());
    fd.append("description", description.trim());
    fd.append("board_id", boardId);
    fd.append("class_id", classId);
    fd.append("subject_id", subjectId);
    if (sessionId) fd.append("academic_session_id", sessionId);
    else if (editingId) fd.append("clear_session", "true");
    fd.append("language", language);
    fd.append("edition", edition.trim());
    fd.append("publisher", publisher.trim());
    fd.append("author", author.trim());
    fd.append("source_name", sourceName.trim());
    fd.append("source_url", sourceUrl.trim());
    fd.append("copyright_status", copyrightStatus);
    fd.append("attribution", attribution.trim());
    fd.append("download_allowed", String(downloadAllowed));
    if (!editingId) fd.append("initial_status", initialStatus);
    if (pdfFile) fd.append("file", pdfFile);
    if (coverFile) fd.append("cover_image", coverFile);

    setSaving(true);
    setUploadProgress(0);
    try {
      if (editingId) {
        await contentApi.updateBook(editingId, fd, setUploadProgress);
        setSuccess("Textbook metadata updated successfully.");
      } else {
        await contentApi.createBook(fd, setUploadProgress);
        setSuccess(
          "Textbook uploaded and saved. Preview the PDF, add chapters, and publish when verified."
        );
      }
      setShowForm(false);
      resetForm();
      await loadBooks();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to save textbook."));
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (
    book: BookItem,
    action: "submit" | "publish" | "archive" | "delete"
  ) => {
    setError(null);
    setSuccess(null);
    try {
      if (action === "submit") {
        await contentApi.submitBookReview(book.id);
        setSuccess(`"${book.title}" moved to Pending Review.`);
      } else if (action === "publish") {
        await contentApi.publishBook(book.id);
        setSuccess(`"${book.title}" is now Published in the Student Library.`);
      } else if (action === "archive") {
        await contentApi.archiveBook(book.id);
        setSuccess(`"${book.title}" has been Archived.`);
      } else {
        await contentApi.deleteBook(book.id);
        setSuccess(`"${book.title}" deleted.`);
      }
      await loadBooks();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
              Textbook Management
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Upload, preview, organize chapters, verify copyright attribution, and publish digital
              textbooks.
            </p>
          </div>
          <Button variant="primary" onClick={openCreateForm}>
            <Plus className="h-4 w-4" />
            Add Textbook
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {/* Add / Edit Textbook Form */}
        {showForm ? (
          <Card className="border-brand-blue/30">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>{editingId ? "Edit Textbook" : "Add New Textbook"}</CardTitle>
              <Button variant="ghost" size="sm" onClick={() => setShowForm(false)}>
                Close
              </Button>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="book_title">Book Title *</Label>
                  <Input
                    id="book_title"
                    placeholder="e.g., Mathematics Textbook — Class 9"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_language">Language *</Label>
                  <select
                    id="book_language"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as ContentLanguage)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    <option value="english">English</option>
                    <option value="urdu">Urdu (اردو)</option>
                  </select>
                </div>

                <div className="space-y-1.5 sm:col-span-2 lg:col-span-3">
                  <Label htmlFor="book_desc">Description</Label>
                  <textarea
                    id="book_desc"
                    rows={2}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Brief overview of this textbook edition and syllabus coverage..."
                    className="w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_board">Education Board *</Label>
                  <select
                    id="book_board"
                    value={boardId}
                    onChange={(e) => setBoardId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    <option value="">Select Board</option>
                    {boards.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_class">Class *</Label>
                  <select
                    id="book_class"
                    value={classId}
                    onChange={(e) => setClassId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    <option value="">Select Class</option>
                    {classes.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_subject">Subject *</Label>
                  <select
                    id="book_subject"
                    value={subjectId}
                    onChange={(e) => setSubjectId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    <option value="">Select Subject</option>
                    {formSubjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_session">Academic Session</Label>
                  <select
                    id="book_session"
                    value={sessionId}
                    onChange={(e) => setSessionId(e.target.value)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    <option value="">All / Unspecified</option>
                    {sessions.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_edition">Edition</Label>
                  <Input
                    id="book_edition"
                    placeholder="e.g., 2026 Edition"
                    value={edition}
                    onChange={(e) => setEdition(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_publisher">Publisher</Label>
                  <Input
                    id="book_publisher"
                    placeholder="e.g., Punjab Curriculum & Textbook Board"
                    value={publisher}
                    onChange={(e) => setPublisher(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_author">Author(s)</Label>
                  <Input
                    id="book_author"
                    placeholder="e.g., PCTB Editorial Board"
                    value={author}
                    onChange={(e) => setAuthor(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_source_name">Source Name</Label>
                  <Input
                    id="book_source_name"
                    placeholder="e.g., Official PCTB Portal"
                    value={sourceName}
                    onChange={(e) => setSourceName(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_source_url">Source URL</Label>
                  <Input
                    id="book_source_url"
                    type="url"
                    placeholder="https://pctb.punjab.gov.pk/..."
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_copyright">Copyright / Permission Status *</Label>
                  <select
                    id="book_copyright"
                    value={copyrightStatus}
                    onChange={(e) => setCopyrightStatus(e.target.value as CopyrightStatus)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                  >
                    {COPYRIGHT_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="book_attribution">Attribution</Label>
                  <Input
                    id="book_attribution"
                    placeholder="Official attribution credit displayed to students"
                    value={attribution}
                    onChange={(e) => setAttribution(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_pdf">
                    PDF File {editingId ? "(Optional replace)" : "*"}
                  </Label>
                  <Input
                    id="book_pdf"
                    type="file"
                    accept="application/pdf,.pdf"
                    onChange={(e) => setPdfFile(e.target.files?.[0] ?? null)}
                    required={!editingId}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="book_cover">Cover Image (PNG/JPG/WEBP)</Label>
                  <Input
                    id="book_cover"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setCoverFile(e.target.files?.[0] ?? null)}
                  />
                </div>

                {!editingId ? (
                  <div className="space-y-1.5">
                    <Label htmlFor="book_init_status">Initial Workflow Status</Label>
                    <select
                      id="book_init_status"
                      value={initialStatus}
                      onChange={(e) => setInitialStatus(e.target.value as ContentStatus)}
                      className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium focus:border-brand-blue focus:outline-none"
                    >
                      <option value="draft">Save as Draft</option>
                      <option value="pending_review">Submit for Review</option>
                    </select>
                  </div>
                ) : null}

                <div className="flex flex-wrap items-center justify-between gap-4 sm:col-span-2 lg:col-span-3">
                  <label className="flex items-center gap-2 text-sm font-semibold text-brand-ink">
                    <input
                      type="checkbox"
                      checked={downloadAllowed}
                      onChange={(e) => setDownloadAllowed(e.target.checked)}
                      className="h-4 w-4 accent-brand-blue"
                    />
                    Allow students to download this PDF
                  </label>

                  <div className="flex items-center gap-3">
                    {saving && uploadProgress > 0 ? (
                      <span className="text-xs font-bold text-brand-blue">
                        Uploading {uploadProgress}%...
                      </span>
                    ) : null}
                    <Button type="button" variant="outline" onClick={() => setShowForm(false)}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={saving}>
                      {saving ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Uploading...
                        </>
                      ) : (
                        <>
                          <Upload className="h-4 w-4" />
                          {editingId ? "Update Textbook" : "Upload Textbook"}
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </form>
            </CardContent>
          </Card>
        ) : null}

        {/* Filters & Table */}
        <Card>
          <CardHeader className="space-y-4">
            <CardTitle>Textbooks Catalog ({total})</CardTitle>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
              <div className="relative lg:col-span-2">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  placeholder="Search title or chapter..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                  className="h-10 pl-9"
                />
              </div>
              <select
                value={filterBoard}
                onChange={(e) => {
                  setFilterBoard(e.target.value);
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
                value={filterClass}
                onChange={(e) => {
                  setFilterClass(e.target.value);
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
                value={filterSubject}
                onChange={(e) => {
                  setFilterSubject(e.target.value);
                  setPage(1);
                }}
                disabled={!filterClass}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold disabled:opacity-50"
              >
                <option value="">All Subjects</option>
                {filterSubjects.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                value={filterStatus}
                onChange={(e) => {
                  setFilterStatus(e.target.value as ContentStatus | "");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Statuses</option>
                <option value="draft">Draft</option>
                <option value="pending_review">Pending Review</option>
                <option value="published">Published</option>
                <option value="archived">Archived</option>
              </select>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={filterSession}
                onChange={(e) => {
                  setFilterSession(e.target.value);
                  setPage(1);
                }}
                className="h-9 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Sessions</option>
                {sessions.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              {search || filterBoard || filterClass || filterSession || filterStatus ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setSearch("");
                    setFilterBoard("");
                    setFilterClass("");
                    setFilterSubject("");
                    setFilterSession("");
                    setFilterStatus("");
                    setPage(1);
                  }}
                >
                  Clear Filters
                </Button>
              ) : null}
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="py-12">
                <Spinner label="Loading textbooks..." />
              </div>
            ) : books.length === 0 ? (
              <div className="py-12 text-center space-y-2">
                <p className="font-bold text-brand-ink">No textbooks found</p>
                <p className="text-sm text-brand-muted">
                  Click &ldquo;Add Textbook&rdquo; to upload a verified Punjab textbook PDF.
                </p>
              </div>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                      <tr>
                        <th className="py-3 pr-3">Book Title</th>
                        <th className="py-3 pr-3">Board</th>
                        <th className="py-3 pr-3">Class / Subject</th>
                        <th className="py-3 pr-3">Language</th>
                        <th className="py-3 pr-3">Session</th>
                        <th className="py-3 pr-3">Status</th>
                        <th className="py-3 pr-3">Uploaded</th>
                        <th className="py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-cream-dark/60">
                      {books.map((book) => (
                        <tr key={book.id}>
                          <td className="py-3.5 pr-3">
                            <p className="font-bold text-brand-ink">{book.title}</p>
                            <p className="text-xs text-brand-muted">
                              {book.total_pages ? `${book.total_pages} pages • ` : ""}
                              {formatFileSize(book.file_size)} • {book.chapters_count} chapters
                            </p>
                          </td>
                          <td className="py-3.5 pr-3 text-xs font-semibold">{book.board_name}</td>
                          <td className="py-3.5 pr-3">
                            <p className="font-semibold">{book.class_name}</p>
                            <p className="text-xs text-brand-muted">{book.subject_name}</p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <Badge variant="cream">
                              {book.language === "urdu" ? "Urdu" : "English"}
                            </Badge>
                          </td>
                          <td className="py-3.5 pr-3 text-xs">{book.session_name ?? "—"}</td>
                          <td className="py-3.5 pr-3">
                            <ContentStatusBadge status={book.status} />
                          </td>
                          <td className="py-3.5 pr-3 text-xs text-brand-muted">
                            {formatDateReadable(book.created_at)}
                          </td>
                          <td className="py-3.5 text-right">
                            <div className="inline-flex flex-wrap justify-end gap-1.5">
                              <Button
                                variant="outline"
                                size="sm"
                                title="Preview PDF"
                                onClick={() => setPreviewBook(book)}
                              >
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                              <Button variant="outline" size="sm" title="Manage Chapters" asChild>
                                <Link href={`/admin/content/chapters?bookId=${book.id}`}>
                                  <ListOrdered className="h-3.5 w-3.5" />
                                </Link>
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                title="Edit Metadata"
                                onClick={() => openEditForm(book)}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                              </Button>
                              {book.status !== "published" ? (
                                <Button
                                  variant="green"
                                  size="sm"
                                  title="Publish"
                                  onClick={() => void handleAction(book, "publish")}
                                >
                                  <CheckCircle2 className="h-3.5 w-3.5" />
                                  Publish
                                </Button>
                              ) : (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  title="Archive"
                                  onClick={() => void handleAction(book, "archive")}
                                >
                                  <Archive className="h-3.5 w-3.5" />
                                </Button>
                              )}
                              {book.status !== "published" ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-red-600 hover:bg-red-50"
                                  title="Delete Draft/Archived"
                                  onClick={() => void handleAction(book, "delete")}
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </Button>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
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
          open={Boolean(previewBook)}
          onClose={() => setPreviewBook(null)}
          title={previewBook?.title ?? ""}
          subtitle={
            previewBook
              ? `${previewBook.board_name} • ${previewBook.class_name} • ${previewBook.subject_name}`
              : undefined
          }
          fileUrl={previewBook?.file_url ?? ""}
          downloadAllowed
          metaTags={
            previewBook
              ? [
                  previewBook.status.toUpperCase(),
                  previewBook.source_name || "No source recorded",
                  previewBook.copyright_status.replaceAll("_", " "),
                ]
              : []
          }
        />
      </div>
    </AdminShell>
  );
}
