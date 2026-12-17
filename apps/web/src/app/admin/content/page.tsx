"use client";

import type {
  AcademicClass,
  AdminContentCoverageAnalytics,
  BulkImportResponse,
  EducationBoard,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  FileText,
  Layers,
  Upload,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage } from "@/lib/api-client";
import { contentApi } from "@/lib/content-api";

export default function AdminContentHubPage() {
  const [analytics, setAnalytics] = useState<AdminContentCoverageAnalytics | null>(null);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boardId, setBoardId] = useState("");
  const [classId, setClassId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [pdfFiles, setPdfFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [importResult, setImportResult] = useState<BulkImportResponse | null>(null);

  useEffect(() => {
    void Promise.all([academicsApi.getBoards(), academicsApi.getClasses()])
      .then(([b, c]) => {
        setBoards(b);
        setClasses(c);
        if (b.length > 0) setBoardId(b[0].id);
      })
      .catch((err) => setError(getApiErrorMessage(err)));
  }, []);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await contentApi.getCoverageAnalytics({
        board_id: boardId || undefined,
        class_id: classId || undefined,
      });
      setAnalytics(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load content analytics."));
    } finally {
      setLoading(false);
    }
  }, [boardId, classId]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const handleBulkImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile || pdfFiles.length === 0) {
      setError("Please select both a metadata CSV file and at least one PDF document.");
      return;
    }
    setUploading(true);
    setUploadPct(0);
    setError(null);
    setImportResult(null);
    try {
      const formData = new FormData();
      formData.append("metadata_csv", csvFile);
      for (const pdf of pdfFiles) {
        formData.append("files", pdf);
      }
      const res = await contentApi.bulkImportContent(formData, setUploadPct);
      setImportResult(res);
      await loadAnalytics();
    } catch (err) {
      setError(getApiErrorMessage(err, "Bulk content import failed."));
    } finally {
      setUploading(false);
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
              Content Management Hub &amp; Bulk Import
            </h1>
            <p className="text-sm text-brand-muted">
              Real-time Punjab syllabus coverage analytics, bulk CSV + PDF import, and pending
              verification workflow. Imported files are never auto-published until you approve them.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="primary" size="sm" asChild>
              <Link href="/admin/content/textbooks">Textbooks</Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/content/past-papers">Past Papers</Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/content/model-papers">Model Papers</Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link href="/admin/content/pairing-schemes">Pairing Schemes</Link>
            </Button>
            <Button variant="coral" size="sm" asChild>
              <Link href="/admin/content/review">Review Queue</Link>
            </Button>
          </div>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading && !analytics ? (
          <div className="flex min-h-[260px] items-center justify-center">
            <Spinner label="Loading real content coverage analytics..." />
          </div>
        ) : analytics ? (
          <>
            {/* Real Content Analytics KPIs */}
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-4 space-y-1">
                  <div className="flex items-center justify-between text-xs font-bold text-brand-muted">
                    <span>TEXTBOOKS (PUBLISHED / TOTAL)</span>
                    <BookOpen className="h-4 w-4 text-brand-blue" />
                  </div>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {analytics.published_textbooks} / {analytics.total_textbooks}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {analytics.slots_missing_textbooks} of {analytics.total_syllabus_slots} filtered
                    slots missing textbooks
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-4 space-y-1">
                  <div className="flex items-center justify-between text-xs font-bold text-brand-muted">
                    <span>EXAMS &amp; SCHEMES</span>
                    <FileText className="h-4 w-4 text-brand-green-dark" />
                  </div>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {analytics.total_past_papers} PP · {analytics.total_model_papers} MP ·{" "}
                    {analytics.total_pairing_schemes} PS
                  </p>
                  <p className="text-xs text-brand-muted">
                    {analytics.slots_missing_past_papers} filtered slots missing past papers
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-4 space-y-1">
                  <div className="flex items-center justify-between text-xs font-bold text-brand-muted">
                    <span>PENDING VERIFICATION</span>
                    <FileSpreadsheet className="h-4 w-4 text-brand-coral" />
                  </div>
                  <p className="text-2xl font-extrabold text-brand-coral">
                    {analytics.pending_verification}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Draft or pending review items awaiting approval
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-4 space-y-1">
                  <div className="flex items-center justify-between text-xs font-bold text-brand-muted">
                    <span>AI INDEXING &amp; JOBS</span>
                    <Layers className="h-4 w-4 text-brand-blue" />
                  </div>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {analytics.indexed_resources_count} Indexed
                  </p>
                  <p className="text-xs text-brand-muted">
                    {analytics.pending_indexing_count} awaiting index ·{" "}
                    <span
                      className={
                        analytics.failed_processing_jobs > 0 ? "font-bold text-brand-coral" : ""
                      }
                    >
                      {analytics.failed_processing_jobs} failed job(s)
                    </span>
                  </p>
                </CardContent>
              </Card>
            </div>

            {/* Bulk PDF + CSV Import Panel */}
            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Upload className="h-5 w-5 text-brand-blue" />
                    Bulk Educational PDF &amp; CSV Metadata Import
                  </CardTitle>
                  <p className="mt-1 text-xs text-brand-muted">
                    Attach a metadata CSV matching the template plus corresponding PDF files.
                    Duplicates are skipped automatically; new documents enter Pending Review for
                    manual verification.
                  </p>
                </div>
                <Button variant="outline" size="sm" asChild>
                  <a href={contentApi.getImportTemplateUrl()} download>
                    <Download className="h-4 w-4" />
                    Download CSV Template
                  </a>
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleBulkImport} className="grid gap-4 md:grid-cols-3">
                  <div className="space-y-1.5">
                    <label className="text-xs font-bold text-brand-ink">
                      1. Metadata CSV File (.csv)
                    </label>
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                      className="block w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-xs"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-bold text-brand-ink">
                      2. Educational PDF Documents (Multiple)
                    </label>
                    <input
                      type="file"
                      accept=".pdf,application/pdf"
                      multiple
                      onChange={(e) => setPdfFiles(Array.from(e.target.files || []))}
                      className="block w-full rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-xs"
                    />
                    {pdfFiles.length > 0 ? (
                      <p className="text-[11px] font-semibold text-brand-blue">
                        {pdfFiles.length} PDF file(s) selected
                      </p>
                    ) : null}
                  </div>
                  <div className="flex items-end">
                    <Button type="submit" disabled={uploading} className="w-full">
                      {uploading ? `Uploading ${uploadPct}%...` : "Run Validated Bulk Import"}
                    </Button>
                  </div>
                </form>

                {importResult ? (
                  <div className="space-y-3 rounded-2xl border border-brand-cream-dark bg-brand-cream/40 p-4">
                    <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
                      <Badge variant="green">Imported: {importResult.imported_count}</Badge>
                      <Badge variant="cream">Duplicates Skipped: {importResult.duplicate_count}</Badge>
                      <Badge variant="coral">Failed: {importResult.failed_count}</Badge>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-brand-cream-dark text-brand-muted">
                            <th className="py-2 pr-3">Row</th>
                            <th className="py-2 pr-3">Type</th>
                            <th className="py-2 pr-3">Title</th>
                            <th className="py-2 pr-3">File</th>
                            <th className="py-2 pr-3">Outcome</th>
                            <th className="py-2">Details</th>
                          </tr>
                        </thead>
                        <tbody>
                          {importResult.rows.map((r) => (
                            <tr key={`${r.row_number}-${r.document_filename}`} className="border-b border-brand-cream-dark/60">
                              <td className="py-2 pr-3 font-bold">#{r.row_number}</td>
                              <td className="py-2 pr-3">{r.content_type}</td>
                              <td className="py-2 pr-3 font-semibold text-brand-ink">{r.title}</td>
                              <td className="py-2 pr-3 font-mono text-[11px]">{r.document_filename}</td>
                              <td className="py-2 pr-3">
                                <Badge
                                  variant={
                                    r.outcome === "imported"
                                      ? "green"
                                      : r.outcome === "duplicate"
                                        ? "cream"
                                        : "coral"
                                  }
                                >
                                  {r.outcome}
                                </Badge>
                              </td>
                              <td className="py-2 text-brand-muted">{r.message}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            {/* Missing Syllabus Content Coverage Matrix */}
            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <AlertTriangle className="h-5 w-5 text-brand-coral" />
                    Missing Educational Resources by Board, Class &amp; Subject
                  </CardTitle>
                  <p className="mt-1 text-xs text-brand-muted">
                    Real counts of published resources per syllabus slot so you can prioritize
                    missing textbooks and board papers.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <select
                    value={boardId}
                    onChange={(e) => setBoardId(e.target.value)}
                    className="rounded-xl border border-brand-cream-dark bg-white px-3 py-1.5 text-xs font-semibold"
                  >
                    <option value="">All Punjab Boards</option>
                    {boards.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.name}
                      </option>
                    ))}
                  </select>
                  <select
                    value={classId}
                    onChange={(e) => setClassId(e.target.value)}
                    className="rounded-xl border border-brand-cream-dark bg-white px-3 py-1.5 text-xs font-semibold"
                  >
                    <option value="">All Classes (9–10)</option>
                    {classes.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
              </CardHeader>
              <CardContent>
                {analytics.coverage_gaps.length === 0 ? (
                  <div className="flex items-center gap-2 rounded-2xl bg-brand-green-soft p-4 text-sm font-bold text-brand-green-dark">
                    <CheckCircle2 className="h-5 w-5" />
                    All filtered syllabus slots have complete published textbooks, past papers,
                    model papers, and pairing schemes!
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-brand-cream-dark text-brand-muted">
                          <th className="py-2 pr-3">Board</th>
                          <th className="py-2 pr-3">Class</th>
                          <th className="py-2 pr-3">Subject</th>
                          <th className="py-2 pr-3 text-center">Textbooks</th>
                          <th className="py-2 pr-3 text-center">Past Papers</th>
                          <th className="py-2 pr-3 text-center">Model Papers</th>
                          <th className="py-2 pr-3 text-center">Pairing</th>
                          <th className="py-2">Missing</th>
                        </tr>
                      </thead>
                      <tbody>
                        {analytics.coverage_gaps.map((g) => (
                          <tr
                            key={`${g.board_id}-${g.class_id}-${g.subject_id}`}
                            className="border-b border-brand-cream-dark/60"
                          >
                            <td className="py-2.5 pr-3 font-semibold text-brand-ink">
                              {g.board_name}
                            </td>
                            <td className="py-2.5 pr-3">{g.class_name}</td>
                            <td className="py-2.5 pr-3 font-bold text-brand-blue">
                              {g.subject_name}
                            </td>
                            <td className="py-2.5 pr-3 text-center">{g.textbooks_count}</td>
                            <td className="py-2.5 pr-3 text-center">{g.past_papers_count}</td>
                            <td className="py-2.5 pr-3 text-center">{g.model_papers_count}</td>
                            <td className="py-2.5 pr-3 text-center">{g.pairing_schemes_count}</td>
                            <td className="py-2.5">
                              <div className="flex flex-wrap gap-1">
                                {g.missing_types.map((mt) => (
                                  <Badge key={mt} variant="coral">
                                    {mt.replace("_", " ")}
                                  </Badge>
                                ))}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        ) : null}
      </div>
    </AdminShell>
  );
}
