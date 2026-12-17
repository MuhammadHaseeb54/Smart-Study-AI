"use client";

import type { AdminLeaderboardSettings } from "@smartstudy/shared-types";
import { Save } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function AdminLeaderboardSettingsPage() {
  const [settings, setSettings] = useState<AdminLeaderboardSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadSettings = useCallback(async () => {
    setLoading(true);
    try {
      setSettings(await gamificationApi.getAdminLeaderboardSettings());
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load leaderboard settings."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const updated = await gamificationApi.updateAdminLeaderboardSettings(settings);
      setSettings(updated);
      setSuccess("Leaderboard visibility settings saved and logged.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save settings."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <AdminShell>
      <div className="mx-auto max-w-2xl space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink">Leaderboard Settings</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Control cohort leaderboard visibility and minimum active participants before rankings
            appear.
          </p>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {loading || !settings ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Visibility Configuration</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {(
                [
                  ["leaderboard_enabled", "Enable Student Leaderboards Globally"],
                  ["weekly_enabled", "Enable Weekly Leaderboard"],
                  ["monthly_enabled", "Enable Monthly Leaderboard"],
                  ["all_time_enabled", "Enable All-Time Leaderboard"],
                ] as const
              ).map(([key, label]) => (
                <label
                  key={key}
                  className="flex items-center justify-between rounded-xl border border-brand-cream-dark p-3.5 text-sm font-semibold text-brand-ink"
                >
                  <span>{label}</span>
                  <input
                    type="checkbox"
                    checked={settings[key]}
                    onChange={(e) =>
                      setSettings((prev) =>
                        prev ? { ...prev, [key]: e.target.checked } : prev
                      )
                    }
                  />
                </label>
              ))}

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase text-brand-muted">
                  Minimum Visible Participants to Display Rankings
                </label>
                <Input
                  type="number"
                  min="1"
                  max="50"
                  value={settings.min_participants_to_display}
                  onChange={(e) =>
                    setSettings((prev) =>
                      prev
                        ? {
                            ...prev,
                            min_participants_to_display: Math.max(1, Number(e.target.value) || 1),
                          }
                        : prev
                    )
                  }
                />
              </div>

              <Button disabled={saving} onClick={() => void handleSave()}>
                <Save className="h-4 w-4" />
                {saving ? "Saving..." : "Save Settings"}
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </AdminShell>
  );
}
