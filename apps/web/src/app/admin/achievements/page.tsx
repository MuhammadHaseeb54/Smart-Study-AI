"use client";

import type {
  AchievementCategory,
  AchievementCriteriaType,
  AchievementItem,
} from "@smartstudy/shared-types";
import { Award, Plus } from "lucide-react";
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

export default function AdminAchievementsPage() {
  const [items, setItems] = useState<AchievementItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showCreate, setShowCreate] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState<AchievementCategory>("learning");
  const [criteriaType, setCriteriaType] =
    useState<AchievementCriteriaType>("quizzes_completed");
  const [threshold, setThreshold] = useState("5");
  const [pointsReward, setPointsReward] = useState("25");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await gamificationApi.listAdminAchievements();
      setItems(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load achievements."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCreate = async () => {
    if (!code.trim() || !name.trim() || !description.trim()) {
      setError("Fill code, name, and description.");
      return;
    }
    setError(null);
    try {
      await gamificationApi.createAdminAchievement({
        code: code.trim(),
        name: name.trim(),
        description: description.trim(),
        category,
        criteria_type: criteriaType,
        criteria_config:
          criteriaType === "quiz_perfect_score"
            ? { min_questions: Number(threshold) || 3 }
            : { threshold: Number(threshold) || 1 },
        points_reward: Number(pointsReward) || 0,
      });
      setCode("");
      setName("");
      setDescription("");
      setShowCreate(false);
      setSuccess("Achievement created.");
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create achievement."));
    }
  };

  const handleToggle = async (item: AchievementItem) => {
    try {
      await gamificationApi.updateAdminAchievement(item.id, { is_active: !item.is_active });
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update achievement."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">Achievements &amp; Badges</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Configure automatic milestone achievements unlocked by verified student activity.
            </p>
          </div>
          <Button onClick={() => setShowCreate((p) => !p)}>
            <Plus className="h-4 w-4" />
            {showCreate ? "Close" : "New Achievement"}
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showCreate ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">Create Achievement</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="unique_code" />
                <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Achievement Name" />
              </div>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Description shown to students..."
              />
              <div className="grid gap-3 sm:grid-cols-4">
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value as AchievementCategory)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="study">Study</option>
                  <option value="quiz">Quiz</option>
                  <option value="flashcard">Flashcard</option>
                  <option value="consistency">Consistency</option>
                  <option value="learning">Learning</option>
                </select>
                <select
                  value={criteriaType}
                  onChange={(e) => setCriteriaType(e.target.value as AchievementCriteriaType)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="study_sessions_count">Study Sessions Count</option>
                  <option value="quizzes_completed">Quizzes Completed</option>
                  <option value="quiz_perfect_score">Quiz Perfect Score</option>
                  <option value="flashcards_reviewed">Flashcards Reviewed</option>
                  <option value="streak_days">Streak Days</option>
                  <option value="daily_challenges_completed">Daily Challenges</option>
                  <option value="fun_activities_completed">Fun Activities</option>
                  <option value="subject_mastery">Subject Mastery</option>
                </select>
                <Input
                  type="number"
                  min="1"
                  value={threshold}
                  onChange={(e) => setThreshold(e.target.value)}
                  placeholder="Threshold"
                />
                <Input
                  type="number"
                  min="0"
                  value={pointsReward}
                  onChange={(e) => setPointsReward(e.target.value)}
                  placeholder="Bonus Points"
                />
              </div>
              <Button onClick={() => void handleCreate()}>Save Achievement</Button>
            </CardContent>
          </Card>
        ) : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {items.map((ach) => (
              <Card key={ach.id}>
                <CardContent className="flex items-start justify-between gap-3 p-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Award className="h-4 w-4 text-brand-blue" />
                      <span className="font-bold text-brand-ink">{ach.name}</span>
                      <Badge variant="blue">+{ach.points_reward} pts</Badge>
                      <Badge variant="cream">{ach.category}</Badge>
                      <Badge variant={ach.is_active ? "green" : "coral"}>
                        {ach.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </div>
                    <p className="text-xs text-brand-muted">{ach.description}</p>
                    <p className="text-[11px] font-mono text-brand-muted">
                      {ach.criteria_type} • {JSON.stringify(ach.criteria_config)}
                    </p>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => void handleToggle(ach)}>
                    {ach.is_active ? "Deactivate" : "Activate"}
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AdminShell>
  );
}
