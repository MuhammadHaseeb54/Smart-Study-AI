import { Ionicons } from "@expo/vector-icons";
import type { RevisionFrequency, Subject, WeekdayKey } from "@smartstudy/shared-types";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  BannerAlert,
  Card,
  LoadingView,
  PrimaryButton,
  TextField,
} from "@/components/ui";
import { getMobileErrorMessage, mobileStudentsApi } from "@/lib/api-client";
import { mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

const DAYS: Array<{ key: WeekdayKey; label: string }> = [
  { key: "mon", label: "Mon" },
  { key: "tue", label: "Tue" },
  { key: "wed", label: "Wed" },
  { key: "thu", label: "Thu" },
  { key: "fri", label: "Fri" },
  { key: "sat", label: "Sat" },
  { key: "sun", label: "Sun" },
];

export default function MobileStudyPreferencesScreen() {
  const router = useRouter();
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [dailyTarget, setDailyTarget] = useState("120");
  const [startTime, setStartTime] = useState("16:00");
  const [endTime, setEndTime] = useState("21:00");
  const [sessionMinutes, setSessionMinutes] = useState("45");
  const [breakMinutes, setBreakMinutes] = useState("10");
  const [examDate, setExamDate] = useState("");
  const [studyDays, setStudyDays] = useState<WeekdayKey[]>([
    "mon",
    "tue",
    "wed",
    "thu",
    "fri",
    "sat",
  ]);
  const [revisionFreq, setRevisionFreq] = useState<RevisionFrequency>("spaced_1_3_7");
  const [priorities, setPriorities] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadPrefs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [prefs, mySubjects] = await Promise.all([
        mobilePlannerApi.getPreferences(),
        mobileStudentsApi.getSubjects(),
      ]);
      setSubjects(mySubjects);
      setDailyTarget(String(prefs.daily_target_minutes));
      setStartTime(prefs.preferred_start_time.slice(0, 5));
      setEndTime(prefs.preferred_end_time.slice(0, 5));
      setSessionMinutes(String(prefs.preferred_session_minutes));
      setBreakMinutes(String(prefs.break_duration_minutes));
      setExamDate(prefs.exam_date ?? "");
      setStudyDays(prefs.study_days);
      setRevisionFreq(prefs.revision_frequency);
      const map: Record<string, number> = {};
      for (const s of mySubjects) {
        const match = prefs.priority_subjects.find((p) => p.subject_id === s.id);
        map[s.id] = match?.priority_level ?? 1;
      }
      setPriorities(map);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load study preferences."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPrefs();
  }, [loadPrefs]);

  const toggleDay = (day: WeekdayKey) => {
    setStudyDays((prev) =>
      prev.includes(day) ? prev.filter((d) => d !== day) : [...prev, day]
    );
  };

  const handleSave = async () => {
    setError(null);
    setNotice(null);
    if (studyDays.length === 0) {
      setError("Select at least one study day.");
      return;
    }
    setSaving(true);
    try {
      await mobilePlannerApi.updatePreferences({
        daily_target_minutes: Number.parseInt(dailyTarget, 10) || 120,
        preferred_start_time: `${startTime}:00`,
        preferred_end_time: `${endTime}:00`,
        preferred_session_minutes: Number.parseInt(sessionMinutes, 10) || 45,
        break_duration_minutes: Number.parseInt(breakMinutes, 10) || 10,
        study_days: studyDays,
        revision_frequency: revisionFreq,
        exam_date: examDate.trim() || null,
        priority_subjects: subjects.map((s) => ({
          subject_id: s.id,
          priority_level: priorities[s.id] ?? 1,
          self_estimated_difficulty: Math.min(5, (priorities[s.id] ?? 1) + 1),
        })),
      });
      setNotice("Study preferences saved!");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Failed to save preferences."));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <LoadingView label="Loading Study Preferences..." />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
          </Pressable>
          <Text style={styles.title}>Study Preferences</Text>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}
        {notice ? <BannerAlert message={notice} type="success" /> : null}

        <Card>
          <TextField
            label="Daily Study Target (minutes)"
            value={dailyTarget}
            onChangeText={setDailyTarget}
            keyboardType="number-pad"
          />
          <TextField
            label="Start Time (HH:MM, 24h)"
            value={startTime}
            onChangeText={setStartTime}
            placeholder="16:00"
          />
          <TextField
            label="End Time (HH:MM, 24h)"
            value={endTime}
            onChangeText={setEndTime}
            placeholder="21:00"
          />
          <TextField
            label="Session Length (minutes)"
            value={sessionMinutes}
            onChangeText={setSessionMinutes}
            keyboardType="number-pad"
          />
          <TextField
            label="Break Duration (minutes)"
            value={breakMinutes}
            onChangeText={setBreakMinutes}
            keyboardType="number-pad"
          />
          <TextField
            label="Exam Date (YYYY-MM-DD, optional)"
            value={examDate}
            onChangeText={setExamDate}
            placeholder="2026-06-15"
          />

          <Text style={styles.label}>Study Days</Text>
          <View style={styles.chipWrap}>
            {DAYS.map((day) => {
              const active = studyDays.includes(day.key);
              return (
                <Pressable
                  key={day.key}
                  onPress={() => toggleDay(day.key)}
                  style={[styles.chip, active ? styles.chipActive : null]}
                >
                  <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                    {day.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </Card>

        <Card style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Subject Priorities (1 = Standard, 3 = High)</Text>
          {subjects.map((subj) => {
            const level = priorities[subj.id] ?? 1;
            return (
              <View key={subj.id} style={styles.rowBetween}>
                <Text style={styles.boldText}>{subj.name}</Text>
                <View style={styles.levelRow}>
                  {[1, 2, 3].map((val) => (
                    <Pressable
                      key={val}
                      onPress={() => setPriorities((prev) => ({ ...prev, [subj.id]: val }))}
                      style={[styles.levelBtn, level === val ? styles.levelActive : null]}
                    >
                      <Text style={[styles.levelText, level === val ? styles.levelTextActive : null]}>
                        {val}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              </View>
            );
          })}
        </Card>

        <PrimaryButton title="Save Study Preferences" loading={saving} onPress={() => void handleSave()} />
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
  sectionTitle: { fontSize: 15, fontWeight: "800", color: Colors.darkText },
  label: { fontSize: 14, fontWeight: "700", color: Colors.darkText, marginBottom: 8 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    borderRadius: Radii.pill,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    paddingHorizontal: 12,
    paddingVertical: 8,
    backgroundColor: Colors.white,
  },
  chipActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  chipText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  chipTextActive: { color: Colors.white },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  boldText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  levelRow: { flexDirection: "row", gap: 6 },
  levelBtn: {
    width: 32,
    height: 32,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    alignItems: "center",
    justifyContent: "center",
  },
  levelActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  levelText: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
  levelTextActive: { color: Colors.white },
});
