"use client";

import type {
  AdminKbResourceDetail,
  AdminKbResourceItem,
  AdminKbStatisticsResponse,
  DocumentProcessingStatus,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Database,
  Eye,
  FileSearch,
  Power,
  RefreshCw,
  RotateCw,
  Sparkles,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { adminKbApi } from "@/lib/ai-tutor-api";
import { getApiErrorMessage } from "@/lib/api-client";
import { formatDateReadable } from "@/lib/utils";

const STATUS_BADGE: Record<
  DocumentProcessingStatus,
  { label: string; variant: "green" | "blue" | "coral" | "cream" | "outline" }
> = {
  indexed: { label: "Indexed", variant: "green" },
  pending: { label: "Pending", variant: "cream" },
  extracting: { label: "Extracting", variant: "blue" },
  OCR_processing: { label: "OCR Processing", variant: "blue" },
  chunking: { label: "Chunking", variant: "blue" },
  embedding: { label: "Embedding", variant: "blue" },
  needs_review: { label: "Needs Review", variant: "coral" },
  failed: { label: "Failed", variant: "coral" },
};

export default function AdminAiKnowledgeBasePage() {
  const [stats, setStats] = useState<AdminKbStatisticsResponse | null>(null);
  const [resources, setResources] = useState<AdminKbResourceItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [selectedDetail, setSelectedDetail] = useState<AdminKbResourceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [statsData, resList] = await Promise.all([
        adminKbApi.getStatistics(),
        adminKbApi.listResources(
          statusFilter
            ? { processing_status: statusFilter as DocumentProcessingStatus }
            : undefined
        ),
      ]);
      setStats(statsData);
      setResources(resList);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load AI Knowledge Base dashboard."));
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleAction = async (
    action: "index" | "retry" | "reprocess",
    item: AdminKbResourceItem
  ) => {
    setBusyId(item.resource_id);
    setError(null);
    setNotice(null);
    try {
      const res =
        action === "index"
          ? await adminKbApi.triggerIndex(item.resource_id, item.resource_type)
          : action === "retry"
            ? await adminKbApi.triggerRetry(item.resource_id, item.resource_type)
            : await adminKbApi.triggerReprocess(item.resource_id, item.resource_type);
      setNotice(res.message);
      await loadData();
      if (selectedDetail?.resource_id === item.resource_id) {
        const refreshed = await adminKbApi.getResourceDetail(
          item.resource_id,
          item.resource_type
        );
        setSelectedDetail(refreshed);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, `Failed to ${action} resource.`));
    } finally {
      setBusyId(null);
    }
  };

  const handleToggle = async (item: AdminKbResourceItem) => {
    setBusyId(item.resource_id);
    setError(null);
    setNotice(null);
    try {
      const updated = await adminKbApi.toggleAiEnabled(
        item.resource_id,
        !item.ai_enabled,
        item.resource_type
      );
      setNotice(
        updated.ai_enabled
          ? `Enabled AI Tutor retrieval for '${item.title}'.`
          : `Disabled AI Tutor retrieval for '${item.title}'.`
      );
      await loadData();
      if (selectedDetail?.resource_id === item.resource_id) {
        setSelectedDetail(updated);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update AI retrieval access."));
    } finally {
      setBusyId(null);
    }
  };

  const handleInspect = async (item: AdminKbResourceItem) => {
    setError(null);
    try {
      const detail = await adminKbApi.getResourceDetail(item.resource_id, item.resource_type);
      setSelectedDetail(detail);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load resource inspection details."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-3xl font-extrabold text-brand-ink">AI Knowledge Base</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Index verified published PDFs into vector chunks, inspect chapter mappings &amp; text
              extraction quality, and manage AI Tutor retrieval access.
            </p>
          </div>
          <Button variant="outline" onClick={() => void loadData()}>
            <RefreshCw className="h-4 w-4" />
            Refresh Status
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {loading || !stats ? (
          <div className="py-20">
            <Spinner label="Loading AI Knowledge Base metrics..." />
          </div>
        ) : (
          <>
            {/* KPI Summary Cards */}
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Indexed Resources <CheckCircle2 className="h-4 w-4 text-brand-green" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-ink">
                    {stats.indexed_resources} / {stats.total_published_resources}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Pending: {stats.pending_resources} • Processing: {stats.processing_resources}
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Vector Chunks <Database className="h-4 w-4 text-brand-blue" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-ink">{stats.total_chunks}</p>
                  <p className="text-xs text-brand-muted">
                    Last run: {formatDateReadable(stats.last_indexing_activity)}
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Needs Attention <AlertTriangle className="h-4 w-4 text-brand-coral" />
                  </p>
                  <p className="text-2xl font-extrabold text-brand-coral">
                    {stats.failed_resources + stats.needs_review_resources}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Failed: {stats.failed_resources} • Review: {stats.needs_review_resources} •
                    Disabled: {stats.disabled_resources}
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1 p-5">
                  <p className="flex items-center justify-between text-xs font-bold uppercase text-brand-muted">
                    Active AI Stack <BrainCircuit className="h-4 w-4 text-brand-blue" />
                  </p>
                  <p className="truncate text-sm font-extrabold text-brand-ink">
                    {stats.embedding_provider} ({stats.embedding_model})
                  </p>
                  <p className="truncate text-xs text-brand-muted">
                    LLM: {stats.llm_provider} • {stats.llm_model}
                  </p>
                </CardContent>
              </Card>
            </section>

            {/* Aggregated Student Feedback Summary */}
            {Object.keys(stats.feedback_summary).length > 0 ? (
              <Card>
                <CardHeader className="py-4">
                  <CardTitle className="text-base">Aggregated Student Tutor Feedback</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-wrap gap-2">
                  {Object.entries(stats.feedback_summary).map(([key, count]) => (
                    <Badge key={key} variant={key === "helpful" ? "green" : "coral"}>
                      {key.replaceAll("_", " ")}: {count}
                    </Badge>
                  ))}
                </CardContent>
              </Card>
            ) : null}

            {/* Resources Table */}
            <Card>
              <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <CardTitle>Published Educational Resources</CardTitle>
                  <p className="mt-1 text-xs text-brand-muted">
                    Only published textbooks and learning materials are eligible for AI Tutor
                    indexing.
                  </p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    { value: "", label: "All" },
                    { value: "indexed", label: "Indexed" },
                    { value: "pending", label: "Pending" },
                    { value: "needs_review", label: "Needs Review" },
                    { value: "failed", label: "Failed" },
                  ].map((f) => (
                    <button
                      key={f.label}
                      type="button"
                      onClick={() => setStatusFilter(f.value)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                        statusFilter === f.value
                          ? "bg-brand-blue text-white"
                          : "border border-brand-cream-dark bg-white text-brand-ink"
                      }`}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>
              </CardHeader>

              <CardContent className="overflow-x-auto">
                {resources.length === 0 ? (
                  <p className="py-8 text-center text-sm text-brand-muted">
                    No published educational resources match this filter. Publish a textbook or
                    learning material in the CMS first.
                  </p>
                ) : (
                  <table className="w-full min-w-[820px] text-left text-xs">
                    <thead>
                      <tr className="border-b border-brand-cream-dark text-[11px] uppercase text-brand-muted">
                        <th className="py-3 pr-3">Resource</th>
                        <th className="py-3 pr-3">Board / Class / Subject</th>
                        <th className="py-3 pr-3">Status</th>
                        <th className="py-3 pr-3">Chunks / Pages</th>
                        <th className="py-3 pr-3">Last Indexed</th>
                        <th className="py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-brand-cream-dark/70">
                      {resources.map((item) => {
                        const st = STATUS_BADGE[item.processing_status];
                        const isBusy = busyId === item.resource_id;
                        return (
                          <tr key={`${item.resource_type}-${item.resource_id}`} className="align-top">
                            <td className="py-3.5 pr-3">
                              <p className="font-extrabold text-brand-ink">{item.title}</p>
                              <div className="mt-1 flex items-center gap-1.5">
                                <Badge variant="outline" className="px-2 py-0.5 text-[10px]">
                                  {item.resource_type.replace("_", " ")}
                                </Badge>
                                <span className="text-[11px] text-brand-muted">
                                  v{item.current_version}
                                </span>
                                {!item.ai_enabled ? (
                                  <Badge variant="coral" className="px-2 py-0.5 text-[10px]">
                                    AI Disabled
                                  </Badge>
                                ) : null}
                              </div>
                            </td>
                            <td className="py-3.5 pr-3 text-brand-ink">
                              <p className="font-semibold">
                                {item.class_name} • {item.subject_name}
                              </p>
                              <p className="text-brand-muted">
                                {item.board_name}
                                {item.session_name ? ` • ${item.session_name}` : ""}
                              </p>
                            </td>
                            <td className="py-3.5 pr-3">
                              <Badge variant={st.variant}>{st.label}</Badge>
                              {item.last_error ? (
                                <p className="mt-1 max-w-[220px] truncate text-[11px] text-brand-coral">
                                  {item.last_error}
                                </p>
                              ) : null}
                            </td>
                            <td className="py-3.5 pr-3 font-semibold text-brand-ink">
                              <p>{item.chunk_count} chunks</p>
                              <p className="text-[11px] font-normal text-brand-muted">
                                {item.extracted_pages}/{item.total_pages} pages
                                {item.ocr_pages > 0 ? ` (${item.ocr_pages} OCR)` : ""}
                              </p>
                            </td>
                            <td className="py-3.5 pr-3 text-brand-muted">
                              {formatDateReadable(item.last_indexed_at)}
                            </td>
                            <td className="py-3.5 text-right">
                              <div className="flex flex-wrap justify-end gap-1.5">
                                {item.processing_status === "pending" ? (
                                  <Button
                                    size="sm"
                                    variant="primary"
                                    disabled={isBusy}
                                    onClick={() => void handleAction("index", item)}
                                  >
                                    <Sparkles className="h-3.5 w-3.5" />
                                    Index
                                  </Button>
                                ) : item.processing_status === "failed" ? (
                                  <Button
                                    size="sm"
                                    variant="coral"
                                    disabled={isBusy}
                                    onClick={() => void handleAction("retry", item)}
                                  >
                                    <RotateCw className="h-3.5 w-3.5" />
                                    Retry
                                  </Button>
                                ) : (
                                  <Button
                                    size="sm"
                                    variant="outline"
                                    disabled={isBusy}
                                    onClick={() => void handleAction("reprocess", item)}
                                  >
                                    <RefreshCw className="h-3.5 w-3.5" />
                                    Reprocess
                                  </Button>
                                )}

                                <Button
                                  size="sm"
                                  variant="soft"
                                  onClick={() => void handleInspect(item)}
                                >
                                  <Eye className="h-3.5 w-3.5" />
                                  Inspect
                                </Button>

                                <Button
                                  size="sm"
                                  variant="ghost"
                                  disabled={isBusy}
                                  onClick={() => void handleToggle(item)}
                                >
                                  <Power className="h-3.5 w-3.5" />
                                  {item.ai_enabled ? "Disable" : "Enable"}
                                </Button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </CardContent>
            </Card>

            {/* Resource Inspector Drawer / Card */}
            {selectedDetail ? (
              <Card className="border-brand-blue/30">
                <CardHeader className="flex flex-row items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FileSearch className="h-5 w-5 text-brand-blue" />
                    <CardTitle>Inspection: {selectedDetail.title}</CardTitle>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => setSelectedDetail(null)}>
                    Close
                  </Button>
                </CardHeader>
                <CardContent className="space-y-5">
                  {selectedDetail.last_error ? (
                    <Alert variant="error">
                      <strong>Extraction / Indexing Error:</strong> {selectedDetail.last_error}
                    </Alert>
                  ) : null}
                  {selectedDetail.quality_notes ? (
                    <Alert variant="info">
                      <strong>Extraction Quality Notes:</strong> {selectedDetail.quality_notes}
                    </Alert>
                  ) : null}

                  <div className="grid gap-4 lg:grid-cols-2">
                    <div className="space-y-2">
                      <h3 className="text-sm font-extrabold text-brand-ink">Chapter Mapping</h3>
                      {selectedDetail.chapter_mapping.length === 0 ? (
                        <p className="text-xs text-brand-muted">No chunks indexed yet.</p>
                      ) : (
                        <div className="space-y-2">
                          {selectedDetail.chapter_mapping.map((m, idx) => (
                            <div
                              key={`${m.chapter_id ?? "unmapped"}-${idx}`}
                              className="flex items-center justify-between rounded-xl border border-brand-cream-dark bg-brand-cream/40 px-3 py-2 text-xs"
                            >
                              <div>
                                <p className="font-bold text-brand-ink">{m.chapter_title}</p>
                                <p className="text-brand-muted">
                                  Pages {m.page_start ?? "?"}–{m.page_end ?? "?"}
                                </p>
                              </div>
                              <Badge variant="blue">{m.chunk_count} chunks</Badge>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="space-y-2">
                      <h3 className="text-sm font-extrabold text-brand-ink">
                        Extracted Text Preview
                      </h3>
                      <pre className="max-h-60 overflow-auto whitespace-pre-wrap rounded-xl border border-brand-cream-dark bg-brand-cream/30 p-3 font-mono text-[11px] leading-relaxed text-brand-ink">
                        {selectedDetail.extracted_preview ??
                          "No extracted text preview available yet."}
                      </pre>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ) : null}
          </>
        )}
      </div>
    </AdminShell>
  );
}
