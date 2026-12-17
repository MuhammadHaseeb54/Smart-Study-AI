import type {
  DailyChallengeSummary,
  FunActivityAttemptActive,
  FunActivitySubmitResult,
  FunActivitySummaryItem,
} from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { MobileMascot } from "@/components/MobileMascot";
import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileGamificationApi } from "@/lib/gamification-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileFunLearningScreen() {
  const router = useRouter();
  const [daily, setDaily] = useState<DailyChallengeSummary | null>(null);
  const [activities, setActivities] = useState<FunActivitySummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeAttempt, setActiveAttempt] = useState<FunActivityAttemptActive | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<FunActivitySubmitResult | null>(null);
  const [busy, setBusy] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dc, acts] = await Promise.all([
        mobileGamificationApi.getDailyChallenge(),
        mobileGamificationApi.listActivities(),
      ]);
      setDaily(dc);
      setActivities(acts);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load fun learning activities."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const startSession = async (fn: () => Promise<FunActivityAttemptActive>) => {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const att = await fn();
      setActiveAttempt(att);
      setAnswers({});
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not start activity."));
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = async () => {
    if (!activeAttempt) return;
    setBusy(true);
    setError(null);
    try {
      const res = await mobileGamificationApi.submitActivity(
        activeAttempt.activity_id || activeAttempt.attempt_id,
        {
          attempt_id: activeAttempt.attempt_id,
          answers: activeAttempt.items.map((it) => ({
            item_id: it.item_id,
            answer: answers[it.item_id] ?? null,
          })),
        }
      );
      setResult(res);
      setActiveAttempt(null);
      await loadData();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Submission failed."));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingView label="Loading Fun Learning..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={{ padding: 6 }}>
          <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
        </Pressable>
        <Text style={styles.topTitle}>Fun Learning &amp; Challenges</Text>
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.heroCard}>
          <MobileMascot mood="cheering" size="md" compact />
          <View style={{ flex: 1, gap: 4 }}>
            <Text style={styles.heroTitle}>Fun Learning Zone</Text>
            <Text style={styles.heroSub}>
              Play daily quizzes, formula drills, word games &amp; flashcards to earn XP!
            </Text>
            <Pressable
              onPress={() => router.push("/flashcards")}
              style={styles.heroBtn}
            >
              <Text style={styles.heroBtnText}>Open Flashcards →</Text>
            </Pressable>
          </View>
        </View>

        {error ? (
          <Card style={styles.errCard}>
            <Text style={styles.errText}>{error}</Text>
          </Card>
        ) : null}

        {result ? (
          <Card
            style={{
              gap: 10,
              borderColor:
                result.score_percentage >= 70 ? Colors.learningGreen : Colors.accentCoral,
            }}
          >
            <View style={styles.rowBetween}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 8, flex: 1 }}>
                <MobileMascot
                  mood={result.score_percentage >= 70 ? "cheering" : "encouraging"}
                  size="sm"
                  compact
                />
                <View style={{ flex: 1 }}>
                  <Text style={styles.cardTitle}>{result.title}</Text>
                  <Text style={styles.meta}>
                    {result.score_percentage >= 70
                      ? "Awesome job! Zaki is cheering for your streak!"
                      : "Great effort! Reviewing mistakes builds exam mastery."}
                  </Text>
                </View>
              </View>
              <PillBadge label={`+${result.points_awarded} pts`} tone="green" />
            </View>
            <Text style={styles.meta}>
              Score: {result.correct_items}/{result.total_items} (
              {result.score_percentage.toFixed(0)}%)
            </Text>
            {result.feedback.map((fb, idx) => (
              <View key={fb.item_id} style={styles.fbRow}>
                <Text style={styles.fbPrompt}>
                  {idx + 1}. {fb.prompt}
                </Text>
                <Text
                  style={{
                    fontSize: 12,
                    fontWeight: "700",
                    color: fb.is_correct ? Colors.learningGreenDark : Colors.accentCoral,
                  }}
                >
                  {fb.is_correct ? "Correct" : "Incorrect"} —{" "}
                  {typeof fb.correct_answer === "string"
                    ? fb.correct_answer
                    : JSON.stringify(fb.correct_answer)}
                </Text>
                {fb.explanation ? <Text style={styles.meta}>{fb.explanation}</Text> : null}
              </View>
            ))}
            <PrimaryButton title="Close Review" variant="outline" onPress={() => setResult(null)} />
          </Card>
        ) : null}

        {activeAttempt ? (
          <Card style={{ gap: 14 }}>
            <Text style={styles.cardTitle}>{activeAttempt.title}</Text>
            {activeAttempt.items.map((it, idx) => (
              <View key={it.item_id} style={{ gap: 8 }}>
                <Text style={styles.qPrompt}>
                  {idx + 1}. {it.prompt}
                </Text>
                {it.options && it.options.length > 0 ? (
                  it.options.map((opt, optIdx) => {
                    const selected = answers[it.item_id] === opt;
                    const labels = ["A", "B", "C", "D"];
                    const softColors = [
                      Colors.accentCoralSoft,
                      Colors.learningGreenSoft,
                      Colors.rewardYellowSoft,
                      Colors.primaryBlueSoft,
                    ];
                    const solidColors = [
                      Colors.accentCoral,
                      Colors.learningGreenDark,
                      Colors.rewardYellow,
                      Colors.primaryBlue,
                    ];
                    return (
                      <Pressable
                        key={opt}
                        onPress={() => setAnswers((p) => ({ ...p, [it.item_id]: opt }))}
                        style={[
                          styles.optBtn,
                          {
                            backgroundColor: selected
                              ? solidColors[optIdx % 4]
                              : softColors[optIdx % 4],
                            borderColor: solidColors[optIdx % 4],
                          },
                        ]}
                      >
                        <View
                          style={[
                            styles.optLetterBadge,
                            {
                              backgroundColor: selected ? Colors.white : solidColors[optIdx % 4],
                            },
                          ]}
                        >
                          <Text
                            style={[
                              styles.optLetterText,
                              {
                                color: selected
                                  ? Colors.darkText
                                  : optIdx % 4 === 2
                                    ? Colors.darkText
                                    : Colors.white,
                              },
                            ]}
                          >
                            {labels[optIdx % 4] ?? String(optIdx + 1)}
                          </Text>
                        </View>
                        <Text
                          style={[
                            styles.optText,
                            {
                              flex: 1,
                              fontWeight: "700",
                              color: selected
                                ? optIdx % 4 === 2
                                  ? Colors.darkText
                                  : Colors.white
                                : Colors.darkText,
                            },
                          ]}
                        >
                          {opt}
                        </Text>
                      </Pressable>
                    );
                  })
                ) : (
                  <TextInput
                    value={answers[it.item_id] ?? ""}
                    onChangeText={(v) => setAnswers((p) => ({ ...p, [it.item_id]: v }))}
                    placeholder="Type your answer..."
                    style={styles.input}
                  />
                )}
              </View>
            ))}
            <PrimaryButton
              title={busy ? "Submitting..." : "Submit Activity"}
              disabled={busy}
              onPress={() => void handleSubmit()}
            />
          </Card>
        ) : (
          <>
            {daily ? (
              <Card style={{ gap: 10 }}>
                <View style={styles.rowBetween}>
                  <PillBadge
                    label={daily.completed_today ? "Completed Today" : `+${daily.reward_points} pts`}
                    tone={daily.completed_today ? "green" : "coral"}
                  />
                  <Text style={styles.meta}>{daily.challenge_date}</Text>
                </View>
                <Text style={styles.cardTitle}>{daily.title}</Text>
                <Text style={styles.meta}>{daily.description}</Text>
                <PrimaryButton
                  title={daily.completed_today ? "Practice Daily Challenge Again" : "Start Daily Challenge"}
                  disabled={!daily.available || busy}
                  onPress={() => void startSession(() => mobileGamificationApi.startDailyChallenge())}
                />
              </Card>
            ) : null}

            <Card style={{ gap: 10 }}>
              <Text style={styles.cardTitle}>Quick Quiz Challenge</Text>
              <Text style={styles.meta}>
                5 verified MCQs from your enrolled class subjects with instant feedback.
              </Text>
              <PrimaryButton
                title="Start Quick Quiz"
                variant="green"
                disabled={busy}
                onPress={() => void startSession(() => mobileGamificationApi.startQuickChallenge())}
              />
            </Card>

            {activities.length > 0 ? (
              <View style={{ gap: 10 }}>
                <Text style={styles.sectionTitle}>Interactive Challenges</Text>
                {activities.map((act) => (
                  <Card key={act.id} style={styles.actRow}>
                    <View style={{ flex: 1, gap: 3 }}>
                      <Text style={styles.cardTitle}>{act.title}</Text>
                      <Text style={styles.meta}>
                        {act.subject_name} • {act.activity_type.replace("_", " ")} •{" "}
                        {act.question_count} items
                      </Text>
                    </View>
                    <Pressable
                      onPress={() =>
                        void startSession(() => mobileGamificationApi.startActivity(act.id))
                      }
                      style={styles.playBtn}
                    >
                      <Text style={styles.playBtnText}>Play</Text>
                    </Pressable>
                  </Card>
                ))}
              </View>
            ) : null}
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
  heroCard: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    backgroundColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    padding: Spacing.md,
  },
  heroTitle: { color: Colors.white, fontSize: 18, fontWeight: "800" },
  heroSub: { color: "rgba(255,255,255,0.88)", fontSize: 12, lineHeight: 17 },
  heroBtn: {
    alignSelf: "flex-start",
    marginTop: 4,
    backgroundColor: Colors.accentCoral,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: Radii.pill,
  },
  heroBtnText: { color: Colors.white, fontSize: 12, fontWeight: "800" },
  errCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  cardTitle: { fontSize: 15, fontWeight: "800", color: Colors.darkText },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  meta: { fontSize: 12, color: Colors.mutedText, lineHeight: 18 },
  qPrompt: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  optBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    padding: 12,
    backgroundColor: Colors.white,
  },
  optLetterBadge: {
    width: 26,
    height: 26,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  optLetterText: { fontSize: 12, fontWeight: "800" },
  optBtnSelected: { borderColor: Colors.primaryBlue, backgroundColor: "#EEF4FF" },
  optText: { fontSize: 14, color: Colors.darkText },
  input: {
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    padding: 10,
    backgroundColor: Colors.white,
  },
  fbRow: { gap: 3, borderTopWidth: 1, borderTopColor: Colors.warmBorder, paddingTop: 8 },
  fbPrompt: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
  actRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  playBtn: {
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: Radii.md,
  },
  playBtnText: { color: Colors.white, fontSize: 12, fontWeight: "800" },
});
