import type {
  FlashcardDeckSummary,
  FlashcardItem,
  FlashcardProgressSummary,
  FlashcardRating,
} from "@smartstudy/shared-types";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobileGamificationApi } from "@/lib/gamification-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileFlashcardsScreen() {
  const router = useRouter();
  const [decks, setDecks] = useState<FlashcardDeckSummary[]>([]);
  const [progress, setProgress] = useState<FlashcardProgressSummary | null>(null);
  const [cards, setCards] = useState<FlashcardItem[]>([]);
  const [idx, setIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, p] = await Promise.all([
        mobileGamificationApi.listFlashcardDecks(),
        mobileGamificationApi.getFlashcardProgress(),
      ]);
      setDecks(d);
      setProgress(p);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load flashcards."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const openDeck = async (deckId: string) => {
    setError(null);
    setStatusMsg(null);
    try {
      const detail = await mobileGamificationApi.getFlashcardDeck(deckId);
      setCards(detail.cards);
      setIdx(0);
      setFlipped(false);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to open deck."));
    }
  };

  const openDue = async () => {
    setError(null);
    setStatusMsg(null);
    try {
      const due = await mobileGamificationApi.listDueFlashcards();
      if (due.length === 0) {
        setStatusMsg("All caught up! No due flashcards right now.");
        return;
      }
      setCards(due);
      setIdx(0);
      setFlipped(false);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load due flashcards."));
    }
  };

  const rateCurrent = async (rating: FlashcardRating) => {
    const card = cards[idx];
    if (!card) return;
    setBusy(true);
    try {
      const res = await mobileGamificationApi.reviewFlashcard(card.id, rating);
      setStatusMsg(
        `Marked "${rating}"${res.points_awarded > 0 ? ` (+${res.points_awarded} pts)` : ""}`
      );
      setFlipped(false);
      if (idx < cards.length - 1) {
        setIdx((i) => i + 1);
      } else {
        setCards([]);
        await loadData();
      }
    } catch (err) {
      setError(getMobileErrorMessage(err, "Failed to save review."));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return <LoadingView label="Loading Flashcards..." />;
  }

  const activeCard = cards[idx];

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} style={{ padding: 6 }}>
          <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
        </Pressable>
        <Text style={styles.topTitle}>Interactive Flashcards</Text>
      </View>

      <ScrollView contentContainerStyle={styles.container}>
        {error ? (
          <Card style={styles.errCard}>
            <Text style={styles.errText}>{error}</Text>
          </Card>
        ) : null}
        {statusMsg ? (
          <Card style={{ backgroundColor: "#EBF0EC" }}>
            <Text style={{ fontSize: 12, fontWeight: "700", color: Colors.learningGreenDark }}>
              {statusMsg}
            </Text>
          </Card>
        ) : null}

        {progress ? (
          <View style={styles.kpiRow}>
            <Card style={styles.kpiCard}>
              <Text style={[styles.kpiVal, { color: Colors.accentCoral }]}>{progress.due_now}</Text>
              <Text style={styles.kpiLbl}>Due Now</Text>
            </Card>
            <Card style={styles.kpiCard}>
              <Text style={[styles.kpiVal, { color: Colors.learningGreenDark }]}>
                {progress.mastered_count}
              </Text>
              <Text style={styles.kpiLbl}>Mastered</Text>
            </Card>
            <Card style={styles.kpiCard}>
              <Text style={styles.kpiVal}>{progress.total_reviews}</Text>
              <Text style={styles.kpiLbl}>Reviews</Text>
            </Card>
          </View>
        ) : null}

        {activeCard ? (
          <Card style={{ gap: 14 }}>
            <View style={styles.rowBetween}>
              <PillBadge label={`Card ${idx + 1} / ${cards.length}`} tone="blue" />
              <Pressable
                onPress={() => {
                  void mobileGamificationApi
                    .toggleFavorite(activeCard.id, !activeCard.is_favorite)
                    .then((updated) =>
                      setCards((prev) => prev.map((c) => (c.id === activeCard.id ? updated : c)))
                    );
                }}
              >
                <Ionicons
                  name={activeCard.is_favorite ? "star" : "star-outline"}
                  size={22}
                  color={activeCard.is_favorite ? "#D97706" : Colors.mutedText}
                />
              </Pressable>
            </View>

            <Pressable onPress={() => setFlipped((p) => !p)} style={styles.flipBox}>
              <Text style={styles.flipHint}>
                {flipped ? "BACK — ANSWER" : "FRONT — TAP TO FLIP"}
              </Text>
              <Text style={styles.flipText}>
                {flipped ? activeCard.answer : activeCard.question}
              </Text>
              {flipped && activeCard.explanation ? (
                <Text style={styles.meta}>{activeCard.explanation}</Text>
              ) : null}
            </Pressable>

            <View style={styles.rateRow}>
              {(
                [
                  ["again", "Again"],
                  ["difficult", "Difficult"],
                  ["good", "Good"],
                  ["easy", "Easy"],
                ] as Array<[FlashcardRating, string]>
              ).map(([r, label]) => (
                <Pressable
                  key={r}
                  disabled={busy}
                  onPress={() => void rateCurrent(r)}
                  style={styles.rateBtn}
                >
                  <Text style={styles.rateText}>{label}</Text>
                </Pressable>
              ))}
            </View>
          </Card>
        ) : (
          <>
            <PrimaryButton title="Review Due Flashcards" onPress={() => void openDue()} />
            <Text style={styles.sectionTitle}>Flashcard Decks</Text>
            {decks.length === 0 ? (
              <Card>
                <Text style={styles.meta}>No flashcard decks available for your subjects yet.</Text>
              </Card>
            ) : (
              decks.map((d) => (
                <Card key={d.id} style={styles.deckRow}>
                  <View style={{ flex: 1, gap: 3 }}>
                    <Text style={styles.deckTitle}>{d.title}</Text>
                    <Text style={styles.meta}>
                      {d.subject_name} • {d.total_cards} cards • {d.due_cards} due
                    </Text>
                  </View>
                  <Pressable onPress={() => void openDeck(d.id)} style={styles.studyBtn}>
                    <Text style={styles.studyBtnText}>Study</Text>
                  </Pressable>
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
  errCard: { borderColor: Colors.accentCoral, backgroundColor: "#FFF5F2" },
  errText: { fontSize: 13, color: Colors.accentCoral, fontWeight: "600" },
  kpiRow: { flexDirection: "row", gap: 10 },
  kpiCard: { flex: 1, alignItems: "center", paddingVertical: 12, gap: 2 },
  kpiVal: { fontSize: 20, fontWeight: "800", color: Colors.darkText },
  kpiLbl: { fontSize: 11, fontWeight: "700", color: Colors.mutedText },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  flipBox: {
    borderWidth: 1.5,
    borderStyle: "dashed",
    borderColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    padding: 24,
    alignItems: "center",
    gap: 10,
    backgroundColor: "#F9F8F4",
  },
  flipHint: { fontSize: 11, fontWeight: "800", color: Colors.mutedText },
  flipText: { fontSize: 18, fontWeight: "800", color: Colors.darkText, textAlign: "center" },
  meta: { fontSize: 12, color: Colors.mutedText, textAlign: "center" },
  rateRow: { flexDirection: "row", gap: 8 },
  rateBtn: {
    flex: 1,
    borderRadius: Radii.md,
    borderWidth: 1,
    borderColor: Colors.primaryBlue,
    paddingVertical: 10,
    alignItems: "center",
    backgroundColor: Colors.primaryBlueSoft,
  },
  rateText: { fontSize: 12, fontWeight: "800", color: Colors.primaryBlue },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  deckRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  deckTitle: { fontSize: 14, fontWeight: "800", color: Colors.darkText },
  studyBtn: {
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: Radii.md,
  },
  studyBtnText: { color: Colors.white, fontSize: 12, fontWeight: "800" },
});
