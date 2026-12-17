import type { StudyPlanItem } from "@smartstudy/shared-types";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useMemo, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  BannerAlert,
  Card,
  ErrorView,
  LoadingView,
  PillBadge,
  PrimaryButton,
} from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { formatMobileClock, mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobilePlannerScreen() {
  const router = useRouter();
  const [plan, setPlan] = useState<StudyPlanItem | null>(null);
  const [viewMode, setViewMode] = useState<"daily" | "weekly">("daily");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadPlan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const active = await mobilePlannerApi.getActivePlan();
      setPlan(active);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load study planner."));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadPlan();
    }, [loadPlan])
  );

  const handleGenerate = async () => {
    setWorking(true);
    setError(null);
    setNotice(null);
    try {
      const created = await mobilePlannerApi.generatePlan({ days_count: 7 });
      setPlan(created);
      setNotice("Generated a new 7-day rule-based study plan.");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to generate study plan."));
    } finally {
      setWorking(false);
    }
  };

  const handleTogglePause = async () => {
    if (!plan) return;
    setWorking(true);
    setError(null);
    try {
      const updated =
        plan.status === "active"
          ? await mobilePlannerApi.pausePlan(plan.id)
          : await mobilePlannerApi.resumePlan(plan.id);
      setPlan(updated);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to update plan status."));
    } finally {
      setWorking(false);
    }
  };

  const handleCompleteTask = async (taskId: string) => {
    setWorking(true);
    try {
      await mobilePlannerApi.completeTask(taskId);
      await loadPlan();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to complete task."));
    } finally {
      setWorking(false);
    }
  };

  const handleRescheduleNextDay = async (taskId: string, currentDate: string) => {
    setWorking(true);
    try {
      const dt = new Date(`${currentDate}T00:00:00Z`);
      dt.setUTCDate(dt.getUTCDate() + 1);
      const nextIso = dt.toISOString().slice(0, 10);
      await mobilePlannerApi.rescheduleTask(taskId, { scheduled_date: nextIso });
      setNotice(`Task moved to ${nextIso}.`);
      await loadPlan();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to reschedule task."));
    } finally {
      setWorking(false);
    }
  };

  const groupedDates = useMemo(() => {
    if (!plan) return [] as Array<[string, StudyPlanItem["tasks"]]>;
    const map = new Map<string, StudyPlanItem["tasks"]>();
    for (const task of plan.tasks) {
      const arr = map.get(task.scheduled_date) ?? [];
      arr.push(task);
      map.set(task.scheduled_date, arr);
    }
    const entries = Array.from(map.entries()).sort(([a], [b]) => a.localeCompare(b));
    if (viewMode === "daily" && entries.length > 0) {
      const todayIso = new Date().toISOString().slice(0, 10);
      const match = entries.find(([d]) => d === todayIso);
      return match ? [match] : [entries[0]];
    }
    return entries;
  }, [plan, viewMode]);

  if (loading && !plan) {
    return <LoadingView label="Loading Smart Study Planner..." />;
  }

  if (error && !plan) {
    return <ErrorView message={error} onRetry={() => void loadPlan()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={loading}
            onRefresh={() => void loadPlan()}
            tintColor={Colors.primaryBlue}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.title}>Study Planner</Text>
            <Text style={styles.subtitle}>Rule-based daily &amp; weekly schedule</Text>
          </View>
          <Pressable
            onPress={() => router.push("/study-preferences")}
            style={styles.prefBtn}
          >
            <Text style={styles.prefBtnText}>Preferences</Text>
          </Pressable>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}
        {notice ? <BannerAlert message={notice} type="success" /> : null}

        {!plan ? (
          <Card style={{ gap: 12 }}>
            <Text style={styles.cardTitle}>No Active Plan Yet</Text>
            <Text style={styles.muted}>
              Generate a personalized 7-day schedule based on your subjects, study window, and exam
              date.
            </Text>
            <PrimaryButton
              title="Generate 7-Day Plan"
              loading={working}
              onPress={() => void handleGenerate()}
            />
          </Card>
        ) : (
          <>
            <Card style={{ gap: 10 }}>
              <View style={styles.headerRow}>
                <Text style={styles.cardTitle}>{plan.title}</Text>
                <PillBadge
                  label={plan.status}
                  tone={plan.status === "active" ? "green" : "coral"}
                />
              </View>
              <Text style={styles.muted}>
                {plan.completed_tasks}/{plan.total_tasks} tasks completed •{" "}
                {plan.daily_target_minutes} min/day
              </Text>
              {plan.feasibility_warning ? (
                <BannerAlert message={plan.feasibility_warning} type="error" />
              ) : null}
              <View style={styles.btnRow}>
                <PrimaryButton
                  title="New 7-Day Plan"
                  variant="primary"
                  loading={working}
                  style={{ flex: 1, height: 42 }}
                  onPress={() => void handleGenerate()}
                />
                <PrimaryButton
                  title={plan.status === "active" ? "Pause" : "Resume"}
                  variant="outline"
                  disabled={working}
                  style={{ flex: 1, height: 42 }}
                  onPress={() => void handleTogglePause()}
                />
              </View>
            </Card>

            {/* Priority Breakdown */}
            <Card style={{ gap: 8 }}>
              <Text style={styles.cardTitle}>Subject Priorities (Rule-Based)</Text>
              {plan.priority_breakdown.map((p) => (
                <View key={p.subject_id} style={styles.priorityRow}>
                  <View style={styles.headerRow}>
                    <Text style={styles.boldText}>{p.subject_name}</Text>
                    <PillBadge label={`${p.priority_score.toFixed(0)} / 100`} tone="blue" />
                  </View>
                  <Text style={styles.mutedSmall}>{p.explanation}</Text>
                </View>
              ))}
            </Card>

            {/* Daily / Weekly Switch */}
            <View style={styles.segmentRow}>
              <Pressable
                onPress={() => setViewMode("daily")}
                style={[styles.segBtn, viewMode === "daily" ? styles.segActive : null]}
              >
                <Text
                  style={[styles.segText, viewMode === "daily" ? styles.segTextActive : null]}
                >
                  Daily View
                </Text>
              </Pressable>
              <Pressable
                onPress={() => setViewMode("weekly")}
                style={[styles.segBtn, viewMode === "weekly" ? styles.segActive : null]}
              >
                <Text
                  style={[styles.segText, viewMode === "weekly" ? styles.segTextActive : null]}
                >
                  Full Week
                </Text>
              </Pressable>
            </View>

            {groupedDates.map(([dayIso, tasks]) => (
              <Card key={dayIso} style={{ gap: 10 }}>
                <View style={styles.headerRow}>
                  <Text style={styles.cardTitle}>{dayIso}</Text>
                  <PillBadge label={`${tasks.length} tasks`} tone="cream" />
                </View>
                {tasks.map((task) => {
                  const completed = task.status === "completed";
                  return (
                    <View key={task.id} style={styles.taskCard}>
                      <View style={styles.pillRow}>
                        <PillBadge label={formatMobileClock(task.start_time)} tone="cream" />
                        <PillBadge
                          label={task.task_type}
                          tone={task.task_type === "revision" ? "coral" : "blue"}
                        />
                        <PillBadge
                          label={task.status}
                          tone={completed ? "green" : "cream"}
                        />
                      </View>
                      <Text style={styles.boldText}>
                        {task.subject_name}: {task.task_title}
                      </Text>
                      <Text style={styles.mutedSmall}>
                        {task.estimated_duration_minutes} min
                      </Text>
                      {!completed ? (
                        <View style={styles.actionRow}>
                          <Pressable
                            onPress={() =>
                              router.push({ pathname: "/timer", params: { taskId: task.id } })
                            }
                            style={styles.actionPrimary}
                          >
                            <Text style={styles.actionPrimaryText}>Start Timer</Text>
                          </Pressable>
                          <Pressable
                            disabled={working}
                            onPress={() => void handleCompleteTask(task.id)}
                            style={styles.actionGreen}
                          >
                            <Text style={styles.actionPrimaryText}>Complete</Text>
                          </Pressable>
                          <Pressable
                            disabled={working}
                            onPress={() =>
                              void handleRescheduleNextDay(task.id, task.scheduled_date)
                            }
                            style={styles.actionOutline}
                          >
                            <Text style={styles.actionOutlineText}>+1 Day</Text>
                          </Pressable>
                        </View>
                      ) : null}
                    </View>
                  );
                })}
              </Card>
            ))}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 36 },
  headerRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8 },
  title: { fontSize: 24, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 13, color: Colors.mutedText },
  prefBtn: {
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  prefBtnText: { fontSize: 12, fontWeight: "700", color: Colors.primaryBlue },
  cardTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  boldText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  muted: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  mutedSmall: { fontSize: 12, color: Colors.mutedText, lineHeight: 17 },
  btnRow: { flexDirection: "row", gap: 10 },
  priorityRow: {
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 8,
    gap: 4,
  },
  segmentRow: {
    flexDirection: "row",
    backgroundColor: Colors.white,
    borderRadius: Radii.md,
    padding: 4,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
  },
  segBtn: { flex: 1, paddingVertical: 10, borderRadius: Radii.sm, alignItems: "center" },
  segActive: { backgroundColor: Colors.primaryBlue },
  segText: { fontSize: 13, fontWeight: "700", color: Colors.mutedText },
  segTextActive: { color: Colors.white },
  taskCard: {
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 10,
    gap: 6,
  },
  pillRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  actionRow: { flexDirection: "row", gap: 8, marginTop: 4 },
  actionPrimary: {
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: Radii.sm,
  },
  actionGreen: {
    backgroundColor: Colors.learningGreen,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: Radii.sm,
  },
  actionOutline: {
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: Radii.sm,
  },
  actionPrimaryText: { color: Colors.white, fontSize: 12, fontWeight: "700" },
  actionOutlineText: { color: Colors.darkText, fontSize: 12, fontWeight: "700" },
});
