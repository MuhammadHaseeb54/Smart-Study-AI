import type { QuizAttemptActiveResponse } from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Alert as NativeAlert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileAssessmentApi } from "@/lib/assessment-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobilePracticeAttemptScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ attemptId: string; isMock?: string }>();
  const attemptId = String(params.attemptId || "");
  const isMock = params.isMock === "1";

  const [attempt, setAttempt] = useState<QuizAttemptActiveResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedMap, setSelectedMap] = useState<Record<string, string | null>>({});
  const [textMap, setTextMap] = useState<Record<string, string>>({});
  const [markedMap, setMarkedMap] = useState<Record<string, boolean>>({});
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const submittingRef = useRef(false);

  const navigateToResult = useCallback(() => {
    router.replace({
      pathname: "/practice-result",
      params: { attemptId, isMock: isMock ? "1" : "0" },
    });
  }, [attemptId, isMock, router]);

  const handleSubmit = useCallback(async () => {
    if (submittingRef.current || !attemptId) return;
    submittingRef.current = true;
    setSubmitting(true);
    setError(null);
    try {
      await mobileAssessmentApi.submitAttempt(attemptId, isMock);
      navigateToResult();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to submit attempt."));
      submittingRef.current = false;
      setSubmitting(false);
    }
  }, [attemptId, isMock, navigateToResult]);

  useEffect(() => {
    if (!attemptId) return;
    let active = true;
    void (async () => {
      setLoading(true);
      try {
        const data = await mobileAssessmentApi.getAttempt(attemptId, isMock);
        if (!active) return;
        if (data.status !== "in_progress") {
          navigateToResult();
          return;
        }
        setAttempt(data);
        setSecondsLeft(data.remaining_seconds);
        const sel: Record<string, string | null> = {};
        const txt: Record<string, string> = {};
        const mk: Record<string, boolean> = {};
        for (const q of data.questions) {
          sel[q.question_id] = q.selected_option_id;
          txt[q.question_id] = q.answer_text ?? "";
          mk[q.question_id] = q.is_marked_for_review;
        }
        setSelectedMap(sel);
        setTextMap(txt);
        setMarkedMap(mk);
      } catch (err) {
        if (active) setError(getMobileErrorMessage(err, "Could not load attempt."));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [attemptId, isMock, navigateToResult]);

  useEffect(() => {
    if (secondsLeft === null) return;
    if (secondsLeft <= 0) {
      void handleSubmit();
      return;
    }
    const timer = setInterval(() => {
      setSecondsLeft((prev) => (prev !== null ? Math.max(0, prev - 1) : null));
    }, 1000);
    return () => clearInterval(timer);
  }, [secondsLeft !== null && secondsLeft > 0, handleSubmit]);

  const persistAnswer = async (
    qId: string,
    selectedOptionId: string | null,
    answerText: string,
    marked: boolean
  ) => {
    try {
      await mobileAssessmentApi.saveAnswer(attemptId, isMock, {
        question_id: qId,
        selected_option_id: selectedOptionId,
        answer_text: answerText.trim() || null,
        is_marked_for_review: marked,
      });
    } catch (err) {
      const msg = getMobileErrorMessage(err, "Answer could not be saved.");
      setError(msg);
      if (msg.toLowerCase().includes("expired")) {
        navigateToResult();
      }
    }
  };

  if (loading) {
    return <LoadingView label="Loading quiz questions..." />;
  }
  if (!attempt) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.container}>
          <Text style={styles.errorText}>{error || "Attempt unavailable."}</Text>
          <PrimaryButton title="Go Back" onPress={() => router.back()} />
        </View>
      </SafeAreaView>
    );
  }

  const questions = attempt.questions;
  const q = questions[currentIndex];
  const isObjective = q && (q.question_type === "mcq" || q.question_type === "true_false");
  const formattedTimer =
    secondsLeft !== null
      ? `${String(Math.floor(secondsLeft / 60)).padStart(2, "0")}:${String(
          secondsLeft % 60
        ).padStart(2, "0")}`
      : null;

  const confirmAndSubmit = () => {
    NativeAlert.alert(
      "Submit Assessment?",
      "Your saved answers will be scored on the server and explanations will unlock.",
      [
        { text: "Cancel", style: "cancel" },
        { text: "Submit", style: "default", onPress: () => void handleSubmit() },
      ]
    );
  };

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={styles.backBtn}>
          <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.topTitle} numberOfLines={1}>
            {attempt.title}
          </Text>
          <Text style={styles.topSub}>
            Question {currentIndex + 1} / {questions.length} • {attempt.subject_name}
          </Text>
        </View>
        {formattedTimer ? (
          <View style={styles.timerPill}>
            <Ionicons name="time-outline" size={14} color={Colors.accentCoral} />
            <Text style={styles.timerText}>{formattedTimer}</Text>
          </View>
        ) : null}
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        {error ? (
          <Card style={styles.errorCard}>
            <Text style={styles.errorText}>{error}</Text>
          </Card>
        ) : null}

        {/* Question Navigator Pills */}
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.navRow}>
          {questions.map((item, idx) => {
            const answered = Boolean(
              selectedMap[item.question_id] || textMap[item.question_id]?.trim()
            );
            const active = idx === currentIndex;
            const marked = markedMap[item.question_id];
            return (
              <Pressable
                key={item.question_id}
                onPress={() => setCurrentIndex(idx)}
                style={[
                  styles.navPill,
                  answered && styles.navPillAnswered,
                  marked && styles.navPillMarked,
                  active && styles.navPillActive,
                ]}
              >
                <Text style={[styles.navPillText, active && { color: Colors.white }]}>
                  {idx + 1}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>

        {q ? (
          <Card style={{ gap: 14 }}>
            <View style={styles.badgeRow}>
              <PillBadge label={`${q.marks} Marks`} tone="blue" />
              {q.source_type === "ai_generated" ? (
                <PillBadge label="AI Generated" tone="coral" />
              ) : q.source_year ? (
                <PillBadge label={`Past Paper ${q.source_year}`} tone="green" />
              ) : null}
              <Pressable
                onPress={() => {
                  const next = !markedMap[q.question_id];
                  setMarkedMap((p) => ({ ...p, [q.question_id]: next }));
                  void persistAnswer(
                    q.question_id,
                    selectedMap[q.question_id] ?? null,
                    textMap[q.question_id] ?? "",
                    next
                  );
                }}
                style={styles.flagBtn}
              >
                <Ionicons
                  name={markedMap[q.question_id] ? "flag" : "flag-outline"}
                  size={14}
                  color={markedMap[q.question_id] ? "#B45309" : Colors.mutedText}
                />
                <Text style={styles.flagText}>
                  {markedMap[q.question_id] ? "Marked" : "Flag"}
                </Text>
              </Pressable>
            </View>

            <Text style={styles.qText}>{q.question_text}</Text>

            {isObjective ? (
              <View style={{ gap: 10 }}>
                {q.options.map((opt) => {
                  const selected = selectedMap[q.question_id] === opt.id;
                  return (
                    <Pressable
                      key={opt.id}
                      onPress={() => {
                        setSelectedMap((p) => ({ ...p, [q.question_id]: opt.id }));
                        void persistAnswer(
                          q.question_id,
                          opt.id,
                          textMap[q.question_id] ?? "",
                          markedMap[q.question_id] ?? false
                        );
                      }}
                      style={[styles.optionBtn, selected && styles.optionBtnSelected]}
                    >
                      <View style={[styles.optCircle, selected && styles.optCircleSelected]}>
                        <Text style={[styles.optLabel, selected && { color: Colors.white }]}>
                          {opt.option_label}
                        </Text>
                      </View>
                      <Text style={styles.optText}>{opt.option_text}</Text>
                    </Pressable>
                  );
                })}
              </View>
            ) : (
              <View style={{ gap: 8 }}>
                <Text style={styles.subjHint}>Write your subjective answer:</Text>
                <TextInput
                  multiline
                  numberOfLines={5}
                  value={textMap[q.question_id] ?? ""}
                  onChangeText={(val) =>
                    setTextMap((p) => ({ ...p, [q.question_id]: val }))
                  }
                  onBlur={() =>
                    void persistAnswer(
                      q.question_id,
                      null,
                      textMap[q.question_id] ?? "",
                      markedMap[q.question_id] ?? false
                    )
                  }
                  placeholder="Write your clear board-style answer..."
                  style={styles.textArea}
                />
              </View>
            )}
          </Card>
        ) : null}

        <View style={styles.footerBtns}>
          <View style={{ flex: 1 }}>
            <PrimaryButton
              title="Previous"
              variant="outline"
              disabled={currentIndex === 0}
              onPress={() => setCurrentIndex((i) => Math.max(0, i - 1))}
            />
          </View>
          <View style={{ flex: 1 }}>
            {currentIndex < questions.length - 1 ? (
              <PrimaryButton
                title="Next"
                onPress={() => setCurrentIndex((i) => Math.min(questions.length - 1, i + 1))}
              />
            ) : (
              <PrimaryButton
                title={submitting ? "Submitting..." : "Submit"}
                variant="green"
                disabled={submitting}
                onPress={confirmAndSubmit}
              />
            )}
          </View>
        </View>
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
  backBtn: { padding: 6 },
  topTitle: { fontSize: 15, fontWeight: "800", color: Colors.darkText },
  topSub: { fontSize: 12, color: Colors.mutedText },
  timerPill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    backgroundColor: "#FFF5F2",
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.pill,
  },
  timerText: { fontSize: 12, fontWeight: "800", color: Colors.accentCoral },
  container: { padding: Spacing.md, gap: Spacing.md, paddingBottom: 40 },
  errorCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  navRow: { gap: 8, paddingVertical: 2 },
  navPill: {
    width: 34,
    height: 34,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
    justifyContent: "center",
    alignItems: "center",
  },
  navPillAnswered: { backgroundColor: "#E8F8EF", borderColor: Colors.learningGreen },
  navPillMarked: { backgroundColor: "#FEF3C7", borderColor: "#F59E0B" },
  navPillActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  navPillText: { fontSize: 12, fontWeight: "800", color: Colors.darkText },
  badgeRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  flagBtn: {
    marginLeft: "auto",
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  flagText: { fontSize: 12, fontWeight: "700", color: Colors.mutedText },
  qText: { fontSize: 17, fontWeight: "700", color: Colors.darkText, lineHeight: 25 },
  optionBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    padding: 13,
    backgroundColor: Colors.white,
  },
  optionBtnSelected: {
    borderColor: Colors.primaryBlue,
    backgroundColor: "#EEF4FF",
  },
  optCircle: {
    width: 28,
    height: 28,
    borderRadius: 8,
    backgroundColor: Colors.warmBackground,
    justifyContent: "center",
    alignItems: "center",
  },
  optCircleSelected: { backgroundColor: Colors.primaryBlue },
  optLabel: { fontSize: 12, fontWeight: "800", color: Colors.darkText },
  optText: { flex: 1, fontSize: 14, color: Colors.darkText, lineHeight: 20 },
  subjHint: { fontSize: 12, fontWeight: "700", color: Colors.mutedText },
  textArea: {
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    padding: 12,
    minHeight: 110,
    textAlignVertical: "top",
    backgroundColor: Colors.white,
    fontSize: 14,
    color: Colors.darkText,
  },
  footerBtns: { flexDirection: "row", gap: 10 },
});
