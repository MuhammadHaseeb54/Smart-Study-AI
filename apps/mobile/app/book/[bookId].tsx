import { Ionicons } from "@expo/vector-icons";
import type { BookItem, ChapterItem, LearningMaterialItem } from "@smartstudy/shared-types";
import { useLocalSearchParams, useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  BannerAlert,
  Card,
  ErrorView,
  LoadingView,
  PillBadge,
  PrimaryButton,
} from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import {
  downloadAndOpenPdf,
  isPdfDownloadedLocally,
  mobileContentApi,
} from "@/lib/content-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileBookDetailScreen() {
  const router = useRouter();
  const { bookId } = useLocalSearchParams<{ bookId: string }>();

  const [book, setBook] = useState<BookItem | null>(null);
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [materials, setMaterials] = useState<LearningMaterialItem[]>([]);
  const [downloadedLocally, setDownloadedLocally] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);

  const loadBook = useCallback(async () => {
    if (!bookId) return;
    setLoading(true);
    setError(null);
    try {
      const [bookData, chapterList, matResp] = await Promise.all([
        mobileContentApi.getBook(bookId),
        mobileContentApi.getBookChapters(bookId),
        mobileContentApi.listMaterials({ book_id: bookId }),
      ]);
      setBook(bookData);
      setChapters(chapterList);
      setMaterials(matResp.items);
      setDownloadedLocally(await isPdfDownloadedLocally(bookData.id));
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to open this textbook."));
    } finally {
      setLoading(false);
    }
  }, [bookId]);

  useEffect(() => {
    void loadBook();
  }, [loadBook]);

  const handleBookmark = async () => {
    if (!book) return;
    try {
      if (book.is_bookmarked && book.bookmark_id) {
        await mobileContentApi.removeBookmark(book.bookmark_id);
        setBook({ ...book, is_bookmarked: false, bookmark_id: null });
      } else {
        const bm = await mobileContentApi.addBookmark("book", book.id);
        setBook({ ...book, is_bookmarked: true, bookmark_id: bm.id });
      }
    } catch (err) {
      setError(getMobileErrorMessage(err));
    }
  };

  const handleOpenBookPdf = async () => {
    if (!book) return;
    setError(null);
    setBusyId(book.id);
    setProgress(0);
    try {
      const res = await downloadAndOpenPdf({
        resourceId: book.id,
        fileUrl: book.file_url,
        downloadAllowed: book.download_allowed,
        onProgress: setProgress,
      });
      if (res.downloaded) setDownloadedLocally(true);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Failed to open textbook PDF."));
    } finally {
      setBusyId(null);
    }
  };

  if (loading) {
    return <LoadingView label="Loading textbook details..." />;
  }

  if (!book) {
    return <ErrorView message={error ?? "Textbook not found."} onRetry={() => void loadBook()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
        <View style={styles.topNav}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.primaryBlue} />
            <Text style={styles.backText}>Library</Text>
          </Pressable>
          <Pressable onPress={() => void handleBookmark()} accessibilityLabel="Bookmark textbook">
            <Ionicons
              name={book.is_bookmarked ? "bookmark" : "bookmark-outline"}
              size={24}
              color={book.is_bookmarked ? Colors.accentCoral : Colors.primaryBlue}
            />
          </Pressable>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}

        <Card style={{ gap: 10 }}>
          <View style={styles.pillRow}>
            <PillBadge label={book.board_name} tone="blue" />
            <PillBadge label={book.class_name} tone="green" />
            <PillBadge label={book.subject_name} tone="coral" />
          </View>
          <Text style={styles.title}>{book.title}</Text>
          {book.description ? <Text style={styles.desc}>{book.description}</Text> : null}
          <Text style={styles.meta}>
            {book.total_pages ? `${book.total_pages} pages • ` : ""}
            {book.language === "urdu" ? "Urdu" : "English"}
            {book.session_name ? ` • Session ${book.session_name}` : ""}
          </Text>

          {downloadedLocally ? (
            <PillBadge label="Saved on device cache" tone="green" />
          ) : null}

          <PrimaryButton
            title={
              busyId === book.id
                ? `Downloading PDF (${progress}%)...`
                : downloadedLocally
                  ? "Open Cached Textbook PDF"
                  : "Read / Open Textbook PDF"
            }
            loading={busyId === book.id}
            onPress={() => void handleOpenBookPdf()}
          />
        </Card>

        {/* Chapters */}
        <Card style={{ gap: 10 }}>
          <Text style={styles.sectionTitle}>Chapters ({chapters.length})</Text>
          {chapters.length === 0 ? (
            <Text style={styles.desc}>No chapters indexed yet.</Text>
          ) : (
            chapters.map((ch) => (
              <View key={ch.id} style={styles.chapterRow}>
                <View style={styles.chapterNumBadge}>
                  <Text style={styles.chapterNumText}>{ch.chapter_number}</Text>
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.chapterTitle}>{ch.title}</Text>
                  <Text style={styles.chapterMeta}>
                    {ch.start_page
                      ? `Pages ${ch.start_page}${ch.end_page ? `–${ch.end_page}` : ""}`
                      : "Full chapter"}
                  </Text>
                </View>
              </View>
            ))
          )}
        </Card>

        {/* Chapter Notes */}
        {materials.length > 0 ? (
          <Card style={{ gap: 10 }}>
            <Text style={styles.sectionTitle}>Chapter Notes ({materials.length})</Text>
            {materials.map((mat) => (
              <View key={mat.id} style={styles.noteRow}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.chapterTitle}>{mat.title}</Text>
                  <Text style={styles.chapterMeta}>
                    {mat.chapter_number ? `Chapter ${mat.chapter_number} • ` : ""}
                    {mat.material_type.replace(/_/g, " ")}
                  </Text>
                </View>
                <PrimaryButton
                  title={busyId === mat.id ? `${progress}%` : "Open"}
                  variant="outline"
                  loading={busyId === mat.id}
                  onPress={async () => {
                    setBusyId(mat.id);
                    setProgress(0);
                    try {
                      await downloadAndOpenPdf({
                        resourceId: mat.id,
                        fileUrl: mat.file_url,
                        downloadAllowed: mat.download_allowed,
                        onProgress: setProgress,
                      });
                    } catch (err) {
                      setError(getMobileErrorMessage(err));
                    } finally {
                      setBusyId(null);
                    }
                  }}
                  style={{ height: 38, paddingHorizontal: 14 }}
                />
              </View>
            ))}
          </Card>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 36 },
  topNav: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  backBtn: { flexDirection: "row", alignItems: "center", gap: 6 },
  backText: { fontSize: 15, fontWeight: "700", color: Colors.primaryBlue },
  pillRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  title: { fontSize: 22, fontWeight: "800", color: Colors.darkText },
  desc: { fontSize: 14, color: Colors.mutedText, lineHeight: 20 },
  meta: { fontSize: 12, fontWeight: "700", color: Colors.mutedText },
  sectionTitle: { fontSize: 17, fontWeight: "800", color: Colors.darkText },
  chapterRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: Colors.warmBorder,
  },
  chapterNumBadge: {
    minWidth: 34,
    height: 34,
    borderRadius: Radii.sm,
    backgroundColor: Colors.primaryBlueSoft,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 6,
  },
  chapterNumText: { fontSize: 13, fontWeight: "800", color: Colors.primaryBlue },
  chapterTitle: { fontSize: 15, fontWeight: "700", color: Colors.darkText },
  chapterMeta: { fontSize: 12, color: Colors.mutedText, marginTop: 2 },
  noteRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: Colors.warmBorder,
  },
});
