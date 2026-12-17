"use client";

import type {
  AdminPastPaperAnalysisDashboard,
  QuestionAdminItem,
} from "@smartstudy/shared-types";
import {
  AlertTriangle,
  CheckCircle2,
  FileSearch,
  Play,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { YearWiseAnalysisChart } from "@/components/assessment/analysis-charts";
import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function AdminPastPaperAnalysisPage() {
  const [dashboard, setDashboard] = useState<AdminPastPaperAnalysisDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyPaperId, setBusyPaperId] = useState<string | null>(null);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);
  const [extracted, setExtracted] = useState<QuestionAdminItem[]>([]);
  const [loadingExtracted, setLoadingExtracted] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await assessmentApi.getAdminPastPaperDashboard();
      setDashboard(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load past paper analysis dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const loadExtractedForPaper = async (paperId: string) => {
    setSelectedPaperId(paperId);
    setLoadingExtracted(true);
    setActionMsg(null);
    try {
      const qs = await assessmentApi.getPastPaperExtractedQuestions(paperId);
      setExtracted(qs);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to fetch extracted questions."));
    } finally {
      setLoadingExtracted(false);
    }
  };

  const handleProcess = async (paperId: string, isRetry: boolean) => {
    setBusyPaperId(paperId);
    setActionMsg(null);
    setError(null);
    try {
      if (isRetry) {
        await assessmentApi.retryPastPaperProcessing(paperId);
      } else {
        await assessmentApi.processPastPaper(paperId);
      }
      setActionMsg("Extraction job triggered. Refreshing dashboard...");
      await loadDashboard();
      if (selectedPaperId === paperId) {
        await loadExtractedForPaper(paperId);
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to start past paper extraction."));
    } finally {
      setBusyPaperId(null);
    }
  };

  const handleSelectCorrectOption = async (q: QuestionAdminItem, optionId: string) => {
    try {
      const updated = await assessmentApi.updateQuestion(q.id, {
        options: q.options.map((opt, idx) => ({
          option_label: opt.option_label,
          option_text: opt.option_text,
          display_order: idx,
          is_correct: opt.id === optionId,
        })),
      });
      setExtracted((prev) => prev.map((item) => (item.id === q.id ? updated : item)));
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to save correct answer key."));
    }
  };

  const handleVerify = async (q: QuestionAdminItem) => {
    setError(null);
    try {
      const verified = await assessmentApi.verifyQuestion(q.id, {
        accept_suggested_mapping: true,
      });
      setExtracted((prev) => prev.map((item) => (item.id === q.id ? verified : item)));
      setActionMsg("Question verified and published to the student Question Bank.");
      await loadDashboard();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to verify question."));
    }
  };

  const handleReject = async (q: QuestionAdminItem) => {
    try {
      const rejected = await assessmentApi.rejectQuestion(q.id);
      setExtracted((prev) => prev.map((item) => (item.id === q.id ? rejected : item)));
      await loadDashboard();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to reject question."));
    }
  };

  const statusBadgeVariant = (st: string) => {
    if (st === "verified") return "green" as const;
    if (st === "failed") return "coral" as const;
    if (st === "needs_review") return "blue" as const;
    return "cream" as const;
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Past Paper Intelligence & Extraction
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Extract questions from published board past papers, verify syllabus mappings, and
              approve answer keys before publishing.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={() => void loadDashboard()}>
            <RefreshCw className="h-4 w-4" />
            Refresh
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {actionMsg ? <Alert variant="success">{actionMsg}</Alert> : null}

        {loading || !dashboard ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">Past Papers</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-ink">
                    {dashboard.total_past_papers}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {dashboard.processed_papers} processed • {dashboard.failed_jobs} failed
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">Awaiting Review</p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-blue">
                    {dashboard.awaiting_review_papers}
                  </p>
                  <p className="text-xs text-brand-muted">Papers with pending questions</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">
                    Extracted Questions
                  </p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-ink">
                    {dashboard.total_extracted_questions}
                  </p>
                  <p className="text-xs text-brand-muted">Across all processed PDFs</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5">
                  <p className="text-xs font-bold uppercase text-brand-muted">
                    Verified in Bank
                  </p>
                  <p className="mt-1 text-3xl font-extrabold text-brand-green-dark">
                    {dashboard.verified_questions}
                  </p>
                  <p className="text-xs text-brand-muted">Live for student practice & trends</p>
                </CardContent>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle className="text-base">Year-Wise Paper & Question Coverage</CardTitle>
                </CardHeader>
                <CardContent>
                  <YearWiseAnalysisChart trends={dashboard.year_distribution} />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Verified Questions by Subject</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {dashboard.subject_distribution.length === 0 ? (
                    <p className="text-sm text-brand-muted">No verified past paper questions yet.</p>
                  ) : (
                    dashboard.subject_distribution.map((row) => (
                      <div
                        key={row.subject_name}
                        className="flex items-center justify-between rounded-xl bg-brand-cream/60 px-3 py-2 text-sm"
                      >
                        <span className="font-semibold text-brand-ink">{row.subject_name}</span>
                        <Badge variant="blue">{row.question_count}</Badge>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Past Papers Processing Queue</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {dashboard.papers.length === 0 ? (
                  <p className="text-sm text-brand-muted">
                    No past papers uploaded yet. Upload & publish past papers under Content CMS first.
                  </p>
                ) : (
                  dashboard.papers.map((paper) => (
                    <div
                      key={paper.past_paper_id}
                      className="flex flex-col gap-3 rounded-2xl border border-brand-cream-dark p-4 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-brand-ink">{paper.past_paper_title}</span>
                          <Badge variant={statusBadgeVariant(paper.status)}>
                            {paper.status.replace("_", " ")}
                          </Badge>
                          <Badge variant="cream">{paper.exam_year}</Badge>
                        </div>
                        <p className="text-xs text-brand-muted">
                          {paper.board_name} • {paper.class_name} • {paper.subject_name} •{" "}
                          {paper.extracted_questions_count} extracted /{" "}
                          {paper.verified_questions_count} verified
                        </p>
                        {paper.error_message ? (
                          <p className="text-xs font-medium text-brand-coral">
                            Error: {paper.error_message}
                          </p>
                        ) : null}
                        {paper.quality_notes ? (
                          <p className="text-xs text-amber-800">{paper.quality_notes}</p>
                        ) : null}
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={busyPaperId === paper.past_paper_id}
                          onClick={() =>
                            void handleProcess(
                              paper.past_paper_id,
                              paper.status === "failed" || paper.job_id !== null
                            )
                          }
                        >
                          <Play className="h-3.5 w-3.5" />
                          {busyPaperId === paper.past_paper_id
                            ? "Processing..."
                            : paper.job_id
                              ? "Re-Extract"
                              : "Extract Questions"}
                        </Button>
                        <Button
                          size="sm"
                          onClick={() => void loadExtractedForPaper(paper.past_paper_id)}
                        >
                          <FileSearch className="h-3.5 w-3.5" />
                          Review ({paper.extracted_questions_count})
                        </Button>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {selectedPaperId ? (
              <Card className="border-brand-blue/30">
                <CardHeader>
                  <CardTitle className="text-base">
                    Extracted Questions Verification Workspace
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {loadingExtracted ? (
                    <div className="flex justify-center py-8">
                      <Spinner />
                    </div>
                  ) : extracted.length === 0 ? (
                    <p className="text-sm text-brand-muted">
                      No extracted questions found for this paper yet. Click Extract Questions first.
                    </p>
                  ) : (
                    extracted.map((q) => (
                      <div
                        key={q.id}
                        className="rounded-2xl border border-brand-cream-dark bg-white p-4 space-y-3"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge variant="cream">{q.question_type}</Badge>
                            <Badge
                              variant={
                                q.verification_status === "verified"
                                  ? "green"
                                  : q.verification_status === "rejected"
                                    ? "coral"
                                    : "blue"
                              }
                            >
                              {q.verification_status}
                            </Badge>
                            {q.source_page ? (
                              <span className="text-xs text-brand-muted">Page {q.source_page}</span>
                            ) : null}
                            {q.marks !== null ? (
                              <span className="text-xs font-semibold text-brand-ink">
                                {q.marks} marks
                              </span>
                            ) : null}
                          </div>

                          <div className="flex items-center gap-2">
                            {q.verification_status !== "verified" ? (
                              <Button size="sm" onClick={() => void handleVerify(q)}>
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                Verify & Publish
                              </Button>
                            ) : null}
                            {q.verification_status !== "rejected" ? (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => void handleReject(q)}
                              >
                                <XCircle className="h-3.5 w-3.5" />
                                Reject
                              </Button>
                            ) : null}
                          </div>
                        </div>

                        <p className="text-sm font-bold text-brand-ink">{q.question_text}</p>

                        {q.has_diagram ? (
                          <div className="flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-900">
                            <AlertTriangle className="h-4 w-4 shrink-0" />
                            <span>{q.diagram_note || "Diagram referenced — verify PDF page."}</span>
                          </div>
                        ) : null}

                        {(q.suggested_chapter_title || q.suggested_topic_name) && !q.topic_id ? (
                          <p className="text-xs text-brand-blue">
                            Suggested Mapping:{" "}
                            {[q.suggested_chapter_title, q.suggested_topic_name]
                              .filter(Boolean)
                              .join(" → ")}{" "}
                            {q.mapping_confidence
                              ? `(${Math.round(q.mapping_confidence * 100)}% confidence)`
                              : ""}
                          </p>
                        ) : null}

                        {q.question_type === "mcq" && q.options.length > 0 ? (
                          <div className="space-y-1.5">
                            <p className="text-[11px] font-bold uppercase text-brand-muted">
                              Click the correct option to set the verified answer key:
                            </p>
                            <div className="grid gap-2 sm:grid-cols-2">
                              {q.options.map((opt) => (
                                <button
                                  key={opt.id}
                                  type="button"
                                  onClick={() => void handleSelectCorrectOption(q, opt.id)}
                                  className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-left text-xs font-medium ${
                                    opt.is_correct
                                      ? "border-brand-green bg-brand-green-soft text-brand-green-dark font-bold"
                                      : "border-brand-cream-dark bg-brand-cream/30 text-brand-ink hover:border-brand-blue"
                                  }`}
                                >
                                  <span className="font-bold">{opt.option_label}.</span>
                                  <span className="flex-1">{opt.option_text}</span>
                                  {opt.is_correct ? <CheckCircle2 className="h-4 w-4" /> : null}
                                </button>
                              ))}
                            </div>
                          </div>
                        ) : null}
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            ) : null}
          </>
        )}
      </div>
    </AdminShell>
  );
}
