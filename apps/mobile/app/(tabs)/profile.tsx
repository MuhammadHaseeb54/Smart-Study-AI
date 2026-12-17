import { Ionicons } from "@expo/vector-icons";
import type {
  AcademicClass,
  AcademicSession,
  EducationBoard,
  PreferredLanguage,
  StudyMedium,
  Subject,
} from "@smartstudy/shared-types";
import { useFocusEffect } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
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

export default function ProfileTabScreen() {
  const { user, setUserState, signOut } = useAuth();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);

  const [fullName, setFullName] = useState("");
  const [classId, setClassId] = useState("");
  const [boardId, setBoardId] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [medium, setMedium] = useState<StudyMedium>("english");
  const [preferredLanguage, setPreferredLanguage] = useState<PreferredLanguage>("roman_urdu");
  const [subjectIds, setSubjectIds] = useState<string[]>([]);
  const [dailyMinutes, setDailyMinutes] = useState("90");
  const [targetMarks, setTargetMarks] = useState("");
  const [examDate, setExamDate] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [profile, clsList, brdList, sesList] = await Promise.all([
        mobileStudentsApi.getProfile(),
        mobileAcademicsApi.getClasses(),
        mobileAcademicsApi.getBoards(),
        mobileAcademicsApi.getSessions(),
      ]);
      setClasses(clsList);
      setBoards(brdList);
      setSessions(sesList);
      setFullName(profile.full_name);
      setClassId(profile.class_id);
      setBoardId(profile.board_id);
      setSessionId(profile.academic_session_id ?? "");
      setMedium(profile.medium);
      setPreferredLanguage(profile.preferred_language);
      setSubjectIds(profile.subjects.map((s) => s.id));
      setDailyMinutes(profile.daily_study_minutes ? String(profile.daily_study_minutes) : "90");
      setTargetMarks(profile.target_marks ? String(profile.target_marks) : "");
      setExamDate(profile.exam_date ?? "");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load profile."));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadAll();
    }, [loadAll])
  );

  useEffect(() => {
    if (!classId) return;
    let cancelled = false;
    mobileAcademicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then((list) => {
        if (!cancelled) {
          setSubjects(list);
          const valid = new Set(list.map((s) => s.id));
          setSubjectIds((prev) => prev.filter((id) => valid.has(id)));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [classId, boardId]);

  const handleSave = async () => {
    setError(null);
    setSuccess(null);
    if (subjectIds.length === 0) {
      setError("Please keep at least one subject selected.");
      return;
    }
    setSaving(true);
    try {
      const updated = await mobileStudentsApi.updateProfile({
        full_name: fullName.trim(),
        class_id: classId,
        board_id: boardId,
        academic_session_id: sessionId || null,
        medium,
        preferred_language: preferredLanguage,
        subject_ids: subjectIds,
        daily_study_minutes: dailyMinutes ? Number(dailyMinutes) : null,
        target_marks: targetMarks.trim() ? Number(targetMarks) : null,
        exam_date: examDate.trim() ? examDate.trim() : null,
      });
      if (user) {
        setUserState({ ...user, full_name: updated.full_name });
      }
      setSuccess("Profile saved successfully.");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to update profile."));
    } finally {
      setSaving(false);
    }
  };

  if (loading && !fullName) {
    return <LoadingView label="Loading your profile..." />;
  }

  if (error && !fullName) {
    return <ErrorView message={error} onRetry={() => void loadAll()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        <ScrollView
          contentContainerStyle={styles.container}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.headerRow}>
            <View>
              <Text style={styles.title}>Student Profile</Text>
              <Text style={styles.subtitle}>{user?.email}</Text>
            </View>
            <PillBadge label="Student" tone="blue" />
          </View>

          {error ? <BannerAlert message={error} type="error" /> : null}
          {success ? <BannerAlert message={success} type="success" /> : null}

          <Card>
            <TextField label="Full Name" value={fullName} onChangeText={setFullName} />

            <Text style={styles.groupLabel}>Class</Text>
            <View style={styles.chipRow}>
              {classes.map((cls) => (
                <Pressable
                  key={cls.id}
                  onPress={() => setClassId(cls.id)}
                  style={[styles.chip, classId === cls.id && styles.chipActive]}
                >
                  <Text style={[styles.chipText, classId === cls.id && { color: Colors.white }]}>
                    {cls.name}
                  </Text>
                </Pressable>
              ))}
            </View>

            <Text style={styles.groupLabel}>Punjab Education Board</Text>
            <View style={styles.chipRow}>
              {boards.map((b) => (
                <Pressable
                  key={b.id}
                  onPress={() => setBoardId(b.id)}
                  style={[styles.chip, boardId === b.id && styles.chipActive]}
                >
                  <Text style={[styles.chipText, boardId === b.id && { color: Colors.white }]}>
                    {b.name}
                  </Text>
                </Pressable>
              ))}
            </View>

            <Text style={styles.groupLabel}>Academic Session</Text>
            <View style={styles.chipRow}>
              {sessions.map((s) => (
                <Pressable
                  key={s.id}
                  onPress={() => setSessionId(s.id)}
                  style={[styles.chip, sessionId === s.id && styles.chipActive]}
                >
                  <Text style={[styles.chipText, sessionId === s.id && { color: Colors.white }]}>
                    {s.name}
                  </Text>
                </Pressable>
              ))}
            </View>

            <Text style={styles.groupLabel}>Medium</Text>
            <View style={styles.chipRow}>
              {(["english", "urdu"] as const).map((m) => (
                <Pressable
                  key={m}
                  onPress={() => setMedium(m)}
                  style={[styles.chip, medium === m && styles.chipActive]}
                >
                  <Text style={[styles.chipText, medium === m && { color: Colors.white }]}>
                    {m === "english" ? "English Medium" : "Urdu Medium (اردو)"}
                  </Text>
                </Pressable>
              ))}
            </View>

            <Text style={styles.groupLabel}>Explanation Language</Text>
            <View style={styles.chipRow}>
              {(
                [
                  { id: "english", label: "English" },
                  { id: "roman_urdu", label: "Roman Urdu" },
                  { id: "urdu", label: "Urdu (اردو)" },
                ] as const
              ).map((l) => (
                <Pressable
                  key={l.id}
                  onPress={() => setPreferredLanguage(l.id)}
                  style={[styles.chip, preferredLanguage === l.id && styles.chipActive]}
                >
                  <Text
                    style={[
                      styles.chipText,
                      preferredLanguage === l.id && { color: Colors.white },
                    ]}
                  >
                    {l.label}
                  </Text>
                </Pressable>
              ))}
            </View>

            <Text style={styles.groupLabel}>Selected Subjects ({subjectIds.length})</Text>
            <View style={styles.chipRow}>
              {subjects.map((subj) => {
                const selected = subjectIds.includes(subj.id);
                return (
                  <Pressable
                    key={subj.id}
                    onPress={() =>
                      setSubjectIds((prev) =>
                        prev.includes(subj.id)
                          ? prev.filter((id) => id !== subj.id)
                          : [...prev, subj.id]
                      )
                    }
                    style={[
                      styles.chip,
                      selected && {
                        backgroundColor: Colors.learningGreen,
                        borderColor: Colors.learningGreen,
                      },
                    ]}
                  >
                    <Text style={[styles.chipText, selected && { color: Colors.white }]}>
                      {subj.name}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <TextField
              label="Daily Study Time (minutes)"
              keyboardType="numeric"
              value={dailyMinutes}
              onChangeText={setDailyMinutes}
            />
            <TextField
              label="Target Marks (Optional)"
              keyboardType="numeric"
              value={targetMarks}
              onChangeText={setTargetMarks}
            />
            <TextField
              label="Exam Date (YYYY-MM-DD)"
              placeholder="2027-03-15"
              value={examDate}
              onChangeText={setExamDate}
            />

            <PrimaryButton title="Save Profile Changes" onPress={handleSave} loading={saving} />
          </Card>

          <PrimaryButton
            title="Log Out"
            variant="outline"
            onPress={() => void signOut()}
          />
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 40 },
  headerRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  title: { fontSize: 24, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 13, color: Colors.mutedText, marginTop: 2 },
  groupLabel: {
    fontSize: 13,
    fontWeight: "800",
    color: Colors.darkText,
    marginTop: 8,
    marginBottom: 8,
  },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginBottom: 12 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: Radii.sm,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
  chipActive: {
    backgroundColor: Colors.primaryBlue,
    borderColor: Colors.primaryBlue,
  },
  chipText: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
});
