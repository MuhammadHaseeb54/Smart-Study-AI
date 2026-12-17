import type {
  AssessmentPerformanceOverview,
  QuizSummaryItem,
  Subject,
} from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useRef, useState } from "react";
import {
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage, mobileApiClient } from "@/lib/api-client";
import { mobileAssessmentApi } from "@/lib/assessment-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function PracticeTabScreen() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>("");
  const [overview, setOverview] = useState<AssessmentPerformanceOverview | null>(null);
  const [quizzes, setQuizzes] = useState<QuizSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const initializedRef = useRef(false);

  const loadWorkspace = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else if (!initializedRef.current) setLoading(true);
    setError(null);
    try {
      const [profileRes, ov, qz] = await Promise.all([
        mobileApiClient.get<{ subjects: Subject[] }>("/students/profile"),
        mobileAssessmentApi.getPerformanceOverview(),
        mobileAssessmentApi.listQuizzes(),
      ]);
      const subs = profileRes.data.subjects || [];
      setSubjects(subs);
      setSelectedSubjectId((prev) => prev || subs[0]?.id || "");
      setOverview(ov);
      setQuizzes(qz);
      initializedRef.current = true;
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load practice center."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadWorkspace(false);
    }, [loadWorkspace])
  );

  const launchPractice = async (
    mode: "subject" | "past_paper_mcq" | "ai_rag" | "mock"
  ) => {
    if (!selectedSubjectId) {
      setError("Select a subject first.");
      return;
    }
    setBusyAction(mode);
    setError(null);
    try {
      if (mode === "mock") {
        const att = await mobileAssessmentApi.startMockTest({
          subject_id: selectedSubjectId,
          mcq_count: 10,
          short_count: 2,
          long_count: 0,
          duration_minutes: 25,
        });
        router.push({
          pathname: "/practice-attempt",
          params: { attemptId: att.attempt_id, isMock: "1" },
        });
      } else if (mode === "ai_rag") {
        const att = await mobileAssessmentApi.generateAiPractice({
          subject_id: selectedSubjectId,
          question_type: "mcq",
          difficulty: "medium",
          language: "english",
          question_count: 5,
        });
        router.push({
          pathname: "/practice-attempt",
          params: { attemptId: att.attempt_id, isMock: "0" },
        });
      } else {
        const att = await mobileAssessmentApi.startPractice({
          subject_id: selectedSubjectId,
          mode,
          question_count: 10,
        });
        router.push({
          pathname: "/practice-attempt",
          params: { attemptId: att.attempt_id, isMock: "0" },
        });
      }
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not start this practice session."));
    } finally {
      setBusyAction(null);
    }
  };

  const launchPublishedQuiz = async (quiz: QuizSummaryItem) => {
    setBusyAction(quiz.id);
    setError(null);
    try {
      const isMock = quiz.quiz_type === "mock_exam";
      const att = isMock
        ? await mobileAssessmentApi.startMockTest({ quiz_id: quiz.id })
        : await mobileAssessmentApi.startPractice({
            subject_id: quiz.subject_id,
            quiz_id: quiz.id,
          });
      router.push({
        pathname: "/practice-attempt",
        params: { attemptId: att.attempt_id, isMock: isMock ? "1" : "0" },
      });
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to launch quiz."));
    } finally {
      setBusyAction(null);
    }
  };

  if (loading && !initializedRef.current) {
    return <LoadingView label="Loading Practice & Mock Exams..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void loadWorkspace(true)}
            tintColor={Colors.primaryBlue}
          />
        }
      >
        <View style={styles.header}>
          <Text style={styles.title}>Practice & Mock Exams</Text>
          <Text style={styles.subtitle}>
            Verified board MCQs, timed mock exams, AI practice, and historical past paper trends.
          </Text>
        </View>

        {error ? (
          <Card style={styles.errorCard}>
            <Text style={styles.errorText}>{error}</Text>
          </Card>
        ) : null}

        {/* KPI Row */}
        {overview ? (
          <View style={styles.kpiRow}>
            <Card style={styles.kpiCard}>
              <Text style={styles.kpiVal}>{overview.total_quizzes_attempted}</Text>
              <Text style={styles.kpiLbl}>Quizzes</Text>
            </Card>
            <Card style={styles.kpiCard}>
              <Text style={styles.kpiVal}>{overview.total_questions_practiced}</Text>
              <Text style={styles.kpiLbl}>Questions</Text>
            </Card>
            <Card style={styles.kpiCard}>
              <Text style={[styles.kpiVal, { color: Colors.learningGreenDark }]}>
                {overview.average_mcq_accuracy.toFixed(0)}%
              </Text>
              <Text style={styles.kpiLbl}>MCQ Acc.</Text>
            </Card>
          </View>
        ) : null}

        {/* Subject Selector */}
        <Card style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Select Subject</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
            {subjects.map((sub) => {
              const active = sub.id === selectedSubjectId;
              return (
                <Pressable
                  key={sub.id}
                  onPress={() => setSelectedSubjectId(sub.id)}
                  style={[styles.chip, active && styles.chipActive]}
                >
                  <Text style={[styles.chipText, active && styles.chipTextActive]}>
                    {sub.name}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>

          <View style={styles.actionGrid}>
            <PrimaryButton
              title={busyAction === "subject" ? "Starting..." : "Quick MCQ Practice"}
              disabled={busyAction !== null}
              onPress={() => void launchPractice("subject")}
            />
            <PrimaryButton
              title={busyAction === "past_paper_mcq" ? "Starting..." : "Past Paper MCQs"}
              variant="green"
              disabled={busyAction !== null}
              onPress={() => void launchPractice("past_paper_mcq")}
            />
            <PrimaryButton
              title={busyAction === "ai_rag" ? "Generating..." : "AI Textbook Practice"}
              variant="coral"
              disabled={busyAction !== null}
              onPress={() => void launchPractice("ai_rag")}
            />
            <PrimaryButton
              title={busyAction === "mock" ? "Starting..." : "Timed Board Mock Exam"}
              variant="outline"
              disabled={busyAction !== null}
              onPress={() => void launchPractice("mock")}
            />
          </View>
        </Card>

        {/* Historical Past Paper Analysis Entry */}
        <Pressable
          onPress={() =>
            router.push({
              pathname: "/past-paper-analysis",
              params: { subjectId: selectedSubjectId },
            })
          }
        >
          <Card style={styles.analysisBanner}>
            <View style={{ flex: 1, gap: 4 }}>
              <PillBadge label="Historical Intelligence" tone="blue" />
              <Text style={styles.bannerTitle}>Past Paper Topic Frequency</Text>
              <Text style={styles.bannerDesc}>
                Inspect verified historical topic appearances and yearly exam trends.
              </Text>
            </View>
            <Ionicons name="analytics-outline" size={28} color={Colors.primaryBlue} />
          </Card>
        </Pressable>

        {/* Phase 6: Fun Learning, Flashcards & Gamification Hub */}
        <Card style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Fun Learning &amp; Gamification</Text>
          <View style={styles.funGrid}>
            <Pressable style={styles.funTile} onPress={() => router.push("/fun-learning")}>
              <Ionicons name="game-controller-outline" size={20} color={Colors.primaryBlue} />
              <Text style={styles.funTileText}>Fun Activities</Text>
            </Pressable>
            <Pressable style={styles.funTile} onPress={() => router.push("/flashcards")}>
              <Ionicons name="layers-outline" size={20} color={Colors.learningGreenDark} />
              <Text style={styles.funTileText}>Flashcards</Text>
            </Pressable>
            <Pressable style={styles.funTile} onPress={() => router.push("/achievements")}>
              <Ionicons name="trophy-outline" size={20} color={Colors.accentCoral} />
              <Text style={styles.funTileText}>Achievements</Text>
            </Pressable>
            <Pressable style={styles.funTile} onPress={() => router.push("/leaderboard")}>
              <Ionicons name="podium-outline" size={20} color={Colors.primaryBlue} />
              <Text style={styles.funTileText}>Leaderboard</Text>
            </Pressable>
            <Pressable style={styles.funTileWide} onPress={() => router.push("/recommendations")}>
              <Ionicons name="sparkles-outline" size={20} color={Colors.learningGreenDark} />
              <Text style={styles.funTileText}>Personalized Recommendations</Text>
            </Pressable>
          </View>
        </Card>

        {/* Published Quizzes */}
        {quizzes.length > 0 ? (
          <View style={{ gap: 10 }}>
            <Text style={styles.sectionTitle}>Published Syllabus Quizzes</Text>
            {quizzes.slice(0, 6).map((q) => (
              <Card key={q.id} style={styles.listCard}>
                <View style={{ flex: 1, gap: 3 }}>
                  <Text style={styles.itemTitle}>{q.title}</Text>
                  <Text style={styles.itemMeta}>
                    {q.subject_name} • {q.total_questions} Qs • {q.total_marks} marks
                  </Text>
                </View>
                <Pressable
                  disabled={busyAction !== null}
                  onPress={() => void launchPublishedQuiz(q)}
                  style={styles.smallBtn}
                >
                  <Text style={styles.smallBtnText}>Start</Text>
                </Pressable>
              </Card>
            ))}
          </View>
        ) : null}

        {/* Recent Attempts */}
        {overview && overview.recent_attempts.length > 0 ? (
          <View style={{ gap: 10 }}>
            <Text style={styles.sectionTitle}>Recent Attempts</Text>
            {overview.recent_attempts.slice(0, 5).map((att) => {
              const isMock = att.attempt_type === "mock_exam";
              return (
                <Pressable
                  key={att.attempt_id}
                  onPress={() =>
                    router.push({
                      pathname:
                        att.status === "in_progress" ? "/practice-attempt" : "/practice-result",
                      params: { attemptId: att.attempt_id, isMock: isMock ? "1" : "0" },
                    })
                  }
                >
                  <Card style={styles.listCard}>
                    <View style={{ flex: 1, gap: 3 }}>
                      <Text style={styles.itemTitle}>{att.title}</Text>
                      <Text style={styles.itemMeta}>
                        {att.subject_name} • {att.obtained_marks}/{att.total_marks} marks (
                        {att.percentage.toFixed(0)}%)
                      </Text>
                    </View>
                    <PillBadge
                      label={att.status === "in_progress" ? "Resume" : "Review"}
                      tone={att.status === "submitted" ? "green" : "blue"}
                    />
                  </Card>
                </Pressable>
              );
            })}
          </View>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.md, gap: Spacing.md, paddingBottom: 40 },
  header: { gap: 4 },
  title: { fontSize: 24, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  errorCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  kpiRow: { flexDirection: "row", gap: 10 },
  kpiCard: { flex: 1, alignItems: "center", paddingVertical: 14, gap: 2 },
  kpiVal: { fontSize: 20, fontWeight: "800", color: Colors.darkText },
  kpiLbl: { fontSize: 11, fontWeight: "700", color: Colors.mutedText },
  sectionTitle: { fontSize: 15, fontWeight: "800", color: Colors.darkText },
  chipRow: { gap: 8, paddingVertical: 2 },
  chip: {
    borderRadius: Radii.pill,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
    paddingHorizontal: 14,
    paddingVertical: 7,
  },
  chipActive: { borderColor: Colors.primaryBlue, backgroundColor: Colors.primaryBlue },
  chipText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  chipTextActive: { color: Colors.white },
  actionGrid: { gap: 10, marginTop: 4 },
  analysisBanner: { flexDirection: "row", alignItems: "center", gap: 12 },
  bannerTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  bannerDesc: { fontSize: 12, color: Colors.mutedText, lineHeight: 17 },
  listCard: { flexDirection: "row", alignItems: "center", gap: 12 },
  itemTitle: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  itemMeta: { fontSize: 12, color: Colors.mutedText },
  smallBtn: {
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: Radii.md,
  },
  smallBtnText: { color: Colors.white, fontSize: 12, fontWeight: "800" },
  funGrid: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  funTile: {
    width: "48%",
    flexGrow: 1,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 11,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.warmBackground,
  },
  funTileWide: {
    width: "100%",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 11,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.learningGreen,
    backgroundColor: Colors.learningGreenSoft,
  },
  funTileText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
});
