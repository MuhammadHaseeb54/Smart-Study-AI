"use client";

import type {
  AcademicClass,
  FunActivitySummaryItem,
  FunActivityType,
  Subject,
} from "@smartstudy/shared-types";
import { Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { FunZoneAdminPanel } from "@/components/admin/funzone-admin-panel";
import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function AdminActivitiesPage() {
  const [activities, setActivities] = useState<FunActivitySummaryItem[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<"funzone" | "classic">("funzone");
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [activityType, setActivityType] = useState<FunActivityType>("true_false");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [difficulty, setDifficulty] = useState<"easy" | "medium" | "hard">("medium");
  const [prompt, setPrompt] = useState("");
  const [correctAnswer, setCorrectAnswer] = useState("True");
  const [explanation, setExplanation] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [acts, clsRes, subRes] = await Promise.all([
        gamificationApi.listAdminActivities(),
        apiClient.get<AcademicClass[]>("/academics/classes"),
        apiClient.get<Subject[]>("/academics/subjects"),
      ]);
      setActivities(acts);
      setClasses(clsRes.data);
      setSubjects(subRes.data);
      if (clsRes.data[0]) setClassId((p) => p || clsRes.data[0].id);
      if (subRes.data[0]) setSubjectId((p) => p || subRes.data[0].id);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load fun learning activities."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreate = async () => {
    if (!title.trim() || !subjectId || !prompt.trim()) {
      setError("Fill title, subject, and at least one verified question prompt.");
      return;
    }
    setError(null);
    try {
      const itemType =
        activityType === "true_false"
          ? "true_false"
          : activityType === "word_challenge"
            ? "word"
            : activityType === "formula_challenge"
              ? "formula"
              : "mcq";
      await gamificationApi.createAdminActivity({
        title: title.trim(),
        activity_type: activityType,
        class_id: classId || null,
        subject_id: subjectId,
        difficulty,
        estimated_minutes: 5,
        status: "published",
        items: [
          {
            prompt: prompt.trim(),
            item_type: itemType,
            options: itemType === "true_false" ? ["True", "False"] : [],
            correct_answer: correctAnswer.trim(),
            explanation: explanation.trim() || null,
          },
        ],
      });
      setTitle("");
      setPrompt("");
      setExplanation("");
      setShowCreate(false);
      setSuccess("Educational activity created and published.");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create activity."));
    }
  };

  const handleDelete = async (act: FunActivitySummaryItem) => {
    if (!window.confirm(`Delete "${act.title}" permanently?`)) return;
    try {
      await gamificationApi.deleteAdminActivity(act.id);
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to delete activity."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">Fun Learning Activities</h1>
            <p className="mt-1 text-sm text-brand-muted">
              Author verified Word Challenges, Match the Following, True/False, Formula Challenges,
              and Daily Challenges.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl bg-brand-cream p-1">
              <button
                type="button"
                onClick={() => setActiveTab("funzone")}
                className={`rounded-lg px-3 py-1.5 text-xs font-extrabold ${
                  activeTab === "funzone" ? "bg-brand-blue text-white" : "text-brand-ink"
                }`}
              >
                FunZone Packs Studio
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("classic")}
                className={`rounded-lg px-3 py-1.5 text-xs font-extrabold ${
                  activeTab === "classic" ? "bg-brand-blue text-white" : "text-brand-ink"
                }`}
              >
                Classic Activities
              </button>
            </div>
            {activeTab === "classic" ? (
              <Button onClick={() => setShowCreate((p) => !p)}>
                <Plus className="h-4 w-4" />
                {showCreate ? "Close" : "Create Activity"}
              </Button>
            ) : null}
          </div>
        </div>

        {activeTab === "funzone" ? (
          <FunZoneAdminPanel />
        ) : (
          <>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showCreate ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">Create Educational Activity</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Activity Title" />
              <div className="grid gap-3 sm:grid-cols-4">
                <select
                  value={activityType}
                  onChange={(e) => setActivityType(e.target.value as FunActivityType)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="true_false">True or False</option>
                  <option value="word_challenge">Word Challenge</option>
                  <option value="formula_challenge">Formula Challenge</option>
                  <option value="quick_quiz">Quick Quiz</option>
                  <option value="daily_challenge">Daily Challenge</option>
                </select>
                <select
                  value={classId}
                  onChange={(e) => setClassId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
                <select
                  value={subjectId}
                  onChange={(e) => setSubjectId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as "easy" | "medium" | "hard")}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
              <Input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Question / statement prompt..."
              />
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  value={correctAnswer}
                  onChange={(e) => setCorrectAnswer(e.target.value)}
                  placeholder="Correct answer (e.g. True / F=ma)"
                />
                <Input
                  value={explanation}
                  onChange={(e) => setExplanation(e.target.value)}
                  placeholder="Explanation shown after submission..."
                />
              </div>
              <Button onClick={() => void handleCreate()}>Publish Activity</Button>
            </CardContent>
          </Card>
        ) : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : activities.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-brand-muted">
              No admin-authored activities yet. Quick Quiz and Daily Challenge also draw directly
              from verified Question Bank items.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {activities.map((act) => (
              <Card key={act.id}>
                <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-brand-ink">{act.title}</span>
                      <Badge variant="blue">{act.activity_type.replace("_", " ")}</Badge>
                      <Badge variant={act.status === "published" ? "green" : "cream"}>
                        {act.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-brand-muted">
                      {act.subject_name} • {act.question_count} item(s) • {act.difficulty}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        void gamificationApi
                          .updateAdminActivityStatus(
                            act.id,
                            act.status === "published" ? "archived" : "published"
                          )
                          .then(loadAll)
                      }
                    >
                      {act.status === "published" ? "Archive" : "Publish"}
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => void handleDelete(act)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
          </>
        )}
      </div>
    </AdminShell>
  );
}
