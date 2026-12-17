import type { PastPaperAnalysisOverview } from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import React, { useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileAssessmentApi } from "@/lib/assessment-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobilePastPaperAnalysisScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ subjectId?: string }>();
  const subjectId = params.subjectId ? String(params.subjectId) : undefined;

  const [overview, setOverview] = useState<PastPaperAnalysisOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const data = await mobileAssessmentApi.getPastPaperOverview({
          subject_id: subjectId,
        });
        setOverview(data);
      } catch (err) {
        setError(getMobileErrorMessage(err, "Unable to load historical past paper analysis."));
      } finally {
        setLoading(false);
      }
    })();
  }, [subjectId]);

  if (loading) {
    return <LoadingView label="Analyzing verified past papers..." />;
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={{ padding: 6 }}>
          <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
        </Pressable>
        <Text style={styles.topTitle}>Past Paper Intelligence</Text>
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        {error || !overview ? (
          <Card>
            <Text style={styles.errorText}>{error || "No data available."}</Text>
          </Card>
        ) : (
          <>
            <Card style={styles.disclaimerCard}>
              <Text style={styles.disclaimerTitle}>Historical Trend Disclaimer</Text>
              <Text style={styles.disclaimerBody}>{overview.accuracy_disclaimer}</Text>
              {overview.data_limitation_note ? (
                <Text style={styles.limitationBody}>{overview.data_limitation_note}</Text>
              ) : null}
            </Card>

            <View style={styles.kpiRow}>
              <Card style={styles.kpiCard}>
                <Text style={styles.kpiVal}>{overview.papers_analyzed}</Text>
                <Text style={styles.kpiLbl}>Papers Analyzed</Text>
              </Card>
              <Card style={styles.kpiCard}>
                <Text style={[styles.kpiVal, { color: Colors.primaryBlue }]}>
                  {overview.verified_questions_analyzed}
                </Text>
                <Text style={styles.kpiLbl}>Verified Questions</Text>
              </Card>
            </View>

            <Text style={styles.sectionTitle}>Topic Historical Frequency</Text>
            {overview.top_topics.length === 0 ? (
              <Card>
                <Text style={styles.metaText}>
                  No verified past paper questions are available for this subject yet.
                </Text>
              </Card>
            ) : (
              overview.top_topics.map((topic) => (
                <Card key={`${topic.topic_id ?? topic.topic_name}`} style={{ gap: 6 }}>
                  <View style={styles.rowBetween}>
                    <Text style={styles.topicTitle}>{topic.topic_name}</Text>
                    <PillBadge label={`${topic.paper_coverage_percentage}% papers`} tone="blue" />
                  </View>
                  <Text style={styles.metaText}>
                    Appeared {topic.appearances}x across {topic.papers_with_topic} paper(s) •
                    Years: {topic.years_found.join(", ")}
                  </Text>
                  <View style={styles.barTrack}>
                    <View
                      style={[
                        styles.barFill,
                        { width: `${Math.min(100, Math.max(8, topic.paper_coverage_percentage))}%` },
                      ]}
                    />
                  </View>
                </Card>
              ))
            )}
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
  disclaimerCard: { backgroundColor: "#EEF4FF", gap: 6 },
  disclaimerTitle: { fontSize: 13, fontWeight: "800", color: Colors.primaryBlue },
  disclaimerBody: { fontSize: 12, color: Colors.darkText, lineHeight: 18 },
  limitationBody: { fontSize: 12, color: "#92400E", fontWeight: "600", lineHeight: 17 },
  kpiRow: { flexDirection: "row", gap: 10 },
  kpiCard: { flex: 1, alignItems: "center", paddingVertical: 14, gap: 2 },
  kpiVal: { fontSize: 22, fontWeight: "800", color: Colors.darkText },
  kpiLbl: { fontSize: 11, fontWeight: "700", color: Colors.mutedText },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8 },
  topicTitle: { flex: 1, fontSize: 14, fontWeight: "800", color: Colors.darkText },
  metaText: { fontSize: 12, color: Colors.mutedText },
  barTrack: { height: 8, borderRadius: Radii.pill, backgroundColor: Colors.warmBackground, overflow: "hidden" },
  barFill: { height: 8, borderRadius: Radii.pill, backgroundColor: Colors.primaryBlue },
  errorText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
});
