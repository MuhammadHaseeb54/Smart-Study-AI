"use client";

import type { StudentNotificationItem } from "@smartstudy/shared-types";
import {
  AlertTriangle,
  Bell,
  CalendarClock,
  Check,
  CheckCheck,
  Repeat,
  Target,
} from "lucide-react";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDateReadable } from "@/lib/utils";

interface NotificationPanelProps {
  notifications: StudentNotificationItem[];
  onMarkRead: (id: string) => Promise<void>;
  onMarkAllRead: () => Promise<void>;
  busy?: boolean;
}

const TYPE_META: Record<
  StudentNotificationItem["notification_type"],
  { label: string; icon: typeof Bell; color: string }
> = {
  upcoming_task: {
    label: "Upcoming Task",
    icon: CalendarClock,
    color: "bg-brand-blue-soft text-brand-blue",
  },
  overdue_task: {
    label: "Overdue Task",
    icon: AlertTriangle,
    color: "bg-brand-coral-soft text-brand-coral",
  },
  daily_goal: {
    label: "Daily Goal",
    icon: Target,
    color: "bg-brand-green-soft text-brand-green-dark",
  },
  revision_reminder: {
    label: "Revision",
    icon: Repeat,
    color: "bg-brand-blue-soft text-brand-blue",
  },
  exam_approaching: {
    label: "Exam Countdown",
    icon: AlertTriangle,
    color: "bg-brand-coral-soft text-brand-coral",
  },
};

export function NotificationPanel({
  notifications,
  onMarkRead,
  onMarkAllRead,
  busy = false,
}: NotificationPanelProps) {
  const unreadCount = notifications.filter((n) => !n.read_at).length;

  return (
    <Card>
      <CardHeader className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2">
          <Bell className="h-5 w-5 text-brand-blue" />
          <CardTitle>Study Reminders &amp; Notifications</CardTitle>
          {unreadCount > 0 ? <Badge variant="coral">{unreadCount} unread</Badge> : null}
        </div>
        {unreadCount > 0 ? (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => void onMarkAllRead()}>
            <CheckCheck className="h-4 w-4" />
            Mark All Read
          </Button>
        ) : null}
      </CardHeader>
      <CardContent className="space-y-3">
        {notifications.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-brand-cream-dark bg-brand-cream/40 p-8 text-center text-sm text-brand-muted">
            No notifications right now. You&apos;re all caught up!
          </div>
        ) : (
          notifications.map((item) => {
            const meta = TYPE_META[item.notification_type];
            const Icon = meta.icon;
            const isUnread = !item.read_at;

            return (
              <div
                key={item.id}
                className={`flex flex-col justify-between gap-3 rounded-2xl border p-4 sm:flex-row sm:items-center ${
                  isUnread
                    ? "border-brand-blue/30 bg-brand-blue-soft/25"
                    : "border-brand-cream-dark bg-white"
                }`}
              >
                <div className="flex items-start gap-3">
                  <div
                    className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${meta.color}`}
                  >
                    <Icon className="h-5 w-5" />
                  </div>
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-extrabold text-brand-ink">{item.title}</h3>
                      <Badge variant="outline">{meta.label}</Badge>
                      {isUnread ? <Badge variant="blue">New</Badge> : null}
                    </div>
                    <p className="text-xs leading-relaxed text-brand-muted">{item.message}</p>
                    <p className="text-[11px] text-brand-muted">
                      {formatDateReadable(item.created_at)}
                    </p>
                  </div>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  {item.related_task_id ? (
                    <Button size="sm" variant="soft" asChild>
                      <Link href={`/dashboard/study-session?taskId=${item.related_task_id}`}>
                        Open Task
                      </Link>
                    </Button>
                  ) : null}
                  {isUnread ? (
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busy}
                      onClick={() => void onMarkRead(item.id)}
                    >
                      <Check className="h-3.5 w-3.5" />
                      Mark Read
                    </Button>
                  ) : null}
                </div>
              </div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
