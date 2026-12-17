import { Ionicons } from "@expo/vector-icons";
import type {
  AcademicClass,
  AcademicSession,
  EducationBoard,
  PreferredLanguage,
  StudyMedium,
  Subject,
} from "@smartstudy/shared-types";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  BannerAlert,
  Card,
  ErrorView,
  LoadingView,
  PillBadge,
  PrimaryButton,
  TextField,
} from "@/components/ui";
import { useAuth } from "@/context/auth-context";
import {
  getMobileErrorMessage,
  mobileAcademicsApi,
  mobileStudentsApi,
} from "@/lib/api-client";
import { Colors, Radii, Spacing } from "@/theme/tokens";

const TOTAL_STEPS = 8;

const STEP_TITLES = [
  "Select Your Class",
  "Select Education Board",
  "Select Academic Session",
  "Select Education Medium",
  "Preferred Explanation Language",
  "Select Your Subjects",
  "Set Study Goals",
  "Confirm Academic Profile",
];

const STUDY_TIME_OPTIONS = [
  { label: "30 min", minutes: 30 },
  { label: "60 min", minutes: 60 },
  { label: "90 min", minutes: 90 },
  { label: "120 min", minutes: 120 },
  { label: "180 min", minutes: 180 },
];

export default function MobileOnboardingScreen() {
  const router = useRouter();
  const { user, setUserState, signOut } = useAuth();

  const [step, setStep] = useState(1);
  const [loadingInit, setLoadingInit] = useState(true);
  const [initError, setInitError] = useState<string | null>(null);

  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loadingSubjects, setLoadingSubjects] = useState(false);

  const [classId, setClassId] = useState("");
  const [boardId, setBoardId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [medium, setMedium] = useState<StudyMedium>("english");
  const [preferredLanguage, setPreferredLanguage] = useState<PreferredLanguage>("roman_urdu");
  const [subjectIds, setSubjectIds] = useState<string[]>([]);
  const [dailyMinutes, setDailyMinutes] = useState<number>(90);
  const [targetMarks, setTargetMarks] = useState("");
  const [examDate, setExamDate] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadCatalog = useCallback(async () => {
    setLoadingInit(true);
    setInitError(null);
    try {
      const [clsList, brdList, sesList] = await Promise.all([
        mobileAcademicsApi.getClasses(),
        mobileAcademicsApi.getBoards(),
        mobileAcademicsApi.getSessions(),
      ]);
      setClasses(clsList);
      setBoards(brdList);
      setSessions(sesList);
      if (sesList.length > 0) {
        setSessionId((prev) => prev || sesList[0].id);
      }
    } catch (err) {
      setInitError(getMobileErrorMessage(err, "Unable to load academic options."));
    } finally {
      setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  useEffect(() => {
    if (!classId) {
      setSubjects([]);
      return;
    }
    let cancelled = false;
    setLoadingSubjects(true);
    mobileAcademicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then((list) => {
        if (!cancelled) {
          setSubjects(list);
          const valid = new Set(list.map((s) => s.id));
          setSubjectIds((prev) => prev.filter((id) => valid.has(id)));
        }
      })
      .catch((err) => {
        if (!cancelled) setError(getMobileErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoadingSubjects(false);
      });

    return () => {
      cancelled = true;
    };
  }, [classId, boardId]);

  const selectedClass = useMemo(() => classes.find((c) => c.id === classId), [classes, classId]);
  const selectedBoard = useMemo(() => boards.find((b) => b.id === boardId), [boards, boardId]);
  const selectedSession = useMemo(
    () => sessions.find((s) => s.id === sessionId),
    [sessions, sessionId]
  );
  const selectedSubjects = useMemo(
    () => subjects.filter((s) => subjectIds.includes(s.id)),
    [subjects, subjectIds]
  );

  const toggleSubject = (id: string) => {
    setSubjectIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleNext = () => {
    setError(null);
    if (step === 1 && !classId) {
      setError("Please select your class.");
      return;
    }
    if (step === 2 && !boardId) {
      setError("Please select your Punjab education board.");
      return;
    }
    if (step === 3 && !sessionId) {
      setError("Please select your academic session.");
      return;
    }
    if (step === 6 && subjectIds.length === 0) {
      setError("Please select at least one subject.");
      return;
    }
    if (step === 7) {
      if (targetMarks.trim()) {
        const parsed = Number(targetMarks);
        if (!Number.isInteger(parsed) || parsed < 1 || parsed > 1200) {
          setError("Target marks must be a whole number between 1 and 1200.");
          return;
        }
      }
      if (examDate.trim() && !/^\d{4}-\d{2}-\d{2}$/.test(examDate.trim())) {
        setError("Enter exam date as YYYY-MM-DD (e.g., 2027-03-15) or leave empty.");
        return;
      }
    }
    setStep((prev) => Math.min(prev + 1, TOTAL_STEPS));
  };

  const handleSubmit = async () => {
    setError(null);
    setSubmitting(true);
    try {
      await mobileStudentsApi.completeOnboarding({
        class_id: classId,
        board_id: boardId,
        academic_session_id: sessionId,
        medium,
        preferred_language: preferredLanguage,
        subject_ids: subjectIds,
        daily_study_minutes: dailyMinutes,
        target_marks: targetMarks.trim() ? Number(targetMarks) : null,
        exam_date: examDate.trim() ? examDate.trim() : null,
      });

      if (user) {
        setUserState({ ...user, onboarding_completed: true });
      }
      router.replace("/(tabs)/home");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Failed to save onboarding details."));
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingInit) {
    return <LoadingView label="Loading Punjab boards and classes..." />;
  }

  if (initError) {
    return <ErrorView message={initError} onRetry={() => void loadCatalog()} />;
  }

  const progressPct = Math.round((step / TOTAL_STEPS) * 100);

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        <View style={styles.topBar}>
          <PillBadge label={`Step ${step} of ${TOTAL_STEPS}`} tone="blue" />
          <Pressable onPress={() => void signOut()}>
            <Text style={styles.signOutText}>Sign Out</Text>
          </Pressable>
        </View>

        <View style={styles.progressTrack}>
          <View style={[styles.progressFill, { width: `${progressPct}%` }]} />
        </View>

        <ScrollView
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <Text style={styles.stepTitle}>{STEP_TITLES[step - 1]}</Text>

          {error ? <BannerAlert message={error} type="error" /> : null}

          {/* Step 1: Class */}
          {step === 1 ? (
            <View style={styles.optionList}>
              {classes.map((cls) => {
                const active = classId === cls.id;
                return (
                  <Pressable
                    key={cls.id}
                    onPress={() => setClassId(cls.id)}
                    style={[styles.optionCard, active && styles.optionCardActive]}
                  >
                    <View style={[styles.gradeBubble, active && styles.gradeBubbleActive]}>
                      <Text style={[styles.gradeText, active && { color: Colors.white }]}>
                        {cls.grade_number}
                      </Text>
                    </View>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.optionTitle}>{cls.name}</Text>
                      <Text style={styles.optionSub}>
                        {cls.grade_number === 8
                          ? "Middle School"
                          : cls.grade_number === 9
                            ? "Matric Part I"
                            : "Matric Part II"}
                      </Text>
                    </View>
                    {active ? (
                      <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                    ) : null}
                  </Pressable>
                );
              })}
            </View>
          ) : null}

          {/* Step 2: Board */}
          {step === 2 ? (
            <View style={styles.optionList}>
              {boards.map((board) => {
                const active = boardId === board.id;
                return (
                  <Pressable
                    key={board.id}
                    onPress={() => setBoardId(board.id)}
                    style={[styles.optionCard, active && styles.optionCardActive]}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.optionTitle}>{board.name}</Text>
                      <Text style={styles.optionSub}>{board.authority_type}</Text>
                    </View>
                    {active ? (
                      <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                    ) : null}
                  </Pressable>
                );
              })}
            </View>
          ) : null}

          {/* Step 3: Session */}
          {step === 3 ? (
            <View style={styles.optionList}>
              {sessions.map((sess) => {
                const active = sessionId === sess.id;
                return (
                  <Pressable
                    key={sess.id}
                    onPress={() => setSessionId(sess.id)}
                    style={[styles.optionCard, active && styles.optionCardActive]}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.optionTitle}>{sess.name}</Text>
                      <Text style={styles.optionSub}>Active Academic Session</Text>
                    </View>
                    {active ? (
                      <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                    ) : null}
                  </Pressable>
                );
              })}
            </View>
          ) : null}

          {/* Step 4: Medium */}
          {step === 4 ? (
            <View style={styles.optionList}>
              <Pressable
                onPress={() => setMedium("english")}
                style={[styles.optionCard, medium === "english" && styles.optionCardActive]}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.optionTitle}>English Medium</Text>
                  <Text style={styles.optionSub}>Textbooks and exams in English.</Text>
                </View>
                {medium === "english" ? (
                  <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                ) : null}
              </Pressable>

              <Pressable
                onPress={() => setMedium("urdu")}
                style={[styles.optionCard, medium === "urdu" && styles.optionCardActive]}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.optionTitle}>Urdu Medium</Text>
                  <Text style={styles.urduPreview}>اردو میڈیم نصابی کتب اور امتحانات</Text>
                </View>
                {medium === "urdu" ? (
                  <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                ) : null}
              </Pressable>
            </View>
          ) : null}

          {/* Step 5: Preferred Language */}
          {step === 5 ? (
            <View style={styles.optionList}>
              {(
                [
                  {
                    value: "english" as const,
                    title: "English",
                    sample: "Clear explanations in simple English.",
                    rtl: false,
                  },
                  {
                    value: "roman_urdu" as const,
                    title: "Roman Urdu",
                    sample: "Aasan samajh ke liye Roman Urdu mein wazahat.",
                    rtl: false,
                  },
                  {
                    value: "urdu" as const,
                    title: "Urdu (اردو)",
                    sample: "مکمل اردو زبان میں آسان اور واضح وضاحت۔",
                    rtl: true,
                  },
                ] as const
              ).map((lang) => {
                const active = preferredLanguage === lang.value;
                return (
                  <Pressable
                    key={lang.value}
                    onPress={() => setPreferredLanguage(lang.value)}
                    style={[styles.optionCard, active && styles.optionCardActive]}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={styles.optionTitle}>{lang.title}</Text>
                      <Text style={lang.rtl ? styles.urduPreview : styles.optionSub}>
                        {lang.sample}
                      </Text>
                    </View>
                    {active ? (
                      <Ionicons name="checkmark-circle" size={24} color={Colors.primaryBlue} />
                    ) : null}
                  </Pressable>
                );
              })}
            </View>
          ) : null}

          {/* Step 6: Subjects */}
          {step === 6 ? (
            <View style={styles.optionList}>
              <Text style={styles.helperText}>
                Showing subjects for {selectedClass?.name} ({selectedBoard?.name}). Selected:{" "}
                {subjectIds.length}
              </Text>
              {loadingSubjects ? (
                <LoadingView label="Loading subjects..." />
              ) : (
                subjects.map((sub) => {
                  const checked = subjectIds.includes(sub.id);
                  return (
                    <Pressable
                      key={sub.id}
                      onPress={() => toggleSubject(sub.id)}
                      style={[
                        styles.optionCard,
                        checked && {
                          borderColor: Colors.learningGreen,
                          backgroundColor: Colors.learningGreenSoft,
                        },
                      ]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionTitle}>{sub.name}</Text>
                        {sub.code ? <Text style={styles.optionSub}>{sub.code}</Text> : null}
                      </View>
                      <Ionicons
                        name={checked ? "checkbox" : "square-outline"}
                        size={24}
                        color={checked ? Colors.learningGreen : Colors.mutedText}
                      />
                    </Pressable>
                  );
                })
              )}
            </View>
          ) : null}

          {/* Step 7: Study Goals */}
          {step === 7 ? (
            <Card style={{ gap: 12 }}>
              <Text style={styles.optionTitle}>Daily Study Time</Text>
              <View style={styles.chipGrid}>
                {STUDY_TIME_OPTIONS.map((opt) => {
                  const active = dailyMinutes === opt.minutes;
                  return (
                    <Pressable
                      key={opt.minutes}
                      onPress={() => setDailyMinutes(opt.minutes)}
                      style={[styles.timeChip, active && styles.timeChipActive]}
                    >
                      <Text style={[styles.timeChipText, active && { color: Colors.white }]}>
                        {opt.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>

              <TextField
                label="Target Marks (Optional)"
                placeholder="e.g., 510"
                keyboardType="numeric"
                value={targetMarks}
                onChangeText={setTargetMarks}
              />

              <TextField
                label="Exam Date (Optional, YYYY-MM-DD)"
                placeholder="e.g., 2027-03-15"
                value={examDate}
                onChangeText={setExamDate}
              />
            </Card>
          ) : null}

          {/* Step 8: Summary */}
          {step === 8 ? (
            <Card style={{ gap: 10 }}>
              <Text style={styles.summaryRow}>Class: {selectedClass?.name}</Text>
              <Text style={styles.summaryRow}>Board: {selectedBoard?.name}</Text>
              <Text style={styles.summaryRow}>Session: {selectedSession?.name}</Text>
              <Text style={styles.summaryRow}>
                Medium: {medium === "urdu" ? "Urdu Medium" : "English Medium"}
              </Text>
              <Text style={styles.summaryRow}>
                Language:{" "}
                {preferredLanguage === "roman_urdu"
                  ? "Roman Urdu"
                  : preferredLanguage === "urdu"
                    ? "Urdu (اردو)"
                    : "English"}
              </Text>
              <Text style={styles.summaryRow}>Daily Goal: {dailyMinutes} minutes</Text>
              {targetMarks.trim() ? (
                <Text style={styles.summaryRow}>Target Marks: {targetMarks}</Text>
              ) : null}
              {examDate.trim() ? (
                <Text style={styles.summaryRow}>Exam Date: {examDate}</Text>
              ) : null}
              <Text style={[styles.optionTitle, { marginTop: 8 }]}>
                Selected Subjects ({selectedSubjects.length})
              </Text>
              <View style={styles.chipGrid}>
                {selectedSubjects.map((s) => (
                  <PillBadge key={s.id} label={s.name} tone="green" />
                ))}
              </View>
            </Card>
          ) : null}
        </ScrollView>

        <View style={styles.footer}>
          <PrimaryButton
            title="Back"
            variant="outline"
            disabled={step === 1 || submitting}
            onPress={() => {
              setError(null);
              setStep((prev) => Math.max(prev - 1, 1));
            }}
            style={{ flex: 1 }}
          />
          {step < TOTAL_STEPS ? (
            <PrimaryButton title="Continue" onPress={handleNext} style={{ flex: 1.5 }} />
          ) : (
            <PrimaryButton
              title="Complete Setup"
              variant="coral"
              loading={submitting}
              onPress={handleSubmit}
              style={{ flex: 1.5 }}
            />
          )}
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  topBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: Spacing.lg,
    paddingTop: Spacing.sm,
    paddingBottom: Spacing.sm,
  },
  signOutText: { fontSize: 14, fontWeight: "700", color: Colors.mutedText },
  progressTrack: {
    height: 6,
    marginHorizontal: Spacing.lg,
    backgroundColor: Colors.warmBorder,
    borderRadius: 99,
    overflow: "hidden",
  },
  progressFill: {
    height: "100%",
    backgroundColor: Colors.primaryBlue,
  },
  content: { padding: Spacing.lg, paddingBottom: 32 },
  stepTitle: {
    fontSize: 24,
    fontWeight: "800",
    color: Colors.darkText,
    marginBottom: Spacing.md,
  },
  helperText: { fontSize: 13, fontWeight: "600", color: Colors.mutedText, marginBottom: 4 },
  optionList: { gap: 12 },
  optionCard: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    backgroundColor: Colors.white,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    padding: 15,
  },
  optionCardActive: {
    borderColor: Colors.primaryBlue,
    backgroundColor: Colors.primaryBlueSoft,
  },
  gradeBubble: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: Colors.warmBackground,
    alignItems: "center",
    justifyContent: "center",
  },
  gradeBubbleActive: {
    backgroundColor: Colors.primaryBlue,
  },
  gradeText: { fontSize: 18, fontWeight: "800", color: Colors.darkText },
  optionTitle: { fontSize: 16, fontWeight: "700", color: Colors.darkText },
  optionSub: { fontSize: 13, color: Colors.mutedText, marginTop: 2 },
  urduPreview: {
    fontSize: 14,
    color: Colors.darkText,
    marginTop: 4,
    textAlign: "right",
    writingDirection: "rtl",
    lineHeight: 24,
  },
  chipGrid: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  timeChip: {
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: Radii.sm,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
  timeChipActive: {
    backgroundColor: Colors.primaryBlue,
    borderColor: Colors.primaryBlue,
  },
  timeChipText: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
  summaryRow: { fontSize: 15, fontWeight: "600", color: Colors.darkText },
  footer: {
    flexDirection: "row",
    gap: 12,
    padding: Spacing.md,
    paddingHorizontal: Spacing.lg,
    borderTopWidth: 1,
    borderTopColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
});
