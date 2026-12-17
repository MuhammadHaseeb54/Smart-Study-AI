import type { StudentRecommendationCard } from "@smartstudy/shared-types";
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

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileGamificationApi } from "@/lib/gamification-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileRecommendationsScreen() {
  const router = useRouter();
  const [items, setItems] = useState<StudentRecommendationCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadRecommendations = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const data = await mobileGamificationApi.listRecommendations();
      setItems(data);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load personalized recommendations."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadRecommendations(false);
  }, [loadRecommendations]);

  const handleAddToPlan = async (rec: StudentRecommendationCard) => {
    setBusyId(rec.id);
    setError(null);
    setBanner(null);
    try {
      const res = await mobileGamificationApi.addRecommendationToPlan(rec.id);
      setBanner(res.message);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not add recommendation to study planner."));
    } finally {
      setBusyId(null);
    }
  };

  const handleComplete = async (recId: string) => {
    setBusyId(recId);
    setError(null);
    try {
      await mobileGamificationApi.completeRecommendation(recId);
      setItems((prev) => prev.filter((item) => item.id !== recId));
      setBanner("Recommendation marked as completed.");
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not complete recommendation."));
    } finally {
      setBusyId(null);
    }
  };

  const handleDismiss = async (recId: string) => {
    setBusyId(recId);
    setError(null);
    try {
      await mobileGamificationApi.dismissRecommendation(recId);
      setItems((prev) => prev.filter((item) => item.id !== recId));
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not dismiss recommendation."));
    } finally {
      setBusyId(null);
    }
  };

  if (loading && items.length === 0) {
    return <LoadingView label="Generating Personalized Recommendations..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void loadRecommendations(true)}
            tintColor={Colors.primaryBlue}
          />
        }
      >
        <View style={styles.topRow}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
            <Text style={styles.backText}>Back</Text>
          </Pressable>
          <PillBadge label={`${items.length} Active`} tone="blue" />
        </View>

        <View style={styles.header}>
          <Text style={styles.title}>Recommended Next Steps</Text>
          <Text style={styles.subtitle}>
            Data-backed suggestions derived from your verified quiz performance, due flashcards,
            and study history.
          </Text>
        </View>

        {error ? (
          <Card style={styles.errorCard}>
            <Text style={styles.errorText}>{error}</Text>
          </Card>
        ) : null}

        {banner ? (
          <Card style={styles.successCard}>
            <Text style={styles.successText}>{banner}</Text>
          </Card>
        ) : null}

        {items.length === 0 ? (
          <Card style={{ gap: 8 }}>
            <Text style={styles.sectionTitle}>All Caught Up!</Text>
            <Text style={styles.metaText}>
              Complete a chapter quiz, mock exam, or flashcard session so SmartStudy AI can build
              evidence-based study recommendations for your syllabus.
            </Text>
          </Card>
        ) : (
          items.map((rec) => {
            const tone =
              rec.priority === "high"
                ? "coral"
                : rec.recommendation_type === "strength"
                  ? "green"
                  : "blue";
            return (
              <Card key={rec.id} style={{ gap: 10 }}>
                <View style={styles.badgeRow}>
                  <PillBadge
                    label={rec.recommendation_type.replace(/_/g, " ").toUpperCase()}
                    tone={tone}
                  />
                  <PillBadge label={`${rec.priority.toUpperCase()} PRIORITY`} tone={tone} />
                </View>

                <View style={{ gap: 4 }}>
                  <Text style={styles.itemTitle}>{rec.title}</Text>
                  <Text style={styles.subjectMeta}>
                    {rec.subject_name}
                    {rec.chapter_title ? ` • ${rec.chapter_title}` : ""}
                    {rec.topic_name ? ` • ${rec.topic_name}` : ""}
                  </Text>
                  <Text style={styles.bodyText}>{rec.explanation}</Text>
                  <Text style={styles.reasonText}>Evidence: {rec.reason}</Text>
                </View>

                <View style={styles.actionStack}>
                  <PrimaryButton
                    title={busyId === rec.id ? "Adding..." : "Add to Study Planner"}
                    disabled={busyId !== null}
                    onPress={() => void handleAddToPlan(rec)}
                  />
                  <View style={styles.secondaryRow}>
                    <Pressable
                      disabled={busyId !== null}
                      onPress={() => void handleComplete(rec.id)}
                      style={styles.completeBtn}
                    >
                      <Text style={styles.completeBtnText}>Mark Complete</Text>
                    </Pressable>
                    <Pressable
                      disabled={busyId !== null}
                      onPress={() => void handleDismiss(rec.id)}
                      style={styles.dismissBtn}
                    >
                      <Text style={styles.dismissBtnText}>Dismiss</Text>
                    </Pressable>
                  </View>
                </View>
              </Card>
            );
          })
        )}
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
  successCard: { borderColor: Colors.learningGreen, backgroundColor: Colors.learningGreenSoft },
  successText: { fontSize: 13, color: Colors.learningGreenDark, fontWeight: "700" },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  badgeRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  itemTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  subjectMeta: { fontSize: 12, fontWeight: "700", color: Colors.primaryBlue },
  bodyText: { fontSize: 13, color: Colors.darkText, lineHeight: 19 },
  reasonText: { fontSize: 12, color: Colors.mutedText, lineHeight: 17, fontStyle: "italic" },
  metaText: { fontSize: 12, color: Colors.mutedText, lineHeight: 18 },
  actionStack: { gap: 8, marginTop: 2 },
  secondaryRow: { flexDirection: "row", gap: 8 },
  completeBtn: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: Radii.md,
    backgroundColor: Colors.learningGreenSoft,
    borderWidth: 1,
    borderColor: Colors.learningGreen,
    alignItems: "center",
  },
  completeBtnText: { fontSize: 13, fontWeight: "700", color: Colors.learningGreenDark },
  dismissBtn: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: Radii.md,
    backgroundColor: Colors.warmBackground,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    alignItems: "center",
  },
  dismissBtnText: { fontSize: 13, fontWeight: "700", color: Colors.mutedText },
});
