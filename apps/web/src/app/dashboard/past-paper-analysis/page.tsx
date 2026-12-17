"use client";

import type { PastPaperAnalysisOverview, Subject } from "@smartstudy/shared-types";
import { AlertTriangle, Bot, FileSearch, Info, Play } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import {
  ChapterPerformanceChart,
  TopicFrequencyChart,
  YearWiseAnalysisChart,
} from "@/components/assessment/analysis-charts";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { assessmentApi } from "@/lib/assessment-api";

export default function StudentPastPaperAnalysisPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [subjectId, setSubjectId] = useState("");
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [overview, setOverview] = useState<PastPaperAnalysisOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const res = await apiClient.get<{ subjects: Subject[] }>("/students/profile");
        const list = res.data.subjects || [];
        setSubjects(list);
        if (list[0]) setSubjectId(list[0].id);
      } catch {
        // fallback to all enrolled subjects
      }
    })();
  }, []);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await assessmentApi.getPastPaperOverview({
        subject_id: subjectId || undefined,
        year_from: yearFrom ? Number(yearFrom) : undefined,
        year_to: yearTo ? Number(yearTo) : undefined,
      });
      setOverview(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load past paper historical analysis."));
    } finally {
      setLoading(false);
    }
  }, [subjectId, yearFrom, yearTo]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Past Paper Historical Intelligence
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Explore factual topic frequencies, chapter weightage, and exam trends calculated
              strictly from verified Punjab board past papers.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm font-semibold"
            >
              <option value="">All My Subjects</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              placeholder="From Year"
              value={yearFrom}
              onChange={(e) => setYearFrom(e.target.value)}
              className="w-28 rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            />
            <input
              type="number"
              placeholder="To Year"
              value={yearTo}
              onChange={(e) => setYearTo(e.target.value)}
              className="w-28 rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
            />
          </div>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading || !overview ? (
          <div className="flex justify-center py-16">
            <Spinner />
          </div>
        ) : (
          <>
            {/* Transparent Historical Accuracy Disclaimer (Always Shown) */}
            <div className="flex items-start gap-3 rounded-2xl border border-brand-blue/25 bg-brand-blue-soft/40 p-4 text-xs leading-relaxed text-brand-ink">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-blue" />
              <div className="space-y-1">
                <p className="font-bold text-brand-blue">Historical Trend Transparency Notice</p>
                <p>{overview.accuracy_disclaimer}</p>
              </div>
            </div>

            {overview.data_limitation_note ? (
              <div className="flex items-start gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{overview.data_limitation_note}</span>
              </div>
            ) : null}

            {/* Summary KPIs */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Papers Analyzed</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                    {overview.papers_analyzed}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {overview.year_from && overview.year_to
                      ? `${overview.year_from} – ${overview.year_to}`
                      : "Verified papers only"}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">
                    Verified Questions
                  </p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                    {overview.verified_questions_analyzed}
                  </p>
                  <p className="text-xs text-brand-muted">Linked to real exam papers</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Board & Class</p>
                  <p className="mt-1 truncate text-base font-extrabold text-brand-ink">
                    {overview.board_name}
                  </p>
                  <p className="text-xs text-brand-muted">
                    {overview.class_name}
                    {overview.subject_name ? ` • ${overview.subject_name}` : ""}
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Question Types</p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {overview.question_types.length === 0 ? (
                      <span className="text-xs text-brand-muted">None yet</span>
                    ) : (
                      overview.question_types.map((qt) => (
                        <Badge key={qt.question_type} variant="cream">
                          {qt.question_type}: {qt.share_percentage}%
                        </Badge>
                      ))
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Charts */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    Historically Frequent Topics (Paper Coverage)
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <TopicFrequencyChart items={overview.top_topics} />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Year-Wise Verified Questions</CardTitle>
                </CardHeader>
                <CardContent>
                  <YearWiseAnalysisChart trends={overview.yearly_trends} />
                </CardContent>
              </Card>
            </div>

            {/* Topic Frequency Table */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Detailed Topic Appearance Breakdown</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {overview.top_topics.length === 0 ? (
                  <div className="py-8 text-center space-y-2">
                    <FileSearch className="mx-auto h-7 w-7 text-brand-muted" />
                    <p className="text-sm text-brand-muted">
                      No verified historical past paper data found for this filter yet.
                    </p>
                  </div>
                ) : (
                  overview.top_topics.map((topic) => (
                    <div
                      key={`${topic.topic_id ?? topic.topic_name}`}
                      className="flex flex-col gap-3 rounded-2xl border border-brand-cream-dark p-4 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-brand-ink">{topic.topic_name}</span>
                          <Badge variant="blue">{topic.historical_label}</Badge>
                        </div>
                        <p className="text-xs text-brand-muted">
                          {topic.chapter_title ? `${topic.chapter_title} • ` : ""}
                          Appeared <strong>{topic.appearances}x</strong> in{" "}
                          <strong>{topic.papers_with_topic}</strong> of {overview.papers_analyzed}{" "}
                          analyzed paper(s) ({topic.paper_coverage_percentage}%) • Years:{" "}
                          {topic.years_found.join(", ")}
                          {topic.average_marks_per_paper !== null
                            ? ` • Avg ${topic.average_marks_per_paper} marks/paper`
                            : ""}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {topic.topic_id && subjectId ? (
                          <Link
                            href={`/dashboard/practice/setup?mode=topic&subject_id=${subjectId}&topic_id=${topic.topic_id}`}
                            className="inline-flex items-center gap-1 rounded-xl bg-brand-blue px-3 py-1.5 text-xs font-bold text-white hover:bg-brand-blue/90"
                          >
                            <Play className="h-3.5 w-3.5" />
                            Practice Topic
                          </Link>
                        ) : null}
                        <Link
                          href={`/dashboard/ai-tutor?prompt=${encodeURIComponent(
                            `Explain key exam concepts for ${topic.topic_name}`
                          )}`}
                          className="inline-flex items-center gap-1 rounded-xl border border-brand-cream-dark px-3 py-1.5 text-xs font-semibold text-brand-ink hover:bg-brand-cream"
                        >
                          <Bot className="h-3.5 w-3.5" />
                          Ask AI Tutor
                        </Link>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Chapter Share & Supporting Papers */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Chapter-Wise Share of Verified Questions</CardTitle>
                </CardHeader>
                <CardContent>
                  <ChapterPerformanceChart chapters={overview.chapter_distribution} />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Supporting Verified Past Papers</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {overview.supporting_papers.length === 0 ? (
                    <p className="text-sm text-brand-muted">No supporting past papers yet.</p>
                  ) : (
                    overview.supporting_papers.map((p) => (
                      <div
                        key={p.id}
                        className="flex items-center justify-between rounded-xl bg-brand-cream/60 px-3.5 py-2.5 text-sm"
                      >
                        <div>
                          <p className="font-semibold text-brand-ink">{p.title}</p>
                          <p className="text-xs text-brand-muted">
                            {p.exam_year} • {p.exam_type}
                          </p>
                        </div>
                        <Badge variant="green">{p.verified_questions_count} Qs</Badge>
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </>
        )}
      </div>
    </StudentShell>
  );
}
