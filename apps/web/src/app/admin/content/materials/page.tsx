"use client";

import type {
  AcademicClass,
  AcademicSession,
  BookItem,
  ChapterItem,
  ContentLanguage,
  ContentStatus,
  CopyrightStatus,
  EducationBoard,
  LearningMaterialItem,
  MaterialType,
  Subject,
} from "@smartstudy/shared-types";
import {
  Archive,
  CheckCircle2,
  Eye,
  Loader2,
  Pencil,
  Plus,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import {
  COPYRIGHT_OPTIONS,
  ContentStatusBadge,
  MATERIAL_TYPE_OPTIONS,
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
import { contentApi, formatFileSize, formatMaterialType } from "@/lib/content-api";

export default function AdminMaterialsPage() {
  const [items, setItems] = useState<LearningMaterialItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [formSubjects, setFormSubjects] = useState<Subject[]>([]);
  const [availableChapters, setAvailableChapters] = useState<ChapterItem[]>([]);

  // Filters
  const [search, setSearch] = useState("");
  const [filterBoard, setFilterBoard] = useState("");
  const [filterClass, setFilterClass] = useState("");
  const [filterType, setFilterType] = useState<MaterialType | "">("");
  const [filterStatus, setFilterStatus] = useState<ContentStatus | "">("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Form
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [materialType, setMaterialType] = useState<MaterialType>("chapter_notes");
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [chapterId, setChapterId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [language, setLanguage] = useState<ContentLanguage>("english");
  const [sourceName, setSourceName] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [copyrightStatus, setCopyrightStatus] = useState<CopyrightStatus>("permission_granted");
  const [attribution, setAttribution] = useState("");
  const [downloadAllowed, setDownloadAllowed] = useState(true);
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  const [previewItem, setPreviewItem] = useState<LearningMaterialItem | null>(null);

  useEffect(() => {
    void Promise.all([
      adminApi.listBoards(),
      adminApi.listClasses(),
      adminApi.listSessions(),
    ]).then(([b, c, s]) => {
      setBoards(b);
      setClasses(c);
      setSessions(s);
    });
  }, []);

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

  // Load matching books' chapters so admin can link notes to an exact chapter
  useEffect(() => {
    if (!classId || !subjectId) {
      setAvailableChapters([]);
      return;
    }
    void contentApi
      .listBooks({ class_id: classId, subject_id: subjectId, page: 1, page_size: 20 })
      .then(async (resp) => {
        const chapterArrays = await Promise.all(
          resp.items.map((book: BookItem) => contentApi.getBookChapters(book.id))
        );
        setAvailableChapters(chapterArrays.flat());
      })
      .catch(() => setAvailableChapters([]));
  }, [classId, subjectId]);

  const loadMaterials = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listMaterials({
        search: search.trim() || undefined,
        board_id: filterBoard || undefined,
        class_id: filterClass || undefined,
        material_type: filterType || undefined,
        status: filterStatus || undefined,
        page,
        page_size: 15,
      });
      setItems(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, filterBoard, filterClass, filterType, filterStatus, page]);

  useEffect(() => {
    void loadMaterials();
  }, [loadMaterials]);

  const resetForm = () => {
    setEditingId(null);
    setTitle("");
    setDescription("");
    setMaterialType("chapter_notes");
    setBoardId(boards[0]?.id ?? "");
    setClassId(classes[0]?.id ?? "");
    setSubjectId("");
    setChapterId("");
    setSessionId(sessions[0]?.id ?? "");
    setLanguage("english");
    setSourceName("");
    setSourceUrl("");
    setCopyrightStatus("permission_granted");
    setAttribution("");
    setDownloadAllowed(true);
    setPdfFile(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    if (!editingId && !pdfFile) {
      setError("Please attach a PDF file.");
      return;
    }
    const fd = new FormData();
    fd.append("title", title.trim());
    fd.append("description", description.trim());
    fd.append("material_type", materialType);
    fd.append("board_id", boardId);
    fd.append("class_id", classId);
    fd.append("subject_id", subjectId);
    if (chapterId) fd.append("chapter_id", chapterId);
    else if (editingId) fd.append("clear_chapter", "true");
    if (sessionId) fd.append("academic_session_id", sessionId);
    else if (editingId) fd.append("clear_session", "true");
    fd.append("language", language);
    fd.append("source_name", sourceName.trim());
    fd.append("source_url", sourceUrl.trim());
    fd.append("copyright_status", copyrightStatus);
    fd.append("attribution", attribution.trim());
    fd.append("download_allowed", String(downloadAllowed));
    if (pdfFile) fd.append("file", pdfFile);

    setSaving(true);
    try {
      if (editingId) {
        await contentApi.updateMaterial(editingId, fd);
        setSuccess("Learning material updated.");
      } else {
        await contentApi.createMaterial(fd);
        setSuccess("Learning material uploaded as Draft.");
      }
      setShowForm(false);
      resetForm();
      await loadMaterials();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (
    item: LearningMaterialItem,
    action: "publish" | "archive" | "delete"
  ) => {
    setError(null);
    setSuccess(null);
    try {
      if (action === "publish") {
        await contentApi.publishMaterial(item.id);
        setSuccess(`"${item.title}" published.`);
      } else if (action === "archive") {
        await contentApi.archiveMaterial(item.id);
        setSuccess(`"${item.title}" archived.`);
      } else {
        await contentApi.deleteMaterial(item.id);
        setSuccess(`"${item.title}" deleted.`);
      }
      await loadMaterials();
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
              Learning Materials &amp; Notes
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Manage chapter notes, study guides, solved exercises, important questions, and
              revision sheets.
            </p>
          </div>
          <Button
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
          >
            <Plus className="h-4 w-4" />
            Upload Material
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showForm ? (
          <Card className="border-brand-blue/30">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>
                {editingId ? "Edit Learning Material" : "Upload Learning Material"}
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={() => setShowForm(false)}>
                Close
              </Button>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="mat_title">Title *</Label>
                  <Input
                    id="mat_title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., Chapter 1 Matrices Solved Exercises"
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="mat_type">Material Type *</Label>
                  <select
                    id="mat_type"
                    value={materialType}
                    onChange={(e) => setMaterialType(e.target.value as MaterialType)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    {MATERIAL_TYPE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="mat_board">Board *</Label>
                  <select
                    id="mat_board"
                    value={boardId}
                    onChange={(e) => setBoardId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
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
                  <Label htmlFor="mat_class">Class *</Label>
                  <select
                    id="mat_class"
                    value={classId}
                    onChange={(e) => setClassId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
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
                  <Label htmlFor="mat_subject">Subject *</Label>
                  <select
                    id="mat_subject"
                    value={subjectId}
                    onChange={(e) => setSubjectId(e.target.value)}
                    required
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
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
                  <Label htmlFor="mat_chapter">Link to Chapter (Optional)</Label>
                  <select
                    id="mat_chapter"
                    value={chapterId}
                    onChange={(e) => setChapterId(e.target.value)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="">General Subject Material</option>
                    {availableChapters.map((ch) => (
                      <option key={ch.id} value={ch.id}>
                        Ch. {ch.chapter_number}: {ch.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="mat_session">Session</Label>
                  <select
                    id="mat_session"
                    value={sessionId}
                    onChange={(e) => setSessionId(e.target.value)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="">Unspecified</option>
                    {sessions.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="mat_lang">Language</Label>
                  <select
                    id="mat_lang"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as ContentLanguage)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="english">English</option>
                    <option value="urdu">Urdu (اردو)</option>
                  </select>
                </div>

                <div className="space-y-1.5 sm:col-span-2 lg:col-span-3">
                  <Label htmlFor="mat_desc">Description</Label>
                  <Input
                    id="mat_desc"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Summary of topics covered"
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="mat_source">Source Name</Label>
                  <Input
                    id="mat_source"
                    value={sourceName}
                    onChange={(e) => setSourceName(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="mat_copyright">Copyright Status</Label>
                  <select
                    id="mat_copyright"
                    value={copyrightStatus}
                    onChange={(e) => setCopyrightStatus(e.target.value as CopyrightStatus)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    {COPYRIGHT_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="mat_pdf">PDF File {editingId ? "(Optional)" : "*"}</Label>
                  <Input
                    id="mat_pdf"
                    type="file"
                    accept="application/pdf,.pdf"
                    onChange={(e) => setPdfFile(e.target.files?.[0] ?? null)}
                    required={!editingId}
                  />
                </div>

                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="mat_attr">Attribution</Label>
                  <Input
                    id="mat_attr"
                    value={attribution}
                    onChange={(e) => setAttribution(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="mat_url">Source URL</Label>
                  <Input
                    id="mat_url"
                    type="url"
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                  />
                </div>

                <div className="flex items-center justify-between sm:col-span-2 lg:col-span-3">
                  <label className="flex items-center gap-2 text-sm font-semibold">
                    <input
                      type="checkbox"
                      checked={downloadAllowed}
                      onChange={(e) => setDownloadAllowed(e.target.checked)}
                      className="h-4 w-4 accent-brand-blue"
                    />
                    Allow student downloads
                  </label>
                  <div className="flex gap-2">
                    <Button type="button" variant="outline" onClick={() => setShowForm(false)}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={saving}>
                      {saving ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Upload className="h-4 w-4" />
                      )}
                      {editingId ? "Update" : "Upload Material"}
                    </Button>
                  </div>
                </div>
              </form>
            </CardContent>
          </Card>
        ) : null}

        <Card>
          <CardHeader className="space-y-3">
            <CardTitle>Materials ({total})</CardTitle>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  placeholder="Search title..."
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
                value={filterType}
                onChange={(e) => {
                  setFilterType(e.target.value as MaterialType | "");
                  setPage(1);
                }}
                className="h-10 rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-xs font-semibold"
              >
                <option value="">All Types</option>
                {MATERIAL_TYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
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
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading learning materials..." />
            ) : items.length === 0 ? (
              <p className="py-10 text-center text-sm text-brand-muted">
                No learning materials found.
              </p>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                      <tr>
                        <th className="py-3 pr-3">Title &amp; Chapter</th>
                        <th className="py-3 pr-3">Type</th>
                        <th className="py-3 pr-3">Scope</th>
                        <th className="py-3 pr-3">Status</th>
                        <th className="py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-cream-dark/60">
                      {items.map((item) => (
                        <tr key={item.id}>
                          <td className="py-3.5 pr-3">
                            <p className="font-bold text-brand-ink">{item.title}</p>
                            <p className="text-xs text-brand-muted">
                              {item.chapter_title
                                ? `Ch. ${item.chapter_number}: ${item.chapter_title} • `
                                : ""}
                              {formatFileSize(item.file_size)}
                            </p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <Badge variant="blue">{formatMaterialType(item.material_type)}</Badge>
                          </td>
                          <td className="py-3.5 pr-3 text-xs">
                            <p className="font-semibold">
                              {item.class_name} • {item.subject_name}
                            </p>
                            <p className="text-brand-muted">{item.board_name}</p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <ContentStatusBadge status={item.status} />
                          </td>
                          <td className="py-3.5 text-right">
                            <div className="inline-flex gap-1.5">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => setPreviewItem(item)}
                              >
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                  setEditingId(item.id);
                                  setTitle(item.title);
                                  setDescription(item.description ?? "");
                                  setMaterialType(item.material_type);
                                  setBoardId(item.board_id);
                                  setClassId(item.class_id);
                                  setSubjectId(item.subject_id);
                                  setChapterId(item.chapter_id ?? "");
                                  setSessionId(item.academic_session_id ?? "");
                                  setLanguage(item.language);
                                  setSourceName(item.source_name ?? "");
                                  setSourceUrl(item.source_url ?? "");
                                  setCopyrightStatus(item.copyright_status);
                                  setAttribution(item.attribution ?? "");
                                  setDownloadAllowed(item.download_allowed);
                                  setShowForm(true);
                                }}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                              </Button>
                              {item.status !== "published" ? (
                                <Button
                                  variant="green"
                                  size="sm"
                                  onClick={() => void handleAction(item, "publish")}
                                >
                                  <CheckCircle2 className="h-3.5 w-3.5" />
                                  Publish
                                </Button>
                              ) : (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => void handleAction(item, "archive")}
                                >
                                  <Archive className="h-3.5 w-3.5" />
                                </Button>
                              )}
                              {item.status !== "published" ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-red-600"
                                  onClick={() => void handleAction(item, "delete")}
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
          open={Boolean(previewItem)}
          onClose={() => setPreviewItem(null)}
          title={previewItem?.title ?? ""}
          subtitle={
            previewItem
              ? `${formatMaterialType(previewItem.material_type)} • ${previewItem.class_name} • ${previewItem.subject_name}`
              : undefined
          }
          fileUrl={previewItem?.file_url ?? ""}
        />
      </div>
    </AdminShell>
  );
}
