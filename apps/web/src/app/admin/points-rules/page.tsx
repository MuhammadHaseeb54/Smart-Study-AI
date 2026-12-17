"use client";

import type { GamificationRuleItem } from "@smartstudy/shared-types";
import { Plus, Save } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function AdminPointsRulesPage() {
  const [rules, setRules] = useState<GamificationRuleItem[]>([]);
  const [edits, setEdits] = useState<Record<string, { points: string; daily_limit: string }>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showNew, setShowNew] = useState(false);
  const [newKey, setNewKey] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newPoints, setNewPoints] = useState("10");
  const [newLimit, setNewLimit] = useState("5");

  const loadRules = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await gamificationApi.listAdminRules();
      setRules(data);
      const map: Record<string, { points: string; daily_limit: string }> = {};
      data.forEach((r) => {
        map[r.id] = {
          points: String(r.points),
          daily_limit: r.daily_limit !== null ? String(r.daily_limit) : "",
        };
      });
      setEdits(map);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load points rules."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRules();
  }, [loadRules]);

  const handleSaveRule = async (rule: GamificationRuleItem) => {
    const draft = edits[rule.id];
    if (!draft) return;
    setError(null);
    setSuccess(null);
    try {
      await gamificationApi.updateAdminRule(rule.id, {
        points: Number(draft.points) || 0,
        daily_limit: draft.daily_limit ? Number(draft.daily_limit) : null,
        clear_daily_limit: !draft.daily_limit,
      });
      setSuccess(`Updated reward points for "${rule.title}".`);
      await loadRules();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update rule."));
    }
  };

  const handleToggleRule = async (rule: GamificationRuleItem) => {
    try {
      await gamificationApi.updateAdminRule(rule.id, { is_active: !rule.is_active });
      await loadRules();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to toggle rule."));
    }
  };

  const handleCreateRule = async () => {
    if (!newKey.trim() || !newTitle.trim()) {
      setError("Enter both activity key and title.");
      return;
    }
    setError(null);
    try {
      await gamificationApi.createAdminRule({
        activity_type: newKey.trim(),
        title: newTitle.trim(),
        points: Number(newPoints) || 0,
        daily_limit: newLimit ? Number(newLimit) : null,
      });
      setNewKey("");
      setNewTitle("");
      setShowNew(false);
      setSuccess("Reward rule created.");
      await loadRules();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to create rule."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">Points &amp; Reward Rules</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Configure backend-enforced point awards and daily anti-abuse caps per learning
              activity.
            </p>
          </div>
          <Button onClick={() => setShowNew((p) => !p)}>
            <Plus className="h-4 w-4" />
            {showNew ? "Close" : "Add Rule"}
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showNew ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">New Reward Rule</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-4">
              <Input
                value={newKey}
                onChange={(e) => setNewKey(e.target.value)}
                placeholder="activity_type key"
              />
              <Input
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Rule title"
              />
              <Input
                type="number"
                min="0"
                value={newPoints}
                onChange={(e) => setNewPoints(e.target.value)}
                placeholder="Points"
              />
              <div className="flex gap-2">
                <Input
                  type="number"
                  min="1"
                  value={newLimit}
                  onChange={(e) => setNewLimit(e.target.value)}
                  placeholder="Daily limit"
                />
                <Button onClick={() => void handleCreateRule()}>Save</Button>
              </div>
            </CardContent>
          </Card>
        ) : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <div className="space-y-3">
            {rules.map((rule) => (
              <Card key={rule.id}>
                <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-brand-ink">{rule.title}</span>
                      <Badge variant="cream">{rule.activity_type}</Badge>
                      <Badge variant={rule.is_active ? "green" : "coral"}>
                        {rule.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </div>
                    {rule.description ? (
                      <p className="text-xs text-brand-muted">{rule.description}</p>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Input
                      type="number"
                      min="0"
                      className="w-24"
                      value={edits[rule.id]?.points ?? ""}
                      onChange={(e) =>
                        setEdits((p) => ({
                          ...p,
                          [rule.id]: { ...p[rule.id], points: e.target.value },
                        }))
                      }
                      aria-label={`Points for ${rule.title}`}
                    />
                    <Input
                      type="number"
                      min="1"
                      className="w-28"
                      placeholder="No cap"
                      value={edits[rule.id]?.daily_limit ?? ""}
                      onChange={(e) =>
                        setEdits((p) => ({
                          ...p,
                          [rule.id]: { ...p[rule.id], daily_limit: e.target.value },
                        }))
                      }
                      aria-label={`Daily limit for ${rule.title}`}
                    />
                    <Button size="sm" onClick={() => void handleSaveRule(rule)}>
                      <Save className="h-3.5 w-3.5" />
                      Save
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => void handleToggleRule(rule)}>
                      {rule.is_active ? "Disable" : "Enable"}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AdminShell>
  );
}
