"use client";

import type {
  AcademicClass,
  AcademicSession,
  ContentLanguage,
  ContentStatus,
  CopyrightStatus,
  EducationBoard,
  PairingSchemeItem,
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
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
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

export default function AdminPairingSchemesPage() {
  const [schemes, setSchemes] = useState<PairingSchemeItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [formSubjects, setFormSubjects] = useState<Subject[]>([]);

  const [search, setSearch] = useState("");
  const [filterBoard, setFilterBoard] = useState("");
  const [filterClass, setFilterClass] = useState("");
  const [filterStatus, setFilterStatus] = useState<ContentStatus | "">("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [schemeYear, setSchemeYear] = useState(String(new Date().getFullYear()));
  const [language, setLanguage] = useState<ContentLanguage>("english");
  const [isVerified, setIsVerified] = useState(false);
  const [sourceName, setSourceName] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [copyrightStatus, setCopyrightStatus] = useState<CopyrightStatus>("official_open");
  const [attribution, setAttribution] = useState("");
  const [downloadAllowed, setDownloadAllowed] = useState(true);
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  const [previewScheme, setPreviewScheme] = useState<PairingSchemeItem | null>(null);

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

  const loadSchemes = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listPairingSchemes({
        search: search.trim() || undefined,
        board_id: filterBoard || undefined,
        class_id: filterClass || undefined,
        status: filterStatus || undefined,
        page,
        page_size: 15,
      });
      setSchemes(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, filterBoard, filterClass, filterStatus, page]);

  useEffect(() => {
    void loadSchemes();
  }, [loadSchemes]);

  const resetForm = () => {
    setEditingId(null);
    setTitle("");
    setDescription("");
    setBoardId(boards[0]?.id ?? "");
    setClassId(classes[0]?.id ?? "");
    setSubjectId("");
    setSessionId(sessions[0]?.id ?? "");
    setSchemeYear(String(new Date().getFullYear()));
    setLanguage("english");
    setIsVerified(false);
    setSourceName("");
    setSourceUrl("");
    setCopyrightStatus("official_open");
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
    fd.append("board_id", boardId);
    fd.append("class_id", classId);
    fd.append("subject_id", subjectId);
    if (sessionId) fd.append("academic_session_id", sessionId);
    else if (editingId) fd.append("clear_session", "true");
    fd.append("scheme_year", schemeYear);
    fd.append("language", language);
    fd.append("is_verified", String(isVerified));
    fd.append("source_name", sourceName.trim());
    fd.append("source_url", sourceUrl.trim());
    fd.append("copyright_status", copyrightStatus);
    fd.append("attribution", attribution.trim());
    fd.append("download_allowed", String(downloadAllowed));
    if (pdfFile) fd.append("file", pdfFile);

    setSaving(true);
    try {
      if (editingId) {
        await contentApi.updatePairingScheme(editingId, fd);
        setSuccess("Pairing scheme updated.");
      } else {
        await contentApi.createPairingScheme(fd);
        setSuccess("Pairing scheme uploaded as Draft.");
      }
      setShowForm(false);
      resetForm();
      await loadSchemes();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (
    scheme: PairingSchemeItem,
    action: "publish" | "archive" | "delete"
  ) => {
    setError(null);
    setSuccess(null);
    try {
      if (action === "publish") {
        await contentApi.publishPairingScheme(scheme.id);
        setSuccess(`"${scheme.title}" published.`);
      } else if (action === "archive") {
        await contentApi.archivePairingScheme(scheme.id);
        setSuccess(`"${scheme.title}" archived.`);
      } else {
        await contentApi.deletePairingScheme(scheme.id);
        setSuccess(`"${scheme.title}" deleted.`);
      }
      await loadSchemes();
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
              Pairing Schemes Management
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Associate each pairing scheme with its exact board, class, subject, year, academic
              session, and official verification status.
            </p>
          </div>
          <Button
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
          >
            <Plus className="h-4 w-4" />
            Upload Pairing Scheme
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showForm ? (
          <Card className="border-brand-blue/30">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>{editingId ? "Edit Pairing Scheme" : "Upload Pairing Scheme"}</CardTitle>
              <Button variant="ghost" size="sm" onClick={() => setShowForm(false)}>
                Close
              </Button>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="ps_title">Scheme Title *</Label>
                  <Input
                    id="ps_title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., BISE Lahore Class 9 Mathematics Pairing Scheme 2026"
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="ps_year">Scheme Year *</Label>
                  <Input
                    id="ps_year"
                    type="number"
                    min={2000}
                    max={2100}
                    value={schemeYear}
                    onChange={(e) => setSchemeYear(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="ps_board">Board *</Label>
                  <select
                    id="ps_board"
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
                  <Label htmlFor="ps_class">Class *</Label>
                  <select
                    id="ps_class"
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
                  <Label htmlFor="ps_subject">Subject *</Label>
                  <select
                    id="ps_subject"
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
                  <Label htmlFor="ps_session">Applicable Academic Session</Label>
                  <select
                    id="ps_session"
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
                  <Label htmlFor="ps_lang">Language</Label>
                  <select
                    id="ps_lang"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as ContentLanguage)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="english">English</option>
                    <option value="urdu">Urdu (اردو)</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="ps_pdf">PDF File {editingId ? "(Optional)" : "*"}</Label>
                  <Input
                    id="ps_pdf"
                    type="file"
                    accept="application/pdf,.pdf"
                    onChange={(e) => setPdfFile(e.target.files?.[0] ?? null)}
                    required={!editingId}
                  />
                </div>

                <div className="space-y-1.5 sm:col-span-2 lg:col-span-3">
                  <Label htmlFor="ps_desc">Notes / Applicability Details</Label>
                  <Input
                    id="ps_desc"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Chapter weightage notes or syllabus applicability"
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="ps_source">Source Name</Label>
                  <Input
                    id="ps_source"
                    value={sourceName}
                    onChange={(e) => setSourceName(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="ps_copyright">Copyright Status</Label>
                  <select
                    id="ps_copyright"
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
                  <Label htmlFor="ps_url">Source URL</Label>
                  <Input
                    id="ps_url"
                    type="url"
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5 sm:col-span-2 lg:col-span-3">
                  <Label htmlFor="ps_attr">Attribution</Label>
                  <Input
                    id="ps_attr"
                    value={attribution}
                    onChange={(e) => setAttribution(e.target.value)}
                  />
                </div>

                <div className="flex flex-wrap items-center justify-between gap-4 sm:col-span-2 lg:col-span-3">
                  <div className="flex flex-wrap gap-5">
                    <label className="flex items-center gap-2 text-sm font-semibold">
                      <input
                        type="checkbox"
                        checked={isVerified}
                        onChange={(e) => setIsVerified(e.target.checked)}
                        className="h-4 w-4 accent-brand-green"
                      />
                      Officially Verified for This Session
                    </label>
                    <label className="flex items-center gap-2 text-sm font-semibold">
                      <input
                        type="checkbox"
                        checked={downloadAllowed}
                        onChange={(e) => setDownloadAllowed(e.target.checked)}
                        className="h-4 w-4 accent-brand-blue"
                      />
                      Allow student downloads
                    </label>
                  </div>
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
                      {editingId ? "Update Scheme" : "Upload Pairing Scheme"}
                    </Button>
                  </div>
                </div>
              </form>
            </CardContent>
          </Card>
        ) : null}

        <Card>
          <CardHeader className="space-y-3">
            <CardTitle>Pairing Schemes ({total})</CardTitle>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  placeholder="Search scheme..."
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
              <Spinner label="Loading pairing schemes..." />
            ) : schemes.length === 0 ? (
              <p className="py-10 text-center text-sm text-brand-muted">
                No pairing schemes found.
              </p>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                      <tr>
                        <th className="py-3 pr-3">Pairing Scheme</th>
                        <th className="py-3 pr-3">Year / Session</th>
                        <th className="py-3 pr-3">Scope</th>
                        <th className="py-3 pr-3">Status</th>
                        <th className="py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-cream-dark/60">
                      {schemes.map((scheme) => (
                        <tr key={scheme.id}>
                          <td className="py-3.5 pr-3">
                            <p className="font-bold text-brand-ink">{scheme.title}</p>
                            <p className="text-xs text-brand-muted">
                              {scheme.source_name || "No source recorded"} •{" "}
                              {formatFileSize(scheme.file_size)}
                            </p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <div className="flex flex-wrap gap-1.5">
                              <Badge variant="blue">{scheme.scheme_year}</Badge>
                              {scheme.session_name ? (
                                <Badge variant="cream">{scheme.session_name}</Badge>
                              ) : null}
                              {scheme.is_verified ? (
                                <Badge variant="green">
                                  <ShieldCheck className="h-3 w-3" />
                                  Verified
                                </Badge>
                              ) : null}
                            </div>
                          </td>
                          <td className="py-3.5 pr-3 text-xs">
                            <p className="font-semibold">
                              {scheme.class_name} • {scheme.subject_name}
                            </p>
                            <p className="text-brand-muted">{scheme.board_name}</p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <ContentStatusBadge status={scheme.status} />
                          </td>
                          <td className="py-3.5 text-right">
                            <div className="inline-flex gap-1.5">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => setPreviewScheme(scheme)}
                              >
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                  setEditingId(scheme.id);
                                  setTitle(scheme.title);
                                  setDescription(scheme.description ?? "");
                                  setBoardId(scheme.board_id);
                                  setClassId(scheme.class_id);
                                  setSubjectId(scheme.subject_id);
                                  setSessionId(scheme.academic_session_id ?? "");
                                  setSchemeYear(String(scheme.scheme_year));
                                  setLanguage(scheme.language);
                                  setIsVerified(scheme.is_verified);
                                  setSourceName(scheme.source_name ?? "");
                                  setSourceUrl(scheme.source_url ?? "");
                                  setCopyrightStatus(scheme.copyright_status);
                                  setAttribution(scheme.attribution ?? "");
                                  setDownloadAllowed(scheme.download_allowed);
                                  setShowForm(true);
                                }}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                              </Button>
                              {scheme.status !== "published" ? (
                                <Button
                                  variant="green"
                                  size="sm"
                                  onClick={() => void handleAction(scheme, "publish")}
                                >
                                  <CheckCircle2 className="h-3.5 w-3.5" />
                                  Publish
                                </Button>
                              ) : (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => void handleAction(scheme, "archive")}
                                >
                                  <Archive className="h-3.5 w-3.5" />
                                </Button>
                              )}
                              {scheme.status !== "published" ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-red-600"
                                  onClick={() => void handleAction(scheme, "delete")}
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
          open={Boolean(previewScheme)}
          onClose={() => setPreviewScheme(null)}
          title={previewScheme?.title ?? ""}
          subtitle={
            previewScheme
              ? `Pairing Scheme (${previewScheme.scheme_year}) • ${previewScheme.board_name} • ${previewScheme.class_name}`
              : undefined
          }
          fileUrl={previewScheme?.file_url ?? ""}
        />
      </div>
    </AdminShell>
  );
}
