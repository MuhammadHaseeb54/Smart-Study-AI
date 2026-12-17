import type { QuizAttemptResultResponse } from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import React, { useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileAssessmentApi } from "@/lib/assessment-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobilePracticeResultScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ attemptId: string; isMock?: string }>();
  const attemptId = String(params.attemptId || "");
  const isMock = params.isMock === "1";

  const [result, setResult] = useState<QuizAttemptResultResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scheduledMsg, setScheduledMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!attemptId) return;
    void (async () => {
      try {
        const data = await mobileAssessmentApi.getResult(attemptId, isMock);
        setResult(data);
      } catch (err) {
        setError(getMobileErrorMessage(err, "Unable to load assessment results."));
      } finally {
        setLoading(false);
      }
    })();
  }, [attemptId, isMock]);

  const handleScheduleRevision = async (
    subjectId: string,
    chapterId: string | null,
    topicName: string | null
  ) => {
    try {
      const res = await mobileAssessmentApi.scheduleRevisionTask({
        subject_id: subjectId,
        chapter_id: chapterId,
        topic_name: topicName,
        task_type: "revision",
      });
      setScheduledMsg(res.message);
    } catch {
      setScheduledMsg("Could not add task right now.");
    }
  };

  if (loading) {
    return <LoadingView label="Loading score breakdown..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.replace("/(tabs)/practice")} style={{ padding: 6 }}>
          <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
        </Pressable>
        <Text style={styles.topTitle}>Assessment Result</Text>
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        {error || !result ? (
          <Card>
            <Text style={styles.errorText}>{error || "Result unavailable."}</Text>
          </Card>
        ) : (
          <>
            <Card style={styles.scoreHero}>
              <PillBadge label={result.subject_name} tone="blue" />
              <Text style={styles.heroPct}>{result.percentage.toFixed(1)}%</Text>
              <Text style={styles.heroTitle}>{result.title}</Text>
              <Text style={styles.heroMeta}>
                {result.correct_answers} Correct • {result.incorrect_answers} Incorrect •{" "}
                {result.unanswered_questions} Skipped • {result.objective_obtained_marks}/
                {result.objective_total_marks} Objective Marks
              </Text>
            </Card>

            {scheduledMsg ? (
              <Card style={{ backgroundColor: "#E8F8EF" }}>
                <Text style={{ fontSize: 13, fontWeight: "700", color: Colors.learningGreenDark }}>
                  {scheduledMsg}
                </Text>
              </Card>
            ) : null}

            {result.recommendations.length > 0 ? (
              <View style={{ gap: 10 }}>
                <Text style={styles.sectionTitle}>Recommended Next Steps</Text>
                {result.recommendations.slice(0, 3).map((rec, idx) => (
                  <Card key={`${rec.topic_id ?? idx}`} style={{ gap: 8 }}>
                    <Text style={styles.itemTitle}>
                      {rec.topic_name || rec.chapter_title || rec.subject_name}
                    </Text>
                    <Text style={styles.bodyText}>{rec.message}</Text>
                    {rec.can_add_planner_task ? (
                      <PrimaryButton
                        title="Add Revision to Study Planner"
                        variant="outline"
                        onPress={() =>
                          void handleScheduleRevision(
                            rec.subject_id,
                            rec.chapter_id,
                            rec.topic_name
                          )
                        }
                      />
                    ) : null}
                  </Card>
                ))}
              </View>
            ) : null}

            <View style={{ gap: 10 }}>
              <Text style={styles.sectionTitle}>Question Review & Explanations</Text>
              {result.questions.map((item, idx) => {
                const badgeTone =
                  item.is_correct === true
                    ? "green"
                    : item.is_correct === false
                      ? "coral"
                      : "blue";
                const badgeLabel =
                  item.is_correct === true
                    ? "Correct"
                    : item.is_correct === false
                      ? "Incorrect"
                      : "Self-Check";
                const correctOpt = item.options.find((o) => o.is_correct);
                return (
                  <Card key={item.question_id} style={{ gap: 8 }}>
                    <View style={styles.rowBetween}>
                      <Text style={styles.qIndex}>Question {idx + 1}</Text>
                      <PillBadge label={badgeLabel} tone={badgeTone} />
                    </View>
                    <Text style={styles.itemTitle}>{item.question_text}</Text>
                    {correctOpt ? (
                      <Text style={styles.correctLine}>
                        Correct Answer: {correctOpt.option_label}. {correctOpt.option_text}
                      </Text>
                    ) : item.correct_answer_guide ? (
                      <Text style={styles.correctLine}>
                        Reference Guide: {item.correct_answer_guide}
                      </Text>
                    ) : null}
                    {item.explanation ? (
                      <Text style={styles.bodyText}>{item.explanation}</Text>
                    ) : null}
                  </Card>
                );
              })}
            </View>

            <PrimaryButton
              title="Back to Practice Center"
              onPress={() => router.replace("/(tabs)/practice")}
            />
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    backgroundColor: Colors.white,
    paddingHorizontal: Spacing.md,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: Colors.warmBorder,
  },
  topTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  container: { padding: Spacing.md, gap: Spacing.md, paddingBottom: 40 },
  scoreHero: { alignItems: "center", gap: 6, paddingVertical: 20 },
  heroPct: { fontSize: 38, fontWeight: "900", color: Colors.primaryBlue },
  heroTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText, textAlign: "center" },
  heroMeta: { fontSize: 12, color: Colors.mutedText, textAlign: "center" },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  qIndex: { fontSize: 12, fontWeight: "800", color: Colors.mutedText },
  itemTitle: { fontSize: 14, fontWeight: "700", color: Colors.darkText, lineHeight: 20 },
  correctLine: { fontSize: 13, fontWeight: "700", color: Colors.learningGreenDark },
  bodyText: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
});
