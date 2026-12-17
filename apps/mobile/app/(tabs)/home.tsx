import { Ionicons } from "@expo/vector-icons";
import type { PersonalizedDashboardResponse } from "@smartstudy/shared-types";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { MobileMascot, getMobileSubjectTheme } from "@/components/MobileMascot";
import { BannerAlert, Card, ErrorView, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { formatMobileClock, formatMobileMinutes, mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function HomeScreen() {
  const router = useRouter();
  const [data, setData] = useState<PersonalizedDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null);

  const fetchDashboard = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const resp = await mobilePlannerApi.getDashboard();
      setData(resp);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load your personalized dashboard."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void fetchDashboard(false);
    }, [fetchDashboard])
  );

  const handleCompleteTask = async (taskId: string) => {
    setBusyTaskId(taskId);
    try {
      await mobilePlannerApi.completeTask(taskId);
      await fetchDashboard(true);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to complete task."));
    } finally {
      setBusyTaskId(null);
    }
  };

  if (loading && !data) {
    return <LoadingView label="Loading your personalized dashboard..." />;
  }

  if (error && !data) {
    return <ErrorView message={error} onRetry={() => void fetchDashboard()} />;
  }

  if (!data) {
    return <ErrorView message="Dashboard unavailable" onRetry={() => void fetchDashboard()} />;
  }

  const isUrduPreferred = data.preferred_language === "urdu";

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void fetchDashboard(true)}
            tintColor={Colors.primaryBlue}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        {/* Welcome Hero */}
        <View style={styles.heroCard}>
          <View style={styles.rowBetween}>
            <View style={styles.pillRow}>
              <View style={styles.heroBadge}>
                <Text style={styles.heroBadgeText}>{data.academic_class.name}</Text>
              </View>
              <View style={styles.heroBadge}>
                <Text style={styles.heroBadgeText}>{data.board.name}</Text>
              </View>
            </View>
            <Pressable
              onPress={() => router.push("/notifications")}
              accessibilityLabel="Notifications"
              style={styles.notifBtn}
            >
              <Ionicons name="notifications-outline" size={20} color={Colors.white} />
              {data.unread_notifications_count > 0 ? (
                <View style={styles.notifDot}>
                  <Text style={styles.notifDotText}>{data.unread_notifications_count}</Text>
                </View>
              ) : null}
            </Pressable>
          </View>

          <View style={styles.heroRow}>
            <MobileMascot
              mood={data.streak.studied_today ? "cheering" : "waving"}
              size="md"
              compact
            />
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={styles.greeting}>{data.greeting}</Text>
              {isUrduPreferred ? (
                <Text style={styles.urduGreeting}>
                  ذکی کی تجویز: آج کا مطالعہ شروع کریں اور اپنے مقررہ ہدف کو مکمل کریں۔
                </Text>
              ) : (
                <Text style={styles.heroSub}>
                  {data.days_until_exam !== null
                    ? `${Math.max(0, data.days_until_exam)} day(s) until exam (${data.exam_date})`
                    : "Zaki tip: Start one focused session or ask AI Tutor to build momentum!"}
                </Text>
              )}
            </View>
          </View>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}

        {data.active_session ? (
          <Pressable onPress={() => router.push("/timer")}>
            <BannerAlert
              type="info"
              message={`Active session running: ${data.active_session.subject_name} (${data.active_session.status}). Tap to open timer.`}
            />
          </Pressable>
        ) : null}

        {/* Today's Goal + Streak */}
        <View style={styles.statsGrid}>
          <Card style={styles.statCard}>
            <Text style={styles.statLabel}>TODAY&apos;S GOAL</Text>
            <Text style={styles.statValue}>
              {formatMobileMinutes(data.daily_goal.completed_minutes)} /{" "}
              {formatMobileMinutes(data.daily_goal.target_minutes)}
            </Text>
            <View style={styles.progressTrack}>
              <View
                style={[
                  styles.progressFillBlue,
                  { width: `${Math.min(100, data.daily_goal.completion_percentage)}%` },
                ]}
              />
            </View>
            <Text style={styles.statHint}>
              {data.daily_goal.completed_tasks}/{data.daily_goal.target_tasks} tasks done
            </Text>
          </Card>

          <Card style={styles.statCard}>
            <Text style={styles.statLabel}>STUDY STREAK</Text>
            <Text style={[styles.statValue, { color: Colors.accentCoral }]}>
              {data.streak.current_streak} {data.streak.current_streak === 1 ? "day" : "days"}
            </Text>
            <Text style={styles.statHint}>Best: {data.streak.longest_streak} days</Text>
            <Text style={styles.statHint}>
              {data.streak.studied_today ? "Qualified today" : `≥${data.streak.qualifying_threshold_minutes}m to qualify`}
            </Text>
          </Card>
        </View>

        {/* Quick Actions — Core Learning Companion Shortcuts */}
        <View style={styles.quickRow}>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/fun-learning")}>
            <Ionicons name="game-controller-outline" size={20} color={Colors.accentCoral} />
            <Text style={styles.quickBtnText}>Fun Zone</Text>
          </Pressable>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/(tabs)/ai-tutor")}>
            <Ionicons name="sparkles-outline" size={20} color={Colors.primaryBlue} />
            <Text style={styles.quickBtnText}>Ask Zaki</Text>
          </Pressable>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/flashcards")}>
            <Ionicons name="layers-outline" size={20} color={Colors.learningGreenDark} />
            <Text style={styles.quickBtnText}>Flashcards</Text>
          </Pressable>
        </View>
        <View style={styles.quickRow}>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/timer")}>
            <Ionicons name="timer-outline" size={20} color={Colors.accentCoral} />
            <Text style={styles.quickBtnText}>Timer</Text>
          </Pressable>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/(tabs)/planner")}>
            <Ionicons name="calendar-outline" size={20} color={Colors.primaryBlue} />
            <Text style={styles.quickBtnText}>Planner</Text>
          </Pressable>
          <Pressable style={styles.quickBtn} onPress={() => router.push("/progress")}>
            <Ionicons name="stats-chart-outline" size={20} color={Colors.learningGreenDark} />
            <Text style={styles.quickBtnText}>Progress</Text>
          </Pressable>
        </View>

        {/* Today's Study Tasks */}
        <Card style={{ gap: 12 }}>
          <View style={styles.rowBetween}>
            <Text style={styles.sectionTitle}>Today&apos;s Study Plan</Text>
            <Pressable onPress={() => router.push("/(tabs)/planner")}>
              <Text style={styles.linkText}>View All →</Text>
            </Pressable>
          </View>

          {!data.active_plan ? (
            <View style={{ gap: 10 }}>
              <Text style={styles.mutedCopy}>
                No active study plan yet. Generate a rule-based schedule tailored to your exam date.
              </Text>
              <PrimaryButton
                title="Generate Smart Study Plan"
                onPress={() => router.push("/(tabs)/planner")}
              />
            </View>
          ) : data.today_tasks.length === 0 ? (
            <Text style={styles.mutedCopy}>
              No tasks scheduled for today. Check your Planner tab to view upcoming days.
            </Text>
          ) : (
            data.today_tasks.map((task) => {
              const done = task.status === "completed";
              return (
                <View key={task.id} style={styles.taskRow}>
                  <View style={{ flex: 1, gap: 3 }}>
                    <View style={styles.pillRow}>
                      <PillBadge label={formatMobileClock(task.start_time)} tone="cream" />
                      <PillBadge
                        label={task.task_type}
                        tone={task.task_type === "revision" ? "coral" : "blue"}
                      />
                    </View>
                    <Text style={styles.taskTitle}>
                      {task.subject_name}: {task.task_title}
                    </Text>
                    <Text style={styles.statHint}>{task.estimated_duration_minutes} min</Text>
                  </View>

                  {!done ? (
                    <View style={styles.taskActions}>
                      <Pressable
                        onPress={() =>
                          router.push({ pathname: "/timer", params: { taskId: task.id } })
                        }
                        style={styles.smallPrimaryBtn}
                      >
                        <Text style={styles.smallPrimaryText}>Start</Text>
                      </Pressable>
                      <Pressable
                        disabled={busyTaskId === task.id}
                        onPress={() => void handleCompleteTask(task.id)}
                        style={styles.smallGreenBtn}
                      >
                        <Text style={styles.smallPrimaryText}>Done</Text>
                      </Pressable>
                    </View>
                  ) : (
                    <PillBadge label="Done" tone="green" />
                  )}
                </View>
              );
            })
          )}
        </Card>

        {/* Subject Progress Bars */}
        <Card style={{ gap: 12 }}>
          <View style={styles.rowBetween}>
            <Text style={styles.sectionTitle}>Subject Progress</Text>
            <Pressable onPress={() => router.push("/progress")}>
              <Text style={styles.linkText}>Chapters →</Text>
            </Pressable>
          </View>

          {data.subject_progress.map((subj) => {
            const theme = getMobileSubjectTheme(subj.subject_name);
            return (
              <Pressable
                key={subj.subject_id}
                onPress={() => {
                  if (subj.canonical_book_id) {
                    router.push({
                      pathname: "/book/[bookId]",
                      params: { bookId: subj.canonical_book_id },
                    });
                  } else {
                    router.push("/(tabs)/learn");
                  }
                }}
                style={styles.subjectCardRow}
              >
                <View style={[styles.subjectIconWrap, { backgroundColor: theme.softBg }]}>
                  <Ionicons name={theme.icon} size={18} color={theme.accentColor} />
                </View>
                <View style={{ flex: 1, gap: 5 }}>
                  <View style={styles.rowBetween}>
                    <Text style={styles.subjName}>{subj.subject_name}</Text>
                    <Text style={styles.statHint}>
                      {subj.total_chapters > 0
                        ? `${subj.completed_chapters}/${subj.total_chapters} ch (${subj.completion_percentage.toFixed(0)}%)`
                        : `${formatMobileMinutes(subj.total_study_minutes)} logged`}
                    </Text>
                  </View>
                  <View style={styles.progressTrack}>
                    <View
                      style={[
                        styles.progressFillGreen,
                        {
                          width: `${Math.min(100, subj.completion_percentage)}%`,
                          backgroundColor: theme.accentColor,
                        },
                      ]}
                    />
                  </View>
                  <Text style={[styles.continueText, { color: theme.accentColor }]}>
                    Continue Learning →
                  </Text>
                </View>
              </Pressable>
            );
          })}
        </Card>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 36 },
  heroCard: {
    backgroundColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    padding: Spacing.lg,
    gap: 10,
  },
  heroRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  subjectCardRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 10,
    borderRadius: Radii.md,
    backgroundColor: Colors.warmBackground,
  },
  subjectIconWrap: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  continueText: { fontSize: 11, fontWeight: "800" },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  pillRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  heroBadge: {
    backgroundColor: "rgba(255,255,255,0.18)",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: Radii.pill,
  },
  heroBadgeText: { color: Colors.white, fontSize: 11, fontWeight: "700" },
  notifBtn: {
    width: 36,
    height: 36,
    borderRadius: 12,
    backgroundColor: "rgba(255,255,255,0.18)",
    alignItems: "center",
    justifyContent: "center",
  },
  notifDot: {
    position: "absolute",
    top: -4,
    right: -4,
    backgroundColor: Colors.accentCoral,
    minWidth: 18,
    height: 18,
    borderRadius: 9,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 4,
  },
  notifDotText: { color: Colors.white, fontSize: 10, fontWeight: "800" },
  greeting: { color: Colors.white, fontSize: 21, fontWeight: "800", lineHeight: 28 },
  heroSub: { color: "rgba(255,255,255,0.88)", fontSize: 13 },
  urduGreeting: {
    color: Colors.white,
    fontSize: 15,
    textAlign: "right",
    writingDirection: "rtl",
    lineHeight: 26,
  },
  statsGrid: { flexDirection: "row", gap: 12 },
  statCard: { flex: 1, gap: 6 },
  statLabel: { fontSize: 11, fontWeight: "800", color: Colors.mutedText, letterSpacing: 0.5 },
  statValue: { fontSize: 19, fontWeight: "800", color: Colors.darkText },
  statHint: { fontSize: 12, color: Colors.mutedText },
  progressTrack: {
    height: 7,
    backgroundColor: Colors.warmBackground,
    borderRadius: 99,
    overflow: "hidden",
  },
  progressFillBlue: { height: "100%", backgroundColor: Colors.primaryBlue },
  progressFillGreen: { height: "100%", backgroundColor: Colors.learningGreen },
  quickRow: { flexDirection: "row", gap: 8 },
  quickBtn: {
    flex: 1,
    backgroundColor: Colors.white,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    paddingVertical: 12,
    alignItems: "center",
    gap: 4,
  },
  quickBtnText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  linkText: { fontSize: 13, fontWeight: "700", color: Colors.primaryBlue },
  mutedCopy: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  taskRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
  },
  taskTitle: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  taskActions: { flexDirection: "row", gap: 6 },
  smallPrimaryBtn: {
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.sm,
  },
  smallGreenBtn: {
    backgroundColor: Colors.learningGreen,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.sm,
  },
  smallPrimaryText: { color: Colors.white, fontSize: 12, fontWeight: "700" },
  subjName: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
});
