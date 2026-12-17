import { Ionicons } from "@expo/vector-icons";
import type {
  ChapterProgressItem,
  DailyGoalItem,
  StreakSummary,
  SubjectProgressItem,
} from "@smartstudy/shared-types";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { BannerAlert, Card, ErrorView, LoadingView, PillBadge } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { formatMobileMinutes, mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileProgressScreen() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<SubjectProgressItem[]>([]);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);
  const [goal, setGoal] = useState<DailyGoalItem | null>(null);
  const [streak, setStreak] = useState<StreakSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyChapterId, setBusyChapterId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [subjList, chList, todayGoal, streakData] = await Promise.all([
        mobilePlannerApi.getSubjectProgress(),
        mobilePlannerApi.getChapterProgress(),
        mobilePlannerApi.getTodayGoal(),
        mobilePlannerApi.getStreaks(),
      ]);
      setSubjects(subjList);
      setChapters(chList);
      setGoal(todayGoal);
      setStreak(streakData);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load progress data."));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadData();
    }, [loadData])
  );

  const handleCompleteChapter = async (chapterId: string) => {
    setBusyChapterId(chapterId);
    setNotice(null);
    setError(null);
    try {
      const updated = await mobilePlannerApi.completeChapter(chapterId, true);
      setNotice(
        `Completed Ch. ${updated.chapter_number}: ${updated.chapter_title}. Spaced revisions added.`
      );
      await loadData();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to mark chapter completed."));
    } finally {
      setBusyChapterId(null);
    }
  };

  if (loading && subjects.length === 0) {
    return <LoadingView label="Loading academic progress..." />;
  }

  if (error && subjects.length === 0) {
    return <ErrorView message={error} onRetry={() => void loadData()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={loading}
            onRefresh={() => void loadData()}
            tintColor={Colors.primaryBlue}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
          </Pressable>
          <Text style={styles.title}>Progress &amp; Streaks</Text>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}
        {notice ? <BannerAlert message={notice} type="success" /> : null}

        {goal && streak ? (
          <View style={styles.statsRow}>
            <Card style={styles.statCard}>
              <Text style={styles.statLabel}>TODAY</Text>
              <Text style={styles.statValue}>
                {formatMobileMinutes(goal.completed_minutes)} /{" "}
                {formatMobileMinutes(goal.target_minutes)}
              </Text>
              <Text style={styles.muted}>{goal.completion_percentage}% of goal</Text>
            </Card>
            <Card style={styles.statCard}>
              <Text style={styles.statLabel}>STREAK</Text>
              <Text style={[styles.statValue, { color: Colors.accentCoral }]}>
                {streak.current_streak}d
              </Text>
              <Text style={styles.muted}>Best: {streak.longest_streak}d</Text>
            </Card>
          </View>
        ) : null}

        <Card style={{ gap: 12 }}>
          <Text style={styles.sectionTitle}>Subjects</Text>
          {subjects.map((subj) => (
            <View key={subj.subject_id} style={styles.itemRow}>
              <View style={styles.rowBetween}>
                <Text style={styles.boldText}>{subj.subject_name}</Text>
                <PillBadge
                  label={`${subj.completion_percentage.toFixed(0)}%`}
                  tone={subj.needs_attention ? "coral" : "green"}
                />
              </View>
              <Text style={styles.muted}>
                {subj.completed_chapters}/{subj.total_chapters} chapters •{" "}
                {formatMobileMinutes(subj.total_study_minutes)} studied
              </Text>
              <View style={styles.progressTrack}>
                <View
                  style={[
                    styles.progressFill,
                    { width: `${Math.min(100, subj.completion_percentage)}%` },
                  ]}
                />
              </View>
            </View>
          ))}
        </Card>

        <Card style={{ gap: 12 }}>
          <Text style={styles.sectionTitle}>Published Chapters</Text>
          {chapters.length === 0 ? (
            <Text style={styles.muted}>
              No published textbook chapters are available for your selected subjects yet.
            </Text>
          ) : (
            chapters.map((ch) => {
              const done = ch.status === "completed";
              return (
                <View key={ch.chapter_id} style={styles.itemRow}>
                  <View style={styles.rowBetween}>
                    <PillBadge label={ch.subject_name} tone="blue" />
                    <PillBadge label={ch.status.replace("_", " ")} tone={done ? "green" : "cream"} />
                  </View>
                  <Text style={styles.boldText}>
                    Ch. {ch.chapter_number}: {ch.chapter_title}
                  </Text>
                  <View style={styles.rowBetween}>
                    <Text style={styles.muted}>
                      Timer: {formatMobileMinutes(ch.total_study_minutes)} • {ch.completion_percentage}%
                    </Text>
                    {!done ? (
                      <Pressable
                        disabled={busyChapterId === ch.chapter_id}
                        onPress={() => void handleCompleteChapter(ch.chapter_id)}
                        style={styles.completeBtn}
                      >
                        <Text style={styles.completeBtnText}>Mark Done</Text>
                      </Pressable>
                    ) : null}
                  </View>
                </View>
              );
            })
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
  statsRow: { flexDirection: "row", gap: 12 },
  statCard: { flex: 1, gap: 4 },
  statLabel: { fontSize: 11, fontWeight: "800", color: Colors.mutedText },
  statValue: { fontSize: 20, fontWeight: "800", color: Colors.darkText },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8 },
  itemRow: {
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 10,
    gap: 6,
  },
  boldText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  muted: { fontSize: 12, color: Colors.mutedText },
  progressTrack: {
    height: 7,
    backgroundColor: Colors.warmBackground,
    borderRadius: 99,
    overflow: "hidden",
  },
  progressFill: { height: "100%", backgroundColor: Colors.learningGreen },
  completeBtn: {
    backgroundColor: Colors.learningGreen,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.sm,
  },
  completeBtnText: { color: Colors.white, fontSize: 12, fontWeight: "700" },
});
