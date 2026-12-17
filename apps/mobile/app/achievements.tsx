import type {
  AchievementCategory,
  AchievementItem,
  GamificationSummaryResponse,
} from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { MobileMascot } from "@/components/MobileMascot";
import { Card, LoadingView, PillBadge } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileGamificationApi } from "@/lib/gamification-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileAchievementsScreen() {
  const router = useRouter();
  const [summary, setSummary] = useState<GamificationSummaryResponse | null>(null);
  const [achievements, setAchievements] = useState<AchievementItem[]>([]);
  const [categoryFilter, setCategoryFilter] = useState<"all" | AchievementCategory>("all");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const [sum, ach] = await Promise.all([
        mobileGamificationApi.getSummary(),
        mobileGamificationApi.getAchievements(),
      ]);
      setSummary(sum);
      setAchievements(ach);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load achievements and streaks."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadData(false);
  }, [loadData]);

  if (loading && !summary) {
    return <LoadingView label="Loading Points, Streaks & Badges..." />;
  }

  const filtered =
    categoryFilter === "all"
      ? achievements
      : achievements.filter((a) => a.category === categoryFilter);
  const unlocked = filtered.filter((a) => a.unlocked);
  const locked = filtered.filter((a) => !a.unlocked);

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void loadData(true)}
            tintColor={Colors.primaryBlue}
          />
        }
      >
        <View style={styles.topRow}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
            <Text style={styles.backText}>Back</Text>
          </Pressable>
          <PillBadge
            label={`${achievements.filter((a) => a.unlocked).length}/${achievements.length} Unlocked`}
            tone="green"
          />
        </View>

        <View
          style={{
            flexDirection: "row",
            alignItems: "center",
            gap: 12,
            backgroundColor: Colors.primaryBlue,
            borderRadius: Radii.lg,
            padding: Spacing.md,
          }}
        >
          <MobileMascot
            mood={achievements.some((a) => a.unlocked) ? "cheering" : "encouraging"}
            size="md"
            compact
          />
          <View style={{ flex: 1, gap: 4 }}>
            <Text style={[styles.title, { color: Colors.white }]}>Achievements &amp; Streaks</Text>
            <Text style={[styles.subtitle, { color: "rgba(255,255,255,0.88)" }]}>
              Verified points ledger, daily streaks, and academic badges.
            </Text>
          </View>
        </View>

        <ScrollView horizontal showsHorizontalScrollIndicator={false}>
          <View style={{ flexDirection: "row", gap: 8 }}>
            {(
              [
                { id: "all", label: "All Badges" },
                { id: "study", label: "Study" },
                { id: "quiz", label: "Quiz" },
                { id: "flashcard", label: "Flashcards" },
                { id: "consistency", label: "Streaks" },
                { id: "learning", label: "Challenges" },
              ] as Array<{ id: "all" | AchievementCategory; label: string }>
            ).map((tab) => {
              const active = categoryFilter === tab.id;
              return (
                <Pressable
                  key={tab.id}
                  onPress={() => setCategoryFilter(tab.id)}
                  style={{
                    paddingHorizontal: 14,
                    paddingVertical: 7,
                    borderRadius: Radii.pill,
                    backgroundColor: active ? Colors.accentCoral : Colors.white,
                    borderWidth: 1,
                    borderColor: active ? Colors.accentCoral : Colors.warmBorder,
                  }}
                >
                  <Text
                    style={{
                      fontSize: 12,
                      fontWeight: "800",
                      color: active ? Colors.white : Colors.darkText,
                    }}
                  >
                    {tab.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </ScrollView>

        {error ? (
          <Card style={styles.errorCard}>
            <Text style={styles.errorText}>{error}</Text>
          </Card>
        ) : null}

        {summary ? (
          <>
            {/* Points Summary Grid */}
            <View style={styles.kpiRow}>
              <Card style={styles.kpiCard}>
                <Text style={[styles.kpiVal, { color: Colors.primaryBlue }]}>
                  {summary.total_points}
                </Text>
                <Text style={styles.kpiLbl}>Total Pts</Text>
              </Card>
              <Card style={styles.kpiCard}>
                <Text style={[styles.kpiVal, { color: Colors.learningGreenDark }]}>
                  +{summary.points_today}
                </Text>
                <Text style={styles.kpiLbl}>Today</Text>
              </Card>
              <Card style={styles.kpiCard}>
                <Text style={styles.kpiVal}>{summary.points_this_week}</Text>
                <Text style={styles.kpiLbl}>This Week</Text>
              </Card>
              <Card style={styles.kpiCard}>
                <Text style={styles.kpiVal}>{summary.points_this_month}</Text>
                <Text style={styles.kpiLbl}>Month</Text>
              </Card>
            </View>

            {/* Streak Calendar */}
            <Card style={{ gap: 12 }}>
              <View style={styles.rowBetween}>
                <View style={{ gap: 2 }}>
                  <Text style={styles.sectionTitle}>Learning Streak</Text>
                  <Text style={styles.metaText}>
                    Timezone: {summary.streak.timezone} • Best: {summary.streak.longest_streak} days
                  </Text>
                </View>
                <PillBadge
                  label={`${summary.streak.current_streak} Day Streak`}
                  tone={summary.streak.current_streak > 0 ? "coral" : "blue"}
                />
              </View>

              <View style={styles.weekRow}>
                {summary.streak.weekly_calendar.map((day) => (
                  <View key={day.date} style={styles.dayCol}>
                    <View
                      style={[
                        styles.dayDot,
                        day.is_active ? styles.dayDotActive : styles.dayDotIdle,
                      ]}
                    >
                      <Ionicons
                        name={day.is_active ? "flame" : "ellipse-outline"}
                        size={16}
                        color={day.is_active ? Colors.white : Colors.mutedText}
                      />
                    </View>
                    <Text style={styles.dayLabel}>{day.day_label}</Text>
                  </View>
                ))}
              </View>

              <Text style={styles.metaText}>
                Active days this week: {summary.streak.active_days_this_week}/7 • Total active days:{" "}
                {summary.streak.total_active_days}. Only completed study sessions, quizzes, flashcards,
                and fun activities count toward streaks.
              </Text>
            </Card>
          </>
        ) : null}

        {/* Unlocked Achievements */}
        <View style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Unlocked Badges ({unlocked.length})</Text>
          {unlocked.length === 0 ? (
            <Card>
              <Text style={styles.metaText}>
                No badges unlocked yet. Complete a study session, quiz, flashcard review, or daily
                challenge to earn your first badge!
              </Text>
            </Card>
          ) : (
            unlocked.map((item) => (
              <Card key={item.id} style={styles.badgeCardUnlocked}>
                <View style={styles.badgeIconUnlocked}>
                  <Ionicons name="trophy" size={20} color={Colors.learningGreenDark} />
                </View>
                <View style={{ flex: 1, gap: 3 }}>
                  <View style={styles.rowBetween}>
                    <Text style={styles.itemTitle}>{item.name}</Text>
                    <PillBadge label={`+${item.points_awarded ?? item.points_reward} pts`} tone="green" />
                  </View>
                  <Text style={styles.metaText}>{item.description}</Text>
                </View>
              </Card>
            ))
          )}
        </View>

        {/* Locked Achievements */}
        <View style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Upcoming Milestones ({locked.length})</Text>
          {locked.map((item) => (
            <Card key={item.id} style={styles.badgeCardLocked}>
              <View style={styles.badgeIconLocked}>
                <Ionicons name="lock-closed-outline" size={18} color={Colors.mutedText} />
              </View>
              <View style={{ flex: 1, gap: 3 }}>
                <View style={styles.rowBetween}>
                  <Text style={styles.itemTitle}>{item.name}</Text>
                  <PillBadge label={`+${item.points_reward} pts`} tone="blue" />
                </View>
                <Text style={styles.metaText}>{item.description}</Text>
              </View>
            </Card>
          ))}
        </View>

        {/* Recent Points Ledger */}
        {summary && summary.recent_transactions.length > 0 ? (
          <View style={{ gap: 10 }}>
            <Text style={styles.sectionTitle}>Recent Points Activity</Text>
            {summary.recent_transactions.slice(0, 10).map((tx) => (
              <Card key={tx.id} style={styles.txCard}>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.itemTitle}>{tx.description}</Text>
                  <Text style={styles.metaText}>
                    {tx.source_type.replace(/_/g, " ")} •{" "}
                    {new Date(tx.created_at).toLocaleDateString()}
                  </Text>
                </View>
                <Text
                  style={[
                    styles.txPoints,
                    { color: tx.points >= 0 ? Colors.learningGreenDark : Colors.accentCoral },
                  ]}
                >
                  {tx.points >= 0 ? `+${tx.points}` : tx.points}
                </Text>
              </Card>
            ))}
          </View>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.md, gap: Spacing.md, paddingBottom: 40 },
  topRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  backBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingVertical: 4 },
  backText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  header: { gap: 4 },
  title: { fontSize: 24, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  errorCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  kpiRow: { flexDirection: "row", gap: 8 },
  kpiCard: { flex: 1, alignItems: "center", paddingVertical: 12, paddingHorizontal: 6, gap: 2 },
  kpiVal: { fontSize: 18, fontWeight: "800", color: Colors.darkText },
  kpiLbl: { fontSize: 10, fontWeight: "700", color: Colors.mutedText },
  rowBetween: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  metaText: { fontSize: 12, color: Colors.mutedText, lineHeight: 17 },
  weekRow: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 4 },
  dayCol: { alignItems: "center", gap: 4 },
  dayDot: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: "center",
    justifyContent: "center",
  },
  dayDotActive: { backgroundColor: Colors.accentCoral },
  dayDotIdle: { backgroundColor: Colors.warmBackground, borderWidth: 1, borderColor: Colors.warmBorder },
  dayLabel: { fontSize: 11, fontWeight: "700", color: Colors.mutedText },
  badgeCardUnlocked: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderColor: Colors.learningGreen,
    backgroundColor: Colors.learningGreenSoft,
  },
  badgeCardLocked: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    opacity: 0.9,
  },
  badgeIconUnlocked: {
    width: 40,
    height: 40,
    borderRadius: Radii.md,
    backgroundColor: Colors.white,
    alignItems: "center",
    justifyContent: "center",
  },
  badgeIconLocked: {
    width: 40,
    height: 40,
    borderRadius: Radii.md,
    backgroundColor: Colors.warmBackground,
    alignItems: "center",
    justifyContent: "center",
  },
  itemTitle: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  txCard: { flexDirection: "row", alignItems: "center", gap: 10 },
  txPoints: { fontSize: 16, fontWeight: "800" },
});
