"use client";

import type {
  AcademicClass,
  ContentLanguage,
  ContentStatus,
  CopyrightStatus,
  EducationBoard,
  ExamType,
  PaperType,
  PastPaperItem,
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

export default function AdminPastPapersPage() {
  const [papers, setPapers] = useState<PastPaperItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [formSubjects, setFormSubjects] = useState<Subject[]>([]);

  const [search, setSearch] = useState("");
  const [filterBoard, setFilterBoard] = useState("");
  const [filterClass, setFilterClass] = useState("");
  const [filterYear, setFilterYear] = useState("");
  const [filterStatus, setFilterStatus] = useState<ContentStatus | "">("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [examYear, setExamYear] = useState(String(new Date().getFullYear()));
  const [examType, setExamType] = useState<ExamType>("annual");
  const [sessionLabel, setSessionLabel] = useState("Morning");
  const [paperType, setPaperType] = useState<PaperType>("combined");
  const [language, setLanguage] = useState<ContentLanguage>("english");
  const [totalMarks, setTotalMarks] = useState("");
  const [durationMinutes, setDurationMinutes] = useState("");
  const [sourceName, setSourceName] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [copyrightStatus, setCopyrightStatus] = useState<CopyrightStatus>("official_open");
  const [attribution, setAttribution] = useState("");
  const [downloadAllowed, setDownloadAllowed] = useState(true);
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  const [previewPaper, setPreviewPaper] = useState<PastPaperItem | null>(null);

  useEffect(() => {
    void Promise.all([adminApi.listBoards(), adminApi.listClasses()]).then(([b, c]) => {
      setBoards(b);
      setClasses(c);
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

  const loadPapers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await contentApi.listPastPapers({
        search: search.trim() || undefined,
        board_id: filterBoard || undefined,
        class_id: filterClass || undefined,
        exam_year: filterYear.trim() ? Number(filterYear) : undefined,
        status: filterStatus || undefined,
        page,
        page_size: 15,
      });
      setPapers(resp.items);
      setTotal(resp.total);
      setTotalPages(resp.total_pages);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, filterBoard, filterClass, filterYear, filterStatus, page]);

  useEffect(() => {
    void loadPapers();
  }, [loadPapers]);

  const resetForm = () => {
    setEditingId(null);
    setTitle("");
    setBoardId(boards[0]?.id ?? "");
    setClassId(classes[0]?.id ?? "");
    setSubjectId("");
    setExamYear(String(new Date().getFullYear()));
    setExamType("annual");
    setSessionLabel("Morning");
    setPaperType("combined");
    setLanguage("english");
    setTotalMarks("");
    setDurationMinutes("");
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
    fd.append("board_id", boardId);
    fd.append("class_id", classId);
    fd.append("subject_id", subjectId);
    fd.append("exam_year", examYear);
    fd.append("exam_type", examType);
    fd.append("session", sessionLabel.trim());
    fd.append("paper_type", paperType);
    fd.append("language", language);
    if (totalMarks.trim()) fd.append("total_marks", totalMarks.trim());
    if (durationMinutes.trim()) fd.append("duration_minutes", durationMinutes.trim());
    fd.append("source_name", sourceName.trim());
    fd.append("source_url", sourceUrl.trim());
    fd.append("copyright_status", copyrightStatus);
    fd.append("attribution", attribution.trim());
    fd.append("download_allowed", String(downloadAllowed));
    if (pdfFile) fd.append("file", pdfFile);

    setSaving(true);
    try {
      if (editingId) {
        await contentApi.updatePastPaper(editingId, fd);
        setSuccess("Past paper updated.");
      } else {
        await contentApi.createPastPaper(fd);
        setSuccess("Past paper uploaded as Draft.");
      }
      setShowForm(false);
      resetForm();
      await loadPapers();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (paper: PastPaperItem, action: "publish" | "archive" | "delete") => {
    setError(null);
    setSuccess(null);
    try {
      if (action === "publish") {
        await contentApi.publishPastPaper(paper.id);
        setSuccess(`"${paper.title}" published.`);
      } else if (action === "archive") {
        await contentApi.archivePastPaper(paper.id);
        setSuccess(`"${paper.title}" archived.`);
      } else {
        await contentApi.deletePastPaper(paper.id);
        setSuccess(`"${paper.title}" deleted.`);
      }
      await loadPapers();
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
              Past Papers Management
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Upload board-wise past examination papers with configurable exam years, sessions, and
              objective/subjective tags.
            </p>
          </div>
          <Button
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
          >
            <Plus className="h-4 w-4" />
            Upload Past Paper
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showForm ? (
          <Card className="border-brand-blue/30">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>{editingId ? "Edit Past Paper" : "Upload Past Paper"}</CardTitle>
              <Button variant="ghost" size="sm" onClick={() => setShowForm(false)}>
                Close
              </Button>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="pp_title">Paper Title *</Label>
                  <Input
                    id="pp_title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., BISE Lahore Class 9 Mathematics Annual 2024 (Group I)"
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="pp_year">Exam Year *</Label>
                  <Input
                    id="pp_year"
                    type="number"
                    min={1980}
                    max={2100}
                    value={examYear}
                    onChange={(e) => setExamYear(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_board">Board *</Label>
                  <select
                    id="pp_board"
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
                  <Label htmlFor="pp_class">Class *</Label>
                  <select
                    id="pp_class"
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
                  <Label htmlFor="pp_subject">Subject *</Label>
                  <select
                    id="pp_subject"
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
                  <Label htmlFor="pp_exam_type">Exam Type</Label>
                  <select
                    id="pp_exam_type"
                    value={examType}
                    onChange={(e) => setExamType(e.target.value as ExamType)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="annual">Annual</option>
                    <option value="supplementary">Supplementary</option>
                    <option value="other">Other</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_paper_type">Paper Type</Label>
                  <select
                    id="pp_paper_type"
                    value={paperType}
                    onChange={(e) => setPaperType(e.target.value as PaperType)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="combined">Combined (Objective + Subjective)</option>
                    <option value="objective">Objective (MCQs)</option>
                    <option value="subjective">Subjective</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_session">Session / Group</Label>
                  <Input
                    id="pp_session"
                    value={sessionLabel}
                    onChange={(e) => setSessionLabel(e.target.value)}
                    placeholder="e.g., Morning / Group I"
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_lang">Language</Label>
                  <select
                    id="pp_lang"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as ContentLanguage)}
                    className="flex h-11 w-full rounded-xl border-2 border-brand-cream-dark bg-white px-3 text-sm font-medium"
                  >
                    <option value="english">English</option>
                    <option value="urdu">Urdu (اردو)</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_marks">Total Marks (Optional)</Label>
                  <Input
                    id="pp_marks"
                    type="number"
                    min={1}
                    value={totalMarks}
                    onChange={(e) => setTotalMarks(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_duration">Duration Minutes (Optional)</Label>
                  <Input
                    id="pp_duration"
                    type="number"
                    min={10}
                    value={durationMinutes}
                    onChange={(e) => setDurationMinutes(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="pp_source">Source Name</Label>
                  <Input
                    id="pp_source"
                    value={sourceName}
                    onChange={(e) => setSourceName(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="pp_copyright">Copyright Status</Label>
                  <select
                    id="pp_copyright"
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
                  <Label htmlFor="pp_pdf">PDF File {editingId ? "(Optional)" : "*"}</Label>
                  <Input
                    id="pp_pdf"
                    type="file"
                    accept="application/pdf,.pdf"
                    onChange={(e) => setPdfFile(e.target.files?.[0] ?? null)}
                    required={!editingId}
                  />
                </div>

                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="pp_attr">Attribution</Label>
                  <Input
                    id="pp_attr"
                    value={attribution}
                    onChange={(e) => setAttribution(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="pp_url">Source URL</Label>
                  <Input
                    id="pp_url"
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
                      {editingId ? "Update Paper" : "Upload Past Paper"}
                    </Button>
                  </div>
                </div>
              </form>
            </CardContent>
          </Card>
        ) : null}

        <Card>
          <CardHeader className="space-y-3">
            <CardTitle>Past Papers ({total})</CardTitle>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-brand-muted" />
                <Input
                  placeholder="Search paper title..."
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
              <Input
                type="number"
                placeholder="Exam year (e.g. 2024)"
                value={filterYear}
                onChange={(e) => {
                  setFilterYear(e.target.value);
                  setPage(1);
                }}
                className="h-10"
              />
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
              <Spinner label="Loading past papers..." />
            ) : papers.length === 0 ? (
              <p className="py-10 text-center text-sm text-brand-muted">No past papers found.</p>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                      <tr>
                        <th className="py-3 pr-3">Paper Title</th>
                        <th className="py-3 pr-3">Year / Type</th>
                        <th className="py-3 pr-3">Academic Scope</th>
                        <th className="py-3 pr-3">Status</th>
                        <th className="py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-cream-dark/60">
                      {papers.map((paper) => (
                        <tr key={paper.id}>
                          <td className="py-3.5 pr-3">
                            <p className="font-bold text-brand-ink">{paper.title}</p>
                            <p className="text-xs text-brand-muted">
                              {paper.session ? `${paper.session} • ` : ""}
                              {paper.total_marks ? `${paper.total_marks} marks • ` : ""}
                              {formatFileSize(paper.file_size)}
                            </p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <div className="flex flex-wrap gap-1.5">
                              <Badge variant="blue">{paper.exam_year}</Badge>
                              <Badge variant="cream">{paper.exam_type}</Badge>
                              <Badge variant="coral">{paper.paper_type}</Badge>
                            </div>
                          </td>
                          <td className="py-3.5 pr-3 text-xs">
                            <p className="font-semibold">
                              {paper.class_name} • {paper.subject_name}
                            </p>
                            <p className="text-brand-muted">{paper.board_name}</p>
                          </td>
                          <td className="py-3.5 pr-3">
                            <ContentStatusBadge status={paper.status} />
                          </td>
                          <td className="py-3.5 text-right">
                            <div className="inline-flex gap-1.5">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => setPreviewPaper(paper)}
                              >
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                  setEditingId(paper.id);
                                  setTitle(paper.title);
                                  setBoardId(paper.board_id);
                                  setClassId(paper.class_id);
                                  setSubjectId(paper.subject_id);
                                  setExamYear(String(paper.exam_year));
                                  setExamType(paper.exam_type);
                                  setSessionLabel(paper.session ?? "");
                                  setPaperType(paper.paper_type);
                                  setLanguage(paper.language);
                                  setTotalMarks(paper.total_marks ? String(paper.total_marks) : "");
                                  setDurationMinutes(
                                    paper.duration_minutes ? String(paper.duration_minutes) : ""
                                  );
                                  setSourceName(paper.source_name ?? "");
                                  setSourceUrl(paper.source_url ?? "");
                                  setCopyrightStatus(paper.copyright_status);
                                  setAttribution(paper.attribution ?? "");
                                  setDownloadAllowed(paper.download_allowed);
                                  setShowForm(true);
                                }}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                              </Button>
                              {paper.status !== "published" ? (
                                <Button
                                  variant="green"
                                  size="sm"
                                  onClick={() => void handleAction(paper, "publish")}
                                >
                                  <CheckCircle2 className="h-3.5 w-3.5" />
                                  Publish
                                </Button>
                              ) : (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => void handleAction(paper, "archive")}
                                >
                                  <Archive className="h-3.5 w-3.5" />
                                </Button>
                              )}
                              {paper.status !== "published" ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-red-600"
                                  onClick={() => void handleAction(paper, "delete")}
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
          open={Boolean(previewPaper)}
          onClose={() => setPreviewPaper(null)}
          title={previewPaper?.title ?? ""}
          subtitle={
            previewPaper
              ? `${previewPaper.board_name} • ${previewPaper.class_name} • ${previewPaper.subject_name} (${previewPaper.exam_year})`
              : undefined
          }
          fileUrl={previewPaper?.file_url ?? ""}
        />
      </div>
    </AdminShell>
  );
}
