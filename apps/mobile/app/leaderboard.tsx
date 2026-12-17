import type { LeaderboardResponse } from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileGamificationApi } from "@/lib/gamification-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

type PeriodKey = "weekly" | "monthly" | "all-time";

export default function MobileLeaderboardScreen() {
  const router = useRouter();
  const [period, setPeriod] = useState<PeriodKey>("weekly");
  const [board, setBoard] = useState<LeaderboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [savingPref, setSavingPref] = useState(false);
  const [nickname, setNickname] = useState("");
  const [isVisible, setIsVisible] = useState(true);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadLeaderboard = useCallback(
    async (targetPeriod: PeriodKey, isRefresh = false) => {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);
      setError(null);
      try {
        const data = await mobileGamificationApi.getLeaderboard(targetPeriod);
        setBoard(data);
        setNickname(data.current_student_preference.display_name || "");
        setIsVisible(data.current_student_preference.is_visible);
      } catch (err) {
        setError(getMobileErrorMessage(err, "Unable to load cohort leaderboard."));
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    []
  );

  useEffect(() => {
    void loadLeaderboard(period, false);
  }, [period, loadLeaderboard]);

  const handleSavePrivacy = async () => {
    setSavingPref(true);
    setError(null);
    setStatusMessage(null);
    try {
      const updated = await mobileGamificationApi.updateLeaderboardPreference({
        display_name: nickname.trim() || null,
        is_visible: isVisible,
      });
      setNickname(updated.display_name || "");
      setIsVisible(updated.is_visible);
      setStatusMessage("Privacy preferences saved.");
      await loadLeaderboard(period, true);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not update leaderboard privacy."));
    } finally {
      setSavingPref(false);
    }
  };

  if (loading && !board) {
    return <LoadingView label="Loading Cohort Leaderboard..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void loadLeaderboard(period, true)}
            tintColor={Colors.primaryBlue}
          />
        }
      >
        <View style={styles.topRow}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
            <Text style={styles.backText}>Back</Text>
          </Pressable>
          {board ? (
            <PillBadge label={`${board.board_name} • ${board.class_name}`} tone="blue" />
          ) : null}
        </View>

        <View style={styles.header}>
          <Text style={styles.title}>Cohort Leaderboard</Text>
          <Text style={styles.subtitle}>
            Healthy academic rankings strictly within your own board, class, and session. Emails
            are never displayed.
          </Text>
        </View>

        {error ? (
          <Card style={styles.errorCard}>
            <Text style={styles.errorText}>{error}</Text>
          </Card>
        ) : null}

        {statusMessage ? (
          <Card style={styles.successCard}>
            <Text style={styles.successText}>{statusMessage}</Text>
          </Card>
        ) : null}

        {/* Period Switcher */}
        <View style={styles.segmentRow}>
          {(
            [
              ["weekly", "Weekly"],
              ["monthly", "Monthly"],
              ["all-time", "All-Time"],
            ] as const
          ).map(([key, label]) => {
            const active = period === key;
            return (
              <Pressable
                key={key}
                onPress={() => setPeriod(key)}
                style={[styles.segmentBtn, active && styles.segmentBtnActive]}
              >
                <Text style={[styles.segmentText, active && styles.segmentTextActive]}>
                  {label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {/* Current Standing */}
        {board?.current_student_entry ? (
          <Card style={styles.myRankCard}>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={styles.myRankLabel}>Your Standing</Text>
              <Text style={styles.myRankName}>{board.current_student_entry.display_name}</Text>
              <Text style={styles.metaText}>
                Rank #{board.current_student_entry.rank} •{" "}
                {board.current_student_entry.achievements_count} badges •{" "}
                {board.current_student_entry.current_streak}d streak
              </Text>
            </View>
            <View style={{ alignItems: "flex-end" }}>
              <Text style={styles.pointsBig}>{board.current_student_entry.points}</Text>
              <Text style={styles.metaText}>pts</Text>
            </View>
          </Card>
        ) : null}

        {/* Board Entries or Notice */}
        {board && (!board.leaderboard_enabled || board.entries.length === 0) ? (
          <Card style={{ gap: 6 }}>
            <Text style={styles.sectionTitle}>Cohort Standings</Text>
            <Text style={styles.metaText}>
              {board.notice ||
                "No visible cohort rankings available for this period yet. Earn points by studying or completing quizzes."}
            </Text>
          </Card>
        ) : board ? (
          <View style={{ gap: 8 }}>
            <Text style={styles.sectionTitle}>
              Rankings ({board.total_participants} visible students)
            </Text>
            {board.notice ? <Text style={styles.metaText}>{board.notice}</Text> : null}
            {board.entries.map((entry) => (
              <Card
                key={entry.student_id}
                style={entry.is_current_student ? styles.entrySelf : styles.entryCard}
              >
                <View style={styles.rankBadge}>
                  <Text style={styles.rankText}>#{entry.rank}</Text>
                </View>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.entryName}>
                    {entry.display_name}
                    {entry.is_current_student ? " (You)" : ""}
                  </Text>
                  <Text style={styles.metaText}>
                    {entry.achievements_count} badges • {entry.current_streak}d streak
                  </Text>
                </View>
                <Text style={styles.entryPoints}>{entry.points} pts</Text>
              </Card>
            ))}
          </View>
        ) : null}

        {/* Privacy Controls */}
        <Card style={{ gap: 12 }}>
          <Text style={styles.sectionTitle}>Privacy & Display Settings</Text>
          <View style={{ gap: 6 }}>
            <Text style={styles.inputLabel}>Leaderboard Nickname (Optional)</Text>
            <TextInput
              value={nickname}
              onChangeText={setNickname}
              placeholder="Leave blank to use your first name"
              placeholderTextColor={Colors.mutedText}
              style={styles.input}
            />
          </View>
          <View style={styles.switchRow}>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={styles.entryName}>Appear on Cohort Leaderboard</Text>
              <Text style={styles.metaText}>
                Turn off to hide your profile from other students while still tracking your own
                points.
              </Text>
            </View>
            <Switch
              value={isVisible}
              onValueChange={setIsVisible}
              trackColor={{ false: Colors.warmBorder, true: Colors.learningGreen }}
              thumbColor={Colors.white}
            />
          </View>
          <PrimaryButton
            title={savingPref ? "Saving..." : "Save Privacy Settings"}
            disabled={savingPref}
            onPress={() => void handleSavePrivacy()}
          />
        </Card>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.md, gap: Spacing.md, paddingBottom: 40 },
  topRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  backBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingVertical: 4 },
  backText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  header: { gap: 4 },
  title: { fontSize: 24, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  errorCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  successCard: { borderColor: Colors.learningGreen, backgroundColor: Colors.learningGreenSoft },
  successText: { fontSize: 13, color: Colors.learningGreenDark, fontWeight: "700" },
  segmentRow: { flexDirection: "row", gap: 8 },
  segmentBtn: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
    alignItems: "center",
  },
  segmentBtnActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  segmentText: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
  segmentTextActive: { color: Colors.white },
  myRankCard: {
    flexDirection: "row",
    alignItems: "center",
    borderColor: Colors.primaryBlue,
    backgroundColor: Colors.primaryBlueSoft,
  },
  myRankLabel: { fontSize: 11, fontWeight: "800", color: Colors.primaryBlue, textTransform: "uppercase" },
  myRankName: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  pointsBig: { fontSize: 22, fontWeight: "800", color: Colors.primaryBlue },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  metaText: { fontSize: 12, color: Colors.mutedText, lineHeight: 17 },
  entryCard: { flexDirection: "row", alignItems: "center", gap: 12 },
  entrySelf: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderColor: Colors.learningGreen,
    backgroundColor: Colors.learningGreenSoft,
  },
  rankBadge: {
    width: 38,
    height: 38,
    borderRadius: Radii.md,
    backgroundColor: Colors.warmBackground,
    alignItems: "center",
    justifyContent: "center",
  },
  rankText: { fontSize: 14, fontWeight: "800", color: Colors.darkText },
  entryName: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  entryPoints: { fontSize: 15, fontWeight: "800", color: Colors.primaryBlue },
  inputLabel: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  input: {
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    backgroundColor: Colors.white,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: Colors.darkText,
  },
  switchRow: { flexDirection: "row", alignItems: "center", gap: 12 },
});
