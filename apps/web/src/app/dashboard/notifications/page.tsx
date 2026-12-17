"use client";

import type { StudentNotificationItem } from "@smartstudy/shared-types";
import { useCallback, useEffect, useState } from "react";

import { StudentShell } from "@/components/layout/student-shell";
import { NotificationPanel } from "@/components/planner/notification-panel";
import { Alert } from "@/components/ui/alert";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { plannerApi } from "@/lib/planner-api";

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState<StudentNotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await plannerApi.listNotifications(false);
      setNotifications(list);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load study reminders."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadNotifications();
  }, [loadNotifications]);

  const handleMarkRead = async (id: string) => {
    setBusy(true);
    try {
      const updated = await plannerApi.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? updated : n)));
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update notification."));
    } finally {
      setBusy(false);
    }
  };

  const handleMarkAllRead = async () => {
    setBusy(true);
    try {
      await plannerApi.markAllNotificationsRead();
      await loadNotifications();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to mark all notifications read."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-extrabold text-brand-ink">Study Reminders</h1>
          <p className="mt-1 text-sm text-brand-muted">
            In-app reminders for upcoming study blocks, overdue tasks, spaced revisions, and daily
            goals.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}

        {loading ? (
          <div className="py-20">
            <Spinner label="Loading reminders..." />
          </div>
        ) : (
          <NotificationPanel
            notifications={notifications}
            busy={busy}
            onMarkRead={handleMarkRead}
            onMarkAllRead={handleMarkAllRead}
          />
        )}
      </div>
    </StudentShell>
  );
}
