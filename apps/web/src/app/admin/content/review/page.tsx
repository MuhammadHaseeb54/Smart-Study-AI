"use client";

import type { AdminContentSummaryItem } from "@smartstudy/shared-types";
import { Archive, CheckCircle2, Eye, Send } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { ContentStatusBadge } from "@/components/admin/content-status-badge";
import { AdminShell } from "@/components/layout/admin-shell";
import { PdfPreviewModal } from "@/components/pdf/pdf-preview-modal";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { contentApi, formatResourceType } from "@/lib/content-api";
import { formatDateReadable } from "@/lib/utils";

export default function AdminContentReviewPage() {
  const [items, setItems] = useState<AdminContentSummaryItem[]>([]);
  const [includeDrafts, setIncludeDrafts] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [previewItem, setPreviewItem] = useState<AdminContentSummaryItem | null>(null);

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await contentApi.getAdminPendingReview(includeDrafts));
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [includeDrafts]);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  const handleTransition = async (
    item: AdminContentSummaryItem,
    action: "submit-review" | "publish" | "archive"
  ) => {
    setBusyId(item.id);
    setError(null);
    setSuccess(null);
    try {
      await contentApi.transitionResource(item.resource_type, item.id, action);
      setSuccess(
        action === "publish"
          ? `Verified and published "${item.title}". It is now visible to students.`
          : action === "submit-review"
            ? `Moved "${item.title}" to Pending Review.`
            : `Archived "${item.title}".`
      );
      await loadQueue();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">
              Content Review &amp; Publication
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Verify document quality, source attribution, copyright permission, and Punjab board
              alignment before publishing to students.
            </p>
          </div>
          <label className="flex items-center gap-2 rounded-xl border border-brand-cream-dark bg-white px-4 py-2 text-sm font-semibold">
            <input
              type="checkbox"
              checked={includeDrafts}
              onChange={(e) => setIncludeDrafts(e.target.checked)}
              className="h-4 w-4 accent-brand-blue"
            />
            Include Draft items
          </label>
        </div>

        <Alert variant="info" title="Publication Lifecycle: Draft → Pending Review → Published → Archived">
          Students only ever see <strong>Published</strong> resources. Draft, Pending Review, and
          Archived files are strictly blocked from student endpoints.
        </Alert>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle>Review Queue ({items.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <Spinner label="Loading review queue..." />
            ) : items.length === 0 ? (
              <p className="py-12 text-center text-sm text-brand-muted">
                No items waiting for review. Everything has been processed!
              </p>
            ) : (
              <div className="space-y-4">
                {items.map((item) => (
                  <div
                    key={`${item.resource_type}-${item.id}`}
                    className="flex flex-col justify-between gap-4 rounded-2xl border border-brand-cream-dark bg-brand-cream/30 p-5 lg:flex-row lg:items-center"
                  >
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <ContentStatusBadge status={item.status} />
                        <Badge variant="blue">{formatResourceType(item.resource_type)}</Badge>
                        <Badge variant="cream">
                          {item.language === "urdu" ? "Urdu" : "English"}
                        </Badge>
                      </div>
                      <h3 className="text-lg font-extrabold text-brand-ink">{item.title}</h3>
                      <p className="text-xs font-semibold text-brand-muted">
                        {item.board_name} • {item.class_name} • {item.subject_name}
                        {item.session_name ? ` • ${item.session_name}` : ""}
                      </p>
                      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-brand-muted">
                        <span>
                          <strong>Source:</strong> {item.source_name || "Not provided"}
                        </span>
                        <span>
                          <strong>Copyright:</strong> {item.copyright_status.replaceAll("_", " ")}
                        </span>
                        <span>
                          <strong>Uploaded by:</strong> {item.uploaded_by_name || "Admin"} on{" "}
                          {formatDateReadable(item.created_at)}
                        </span>
                      </div>
                      {item.attribution ? (
                        <p className="text-xs italic text-brand-muted">
                          Attribution: {item.attribution}
                        </p>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setPreviewItem(item)}
                      >
                        <Eye className="h-4 w-4" />
                        Preview PDF
                      </Button>
                      {item.status === "draft" ? (
                        <Button
                          variant="soft"
                          size="sm"
                          disabled={busyId === item.id}
                          onClick={() => void handleTransition(item, "submit-review")}
                        >
                          <Send className="h-4 w-4" />
                          Mark Pending
                        </Button>
                      ) : null}
                      <Button
                        variant="green"
                        size="sm"
                        disabled={busyId === item.id}
                        onClick={() => void handleTransition(item, "publish")}
                      >
                        <CheckCircle2 className="h-4 w-4" />
                        Verify &amp; Publish
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={busyId === item.id}
                        onClick={() => void handleTransition(item, "archive")}
                      >
                        <Archive className="h-4 w-4" />
                        Archive
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <PdfPreviewModal
          open={Boolean(previewItem)}
          onClose={() => setPreviewItem(null)}
          title={previewItem?.title ?? ""}
          subtitle={
            previewItem
              ? `${formatResourceType(previewItem.resource_type)} • ${previewItem.board_name} • ${previewItem.class_name} • ${previewItem.subject_name}`
              : undefined
          }
          fileUrl={previewItem?.file_url ?? ""}
          metaTags={
            previewItem
              ? [
                  previewItem.copyright_status.replaceAll("_", " "),
                  previewItem.source_name || "Unverified source",
                ]
              : []
          }
        />
      </div>
    </AdminShell>
  );
}
