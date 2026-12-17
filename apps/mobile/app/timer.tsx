import { Ionicons } from "@expo/vector-icons";
import type { StudyPlanTaskItem, StudySessionItem, Subject } from "@smartstudy/shared-types";
import { useLocalSearchParams, useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  AppState,
  type AppStateStatus,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { BannerAlert, Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage, mobileStudentsApi } from "@/lib/api-client";
import { formatMobileTimer, mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileTimerScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ taskId?: string }>();
  const [activeSession, setActiveSession] = useState<StudySessionItem | null>(null);
  const [history, setHistory] = useState<StudySessionItem[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [todayTasks, setTodayTasks] = useState<StudyPlanTaskItem[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<string>(params.taskId ?? "");
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>("");
  const [notes, setNotes] = useState<string>("");
  const [markTaskDone, setMarkTaskDone] = useState<boolean>(true);
  const [syncedAtMs, setSyncedAtMs] = useState<number>(() => Date.now());
  const [displaySeconds, setDisplaySeconds] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadTimerState = useCallback(async () => {
    setError(null);
    try {
      const [active, sessions, mySubjects, tasks] = await Promise.all([
        mobilePlannerApi.getActiveSession(),
        mobilePlannerApi.listSessions(15),
        mobileStudentsApi.getSubjects(),
        mobilePlannerApi.getTodayTasks(),
      ]);
      setActiveSession(active);
      setSyncedAtMs(Date.now());
      setDisplaySeconds(active?.elapsed_active_seconds ?? 0);
      setHistory(sessions);
      setSubjects(mySubjects);
      setTodayTasks(tasks);
      if (mySubjects.length > 0) {
        setSelectedSubjectId((prev) => prev || mySubjects[0].id);
      }
      if (active?.notes) {
        setNotes(active.notes);
      }
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load study timer."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTimerState();
  }, [loadTimerState]);

  // Re-sync with server whenever the mobile app returns from background
  useEffect(() => {
    const handleAppState = (nextState: AppStateStatus) => {
      if (nextState === "active") {
        void loadTimerState();
      }
    };
    const sub = AppState.addEventListener("change", handleAppState);
    return () => sub.remove();
  }, [loadTimerState]);

  // Live ticker for active sessions
  useEffect(() => {
    if (!activeSession || activeSession.status !== "active") return;
    const base = activeSession.elapsed_active_seconds;
    const id = setInterval(() => {
      const delta = Math.max(0, Math.floor((Date.now() - syncedAtMs) / 1000));
      setDisplaySeconds(base + delta);
    }, 1000);
    return () => clearInterval(id);
  }, [activeSession, syncedAtMs]);

  const handleStart = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const task = todayTasks.find((t) => t.id === selectedTaskId);
      const started = await mobilePlannerApi.startSession({
        study_plan_task_id: selectedTaskId || null,
        subject_id: task ? task.subject_id : selectedSubjectId || null,
        chapter_id: task?.chapter_id ?? null,
        notes: notes.trim() || undefined,
      });
      setActiveSession(started);
      setSyncedAtMs(Date.now());
      setDisplaySeconds(started.elapsed_active_seconds);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to start study session."));
    } finally {
      setBusy(false);
    }
  };

  const handlePause = async () => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const paused = await mobilePlannerApi.pauseSession(activeSession.id);
      setActiveSession(paused);
      setDisplaySeconds(paused.elapsed_active_seconds);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to pause study session."));
    } finally {
      setBusy(false);
    }
  };

  const handleResume = async () => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const resumed = await mobilePlannerApi.resumeSession(activeSession.id);
      setActiveSession(resumed);
      setSyncedAtMs(Date.now());
      setDisplaySeconds(resumed.elapsed_active_seconds);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to resume study session."));
    } finally {
      setBusy(false);
    }
  };

  const handleFinish = async () => {
    if (!activeSession) return;
    setBusy(true);
    setError(null);
    try {
      const finished = await mobilePlannerApi.finishSession(activeSession.id, {
        notes: notes.trim() || undefined,
        mark_task_completed: Boolean(activeSession.study_plan_task_id && markTaskDone),
      });
      setActiveSession(null);
      setNotes("");
      setNotice(
        `Session saved for ${finished.subject_name}: ${formatMobileTimer(finished.duration_seconds)} active time.`
      );
      await loadTimerState();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to finish study session."));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingView label="Loading Study Timer..." />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
          </Pressable>
          <Text style={styles.title}>Study Timer</Text>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}
        {notice ? <BannerAlert message={notice} type="success" /> : null}

        {activeSession ? (
          <Card style={{ gap: 14 }}>
            <View style={styles.clockBox}>
              <Text style={styles.clockSub}>
                {activeSession.subject_name}
                {activeSession.chapter_title ? ` • Ch. ${activeSession.chapter_number}` : ""}
              </Text>
              <Text testID="mobile-timer-display" style={styles.clockDigits}>
                {formatMobileTimer(displaySeconds)}
              </Text>
              <PillBadge
                label={activeSession.status === "active" ? "Active" : "Paused"}
                tone={activeSession.status === "active" ? "green" : "coral"}
              />
            </View>

            <TextInput
              value={notes}
              onChangeText={setNotes}
              placeholder="Add study session notes..."
              placeholderTextColor={Colors.mutedText}
              multiline
              style={styles.notesInput}
            />

            {activeSession.study_plan_task_id ? (
              <Pressable
                onPress={() => setMarkTaskDone((prev) => !prev)}
                style={styles.toggleRow}
              >
                <Ionicons
                  name={markTaskDone ? "checkbox" : "square-outline"}
                  size={20}
                  color={Colors.primaryBlue}
                />
                <Text style={styles.toggleText}>Mark linked study task as completed</Text>
              </Pressable>
            ) : null}

            <View style={styles.btnRow}>
              {activeSession.status === "active" ? (
                <PrimaryButton
                  title="Pause"
                  variant="outline"
                  disabled={busy}
                  style={{ flex: 1 }}
                  onPress={() => void handlePause()}
                />
              ) : (
                <PrimaryButton
                  title="Resume"
                  variant="primary"
                  disabled={busy}
                  style={{ flex: 1 }}
                  onPress={() => void handleResume()}
                />
              )}
              <PrimaryButton
                title="Finish & Save"
                variant="green"
                loading={busy}
                style={{ flex: 1 }}
                onPress={() => void handleFinish()}
              />
            </View>
          </Card>
        ) : (
          <Card style={{ gap: 12 }}>
            <Text style={styles.sectionTitle}>Choose Subject or Task</Text>

            {todayTasks.filter((t) => t.status !== "completed").length > 0 ? (
              <View style={{ gap: 6 }}>
                <Text style={styles.label}>Today&apos;s Tasks (optional)</Text>
                <View style={styles.chipWrap}>
                  {todayTasks
                    .filter((t) => t.status !== "completed")
                    .map((task) => {
                      const active = selectedTaskId === task.id;
                      return (
                        <Pressable
                          key={task.id}
                          onPress={() => setSelectedTaskId(active ? "" : task.id)}
                          style={[styles.chip, active ? styles.chipActive : null]}
                        >
                          <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                            {task.subject_name}: {task.task_title}
                          </Text>
                        </Pressable>
                      );
                    })}
                </View>
              </View>
            ) : null}

            <View style={{ gap: 6 }}>
              <Text style={styles.label}>Subject</Text>
              <View style={styles.chipWrap}>
                {subjects.map((subj) => {
                  const active = !selectedTaskId && selectedSubjectId === subj.id;
                  return (
                    <Pressable
                      key={subj.id}
                      onPress={() => {
                        setSelectedTaskId("");
                        setSelectedSubjectId(subj.id);
                      }}
                      style={[styles.chip, active ? styles.chipActive : null]}
                    >
                      <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                        {subj.name}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <PrimaryButton
              title="Start Study Session"
              variant="coral"
              loading={busy}
              onPress={() => void handleStart()}
            />
          </Card>
        )}

        {/* Recent Session History */}
        <Card style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Recent Sessions</Text>
          {history.length === 0 ? (
            <Text style={styles.muted}>No completed study sessions yet.</Text>
          ) : (
            history.map((sess) => (
              <View key={sess.id} style={styles.historyRow}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.boldText}>{sess.subject_name}</Text>
                  {sess.notes ? <Text style={styles.muted}>{sess.notes}</Text> : null}
                </View>
                <Text style={styles.durationText}>
                  {formatMobileTimer(sess.duration_seconds || sess.elapsed_active_seconds)}
                </Text>
              </View>
            ))
          )}
        </Card>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 36 },
  topBar: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 12,
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    alignItems: "center",
    justifyContent: "center",
  },
  title: { fontSize: 22, fontWeight: "800", color: Colors.darkText },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  label: { fontSize: 13, fontWeight: "700", color: Colors.mutedText },
  clockBox: {
    backgroundColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    padding: Spacing.xl,
    alignItems: "center",
    gap: 10,
  },
  clockSub: { color: "rgba(255,255,255,0.85)", fontSize: 13, fontWeight: "700" },
  clockDigits: { color: Colors.white, fontSize: 48, fontWeight: "800", fontVariant: ["tabular-nums"] },
  notesInput: {
    minHeight: 72,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
    padding: 12,
    fontSize: 14,
    color: Colors.darkText,
    textAlignVertical: "top",
  },
  toggleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  toggleText: { fontSize: 13, fontWeight: "600", color: Colors.darkText },
  btnRow: { flexDirection: "row", gap: 10 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    borderRadius: Radii.pill,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  chipActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  chipText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  chipTextActive: { color: Colors.white },
  historyRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 10,
  },
  boldText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  muted: { fontSize: 12, color: Colors.mutedText },
  durationText: { fontSize: 15, fontWeight: "800", color: Colors.primaryBlue },
});
