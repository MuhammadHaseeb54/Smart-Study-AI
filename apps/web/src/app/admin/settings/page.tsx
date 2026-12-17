"use client";

import type {
  AdminContentStatistics,
  AdminRecentContentResponse,
} from "@smartstudy/shared-types";
import { HardDrive, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { contentApi } from "@/lib/content-api";
import { formatDateReadable } from "@/lib/utils";

export default function AdminSettingsPage() {
  const [stats, setStats] = useState<AdminContentStatistics | null>(null);
  const [recent, setRecent] = useState<AdminRecentContentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([
      contentApi.getAdminContentStatistics(),
      contentApi.getAdminRecentContent(),
    ])
      .then(([s, r]) => {
        setStats(s);
        setRecent(r);
      })
      .catch((err) => setError(getApiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AdminShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">CMS Settings</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Active file storage abstraction settings and content publication audit trail.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading || !stats ? (
          <Spinner label="Loading CMS configuration..." />
        ) : (
          <>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <HardDrive className="h-5 w-5 text-brand-blue" />
                  Storage Provider Configuration
                </CardTitle>
                <CardDescription>
                  Configured via backend environment variables (credentials are never exposed in
                  API responses).
                </CardDescription>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl bg-brand-cream/60 p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Active Provider</p>
                  <p className="mt-1 text-lg font-extrabold uppercase text-brand-blue">
                    {stats.storage_provider}
                  </p>
                  <p className="text-xs text-brand-muted">
                    Supports local disk (dev) and S3 / Cloudflare R2 (prod)
                  </p>
                </div>
                <div className="rounded-2xl bg-brand-cream/60 p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Max PDF Upload</p>
                  <p className="mt-1 text-lg font-extrabold text-brand-ink">
                    {stats.max_upload_size_mb} MB
                  </p>
                  <p className="text-xs text-brand-muted">Enforced via MAX_UPLOAD_SIZE_MB</p>
                </div>
                <div className="rounded-2xl bg-brand-cream/60 p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">File Security</p>
                  <div className="mt-1.5 flex items-center gap-1.5 text-sm font-bold text-brand-green-dark">
                    <ShieldCheck className="h-4 w-4" />
                    PDF Signature &amp; Auth Active
                  </div>
                  <p className="text-xs text-brand-muted">
                    UUID keys, no path traversal, authenticated streaming
                  </p>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Content Audit Log (Latest 20 Events)</CardTitle>
              </CardHeader>
              <CardContent>
                {!recent || recent.recent_audit_logs.length === 0 ? (
                  <p className="py-8 text-center text-sm text-brand-muted">
                    No content audit events recorded yet.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-brand-cream-dark text-xs uppercase text-brand-muted">
                        <tr>
                          <th className="py-3 pr-4">Action</th>
                          <th className="py-3 pr-4">Resource</th>
                          <th className="py-3 pr-4">Details</th>
                          <th className="py-3 pr-4">Admin</th>
                          <th className="py-3">Date</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-brand-cream-dark/60">
                        {recent.recent_audit_logs.map((log) => (
                          <tr key={log.id}>
                            <td className="py-3 pr-4">
                              <Badge variant="blue">{log.action}</Badge>
                            </td>
                            <td className="py-3 pr-4 text-xs font-semibold uppercase text-brand-muted">
                              {log.resource_type}
                            </td>
                            <td className="py-3 pr-4 text-xs text-brand-ink">
                              {log.details ?? "—"}
                            </td>
                            <td className="py-3 pr-4 text-xs font-semibold">
                              {log.actor_name ?? "Admin"}
                            </td>
                            <td className="py-3 text-xs text-brand-muted">
                              {formatDateReadable(log.created_at)}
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
        )}
      </div>
    </AdminShell>
  );
}
