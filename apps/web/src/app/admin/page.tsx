"use client";

import type {
  AdminContentStatistics,
  AdminContentSummaryItem,
  AdminDashboardStats,
  AdminRecentContentResponse,
} from "@smartstudy/shared-types";
import {
  BookOpen,
  Building2,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  Layers,
  ListOrdered,
  Users,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { ContentStatusBadge } from "@/components/admin/content-status-badge";
import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { adminApi, getApiErrorMessage } from "@/lib/api-client";
import { contentApi, formatResourceType } from "@/lib/content-api";
import { formatDateReadable } from "@/lib/utils";

export default function AdminDashboardPage() {
  const [stats, setStats] = useState<AdminDashboardStats | null>(null);
  const [contentStats, setContentStats] = useState<AdminContentStatistics | null>(null);
  const [recentContent, setRecentContent] = useState<AdminRecentContentResponse | null>(null);
  const [pendingItems, setPendingItems] = useState<AdminContentSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [platformData, cmsData, recentData, pendingData] = await Promise.all([
        adminApi.getStats(),
        contentApi.getAdminContentStatistics(),
        contentApi.getAdminRecentContent(),
        contentApi.getAdminPendingReview(true),
      ]);
      setStats(platformData);
      setContentStats(cmsData);
      setRecentContent(recentData);
      setPendingItems(pendingData);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load platform statistics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadStats();
  }, [loadStats]);

  return (
    <AdminShell>
      <div className="space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
              Platform &amp; CMS Overview
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Real-time database metrics across students, Punjab academic records, and the digital
              learning library.
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="primary" size="sm" asChild>
              <Link href="/admin/content/books">Upload Textbook</Link>
            </Button>
            <Button variant="outline" size="sm" onClick={() => void loadStats()}>
              Refresh Data
            </Button>
          </div>
        </div>

        {loading ? (
          <div className="py-20">
            <Spinner label="Loading platform & content metrics..." />
          </div>
        ) : error || !stats || !contentStats ? (
          <Alert variant="error">{error ?? "Unable to load dashboard stats."}</Alert>
        ) : (
          <>
            {/* Content Library KPIs */}
            <section className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold uppercase tracking-wider text-brand-muted">
                  Educational Content Library
                </h2>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="green">{contentStats.published_count} Published</Badge>
                  <Badge variant="coral">{contentStats.pending_review_count} Pending Review</Badge>
                  <Badge variant="blue">{contentStats.draft_count} Drafts</Badge>
                  <Badge variant="cream">{contentStats.archived_count} Archived</Badge>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
                {[
                  {
                    label: "Textbooks",
                    value: contentStats.total_books,
                    icon: BookOpen,
                    href: "/admin/content/books",
                    color: "text-brand-blue bg-brand-blue-soft",
                  },
                  {
                    label: "Chapters",
                    value: contentStats.total_chapters,
                    icon: ListOrdered,
                    href: "/admin/content/chapters",
                    color: "text-brand-green-dark bg-brand-green-soft",
                  },
                  {
                    label: "Materials",
                    value: contentStats.total_learning_materials,
                    icon: FolderKanban,
                    href: "/admin/content/materials",
                    color: "text-brand-coral bg-brand-coral-soft",
                  },
                  {
                    label: "Past Papers",
                    value: contentStats.total_past_papers,
                    icon: FileText,
                    href: "/admin/content/past-papers",
                    color: "text-brand-blue bg-brand-blue-soft",
                  },
                  {
                    label: "Model Papers",
                    value: contentStats.total_model_papers,
                    icon: FileSpreadsheet,
                    href: "/admin/content/model-papers",
                    color: "text-brand-green-dark bg-brand-green-soft",
                  },
                  {
                    label: "Pairing Schemes",
                    value: contentStats.total_pairing_schemes,
                    icon: Layers,
                    href: "/admin/content/pairing-schemes",
                    color: "text-brand-coral bg-brand-coral-soft",
                  },
                ].map((item) => {
                  const Icon = item.icon;
                  return (
                    <Link key={item.label} href={item.href}>
                      <Card className="h-full transition-shadow hover:shadow-soft">
                        <CardContent className="space-y-2 p-4">
                          <div className="flex items-center justify-between">
                            <span className="text-[11px] font-bold uppercase tracking-wider text-brand-muted">
                              {item.label}
                            </span>
                            <span
                              className={`flex h-8 w-8 items-center justify-center rounded-lg ${item.color}`}
                            >
                              <Icon className="h-4 w-4" />
                            </span>
                          </div>
                          <p className="text-2xl font-extrabold text-brand-ink">{item.value}</p>
                        </CardContent>
                      </Card>
                    </Link>
                  );
                })}
              </div>
            </section>

            {/* Pending Review & Distribution */}
            <div className="grid gap-6 lg:grid-cols-12">
              <Card className="lg:col-span-7">
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-5 w-5 text-brand-coral" />
                    Pending Review &amp; Drafts ({pendingItems.length})
                  </CardTitle>
                  <Button variant="outline" size="sm" asChild>
                    <Link href="/admin/content/review">Open Review Queue</Link>
                  </Button>
                </CardHeader>
                <CardContent>
                  {pendingItems.length === 0 ? (
                    <p className="py-6 text-center text-sm text-brand-muted">
                      All uploaded educational resources have been reviewed.
                    </p>
                  ) : (
                    <div className="divide-y divide-brand-cream-dark/60">
                      {pendingItems.slice(0, 6).map((item) => (
                        <div
                          key={`${item.resource_type}-${item.id}`}
                          className="flex items-center justify-between gap-3 py-3 text-sm"
                        >
                          <div className="min-w-0">
                            <p className="truncate font-bold text-brand-ink">{item.title}</p>
                            <p className="text-xs text-brand-muted">
                              {formatResourceType(item.resource_type)} • {item.class_name} •{" "}
                              {item.subject_name} • {item.board_name}
                            </p>
                          </div>
                          <ContentStatusBadge status={item.status} />
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card className="lg:col-span-5">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CheckCircle2 className="h-5 w-5 text-brand-green" />
                    Content Distribution
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <p className="mb-2 text-xs font-bold uppercase tracking-wider text-brand-muted">
                      By Class
                    </p>
                    <div className="space-y-2">
                      {contentStats.distribution_by_class.map((cls) => (
                        <div
                          key={cls.id}
                          className="flex items-center justify-between rounded-xl bg-brand-cream/60 px-3.5 py-2 text-sm"
                        >
                          <span className="font-bold text-brand-ink">{cls.name}</span>
                          <span className="text-xs font-semibold text-brand-muted">
                            {cls.published_count} published / {cls.total_count} total
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <p className="mb-2 text-xs font-bold uppercase tracking-wider text-brand-muted">
                      Top Subjects with Content
                    </p>
                    {contentStats.distribution_by_subject.length === 0 ? (
                      <p className="text-xs text-brand-muted">No subject content uploaded yet.</p>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        {contentStats.distribution_by_subject.slice(0, 8).map((sub) => (
                          <Badge key={sub.id} variant="blue">
                            {sub.name}: {sub.published_count}/{sub.total_count}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Recently Uploaded & Updated Content */}
            {recentContent ? (
              <Card>
                <CardHeader>
                  <CardTitle>Recently Uploaded Content</CardTitle>
                </CardHeader>
                <CardContent>
                  {recentContent.recently_uploaded.length === 0 ? (
                    <p className="py-6 text-center text-sm text-brand-muted">
                      No content uploaded yet. Start by uploading a verified textbook PDF.
                    </p>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                          <tr>
                            <th className="py-3 pr-4">Title</th>
                            <th className="py-3 pr-4">Type</th>
                            <th className="py-3 pr-4">Academic Scope</th>
                            <th className="py-3 pr-4">Status</th>
                            <th className="py-3">Uploaded</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-brand-cream-dark/60">
                          {recentContent.recently_uploaded.slice(0, 8).map((item) => (
                            <tr key={`${item.resource_type}-${item.id}`}>
                              <td className="py-3 pr-4 font-bold text-brand-ink">{item.title}</td>
                              <td className="py-3 pr-4">
                                <Badge variant="cream">{formatResourceType(item.resource_type)}</Badge>
                              </td>
                              <td className="py-3 pr-4 text-xs text-brand-muted">
                                {item.class_name} • {item.subject_name} • {item.board_name}
                              </td>
                              <td className="py-3 pr-4">
                                <ContentStatusBadge status={item.status} />
                              </td>
                              <td className="py-3 text-xs text-brand-muted">
                                {formatDateReadable(item.created_at)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </CardContent>
              </Card>
            ) : null}

            {/* Phase 1 Platform Overview: Students & Punjab Academics */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-5 space-y-1">
                  <div className="flex items-center justify-between text-brand-muted">
                    <span className="text-xs font-bold uppercase">Total Students</span>
                    <Users className="h-4 w-4 text-brand-blue" />
                  </div>
                  <p className="text-3xl font-extrabold">{stats.total_students}</p>
                  <p className="text-xs text-brand-muted">{stats.onboarded_students} onboarded</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5 space-y-1">
                  <div className="flex items-center justify-between text-brand-muted">
                    <span className="text-xs font-bold uppercase">Education Boards</span>
                    <Building2 className="h-4 w-4 text-brand-coral" />
                  </div>
                  <p className="text-3xl font-extrabold">{stats.total_boards}</p>
                  <p className="text-xs text-brand-muted">{stats.active_boards} active</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5 space-y-1">
                  <span className="text-xs font-bold uppercase text-brand-muted">
                    Classes &amp; Sessions
                  </span>
                  <p className="text-3xl font-extrabold">
                    {stats.total_classes} / {stats.total_sessions}
                  </p>
                  <p className="text-xs text-brand-muted">Active academic catalog</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-5 space-y-1">
                  <span className="text-xs font-bold uppercase text-brand-muted">
                    Configured Subjects
                  </span>
                  <p className="text-3xl font-extrabold">{stats.total_subjects}</p>
                  <p className="text-xs text-brand-muted">Across Punjab curriculum</p>
                </CardContent>
              </Card>
            </div>
          </>
        )}
      </div>
    </AdminShell>
  );
}
