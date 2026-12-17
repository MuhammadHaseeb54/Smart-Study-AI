import { Ionicons } from "@expo/vector-icons";
import type {
  BookmarkItem,
  LibraryResourceSummary,
  ResourceType,
  StudentLibraryOverview,
} from "@smartstudy/shared-types";
import { useFocusEffect, useLocalSearchParams, useRouter } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { MobileMascot } from "@/components/MobileMascot";
import { BannerAlert, Card, ErrorView, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { downloadAndOpenPdf, mobileContentApi } from "@/lib/content-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

type CategoryTab =
  | "book"
  | "learning_material"
  | "past_paper"
  | "model_paper"
  | "pairing_scheme"
  | "bookmarks";

const CATEGORY_TABS: Array<{ id: CategoryTab; label: string }> = [
  { id: "book", label: "Textbooks" },
  { id: "learning_material", label: "Notes" },
  { id: "past_paper", label: "Past Papers" },
  { id: "model_paper", label: "Model Papers" },
  { id: "pairing_scheme", label: "Pairing Schemes" },
  { id: "bookmarks", label: "Bookmarks" },
];

export default function LearnTabScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ category?: CategoryTab }>();

  const [overview, setOverview] = useState<StudentLibraryOverview | null>(null);
  const [category, setCategory] = useState<CategoryTab>(params.category ?? "book");
  const [search, setSearch] = useState("");
  const [selectedSubjectId, setSelectedSubjectId] = useState("");

  const [items, setItems] = useState<LibraryResourceSummary[]>([]);
  const [bookmarks, setBookmarks] = useState<BookmarkItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingList, setLoadingList] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [downloadProgress, setDownloadProgress] = useState<number>(0);

  useEffect(() => {
    if (params.category) {
      setCategory(params.category);
    }
  }, [params.category]);

  const loadOverview = useCallback(async () => {
    setError(null);
    try {
      const ov = await mobileContentApi.getLibraryOverview();
      setOverview(ov);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to connect to the Digital Library."));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadResources = useCallback(async () => {
    if (!overview) return;
    setLoadingList(true);
    setError(null);
    try {
      if (category === "bookmarks") {
        setBookmarks(await mobileContentApi.listBookmarks());
      } else {
        const resp = await mobileContentApi.searchLibrary({
          search: search.trim() || undefined,
          board_id: overview.board.id,
          class_id: overview.academic_class.id,
          subject_id: selectedSubjectId || undefined,
          resource_type: category as ResourceType,
          page: 1,
          page_size: 30,
        });
        setItems(resp.items);
      }
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load resources. Check your connection."));
    } finally {
      setLoadingList(false);
      setRefreshing(false);
    }
  }, [overview, category, search, selectedSubjectId]);

  useFocusEffect(
    useCallback(() => {
      void loadOverview();
    }, [loadOverview])
  );

  useEffect(() => {
    if (overview) {
      void loadResources();
    }
  }, [overview, loadResources]);

  const handleToggleBookmark = async (
    resourceType: ResourceType,
    resourceId: string,
    bookmarkId?: string | null
  ) => {
    try {
      if (bookmarkId) {
        await mobileContentApi.removeBookmark(bookmarkId);
      } else {
        await mobileContentApi.addBookmark(resourceType, resourceId);
      }
      await Promise.all([loadResources(), loadOverview()]);
    } catch (err) {
      setError(getMobileErrorMessage(err));
    }
  };

  const handleOpenPdf = async (resourceId: string, fileUrl: string, downloadAllowed: boolean) => {
    setError(null);
    setDownloadingId(resourceId);
    setDownloadProgress(0);
    try {
      await downloadAndOpenPdf({
        resourceId,
        fileUrl,
        downloadAllowed,
        onProgress: setDownloadProgress,
      });
    } catch (err) {
      setError(getMobileErrorMessage(err, "Could not open PDF document."));
    } finally {
      setDownloadingId(null);
    }
  };

  if (loading && !overview) {
    return <LoadingView label="Loading your Digital Library..." />;
  }

  if (error && !overview) {
    return <ErrorView message={error} onRetry={() => void loadOverview()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              void loadOverview().then(() => loadResources());
            }}
            tintColor={Colors.primaryBlue}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        {/* Library Header */}
        <View style={styles.headerBanner}>
          <View style={styles.pillRow}>
            <View style={styles.bannerPill}>
              <Text style={styles.bannerPillText}>{overview?.academic_class.name}</Text>
            </View>
            <View style={styles.bannerPill}>
              <Text style={styles.bannerPillText}>{overview?.board.name}</Text>
            </View>
          </View>
          <Text style={styles.bannerTitle}>Digital Learning Library</Text>
          <Text style={styles.bannerSub}>
            Textbooks, notes, past papers, model papers &amp; pairing schemes.
          </Text>

          <View style={styles.searchBar}>
            <Ionicons name="search-outline" size={18} color={Colors.mutedText} />
            <TextInput
              value={search}
              onChangeText={setSearch}
              placeholder="Search title or chapter..."
              placeholderTextColor={Colors.mutedText}
              style={styles.searchInput}
            />
          </View>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}

        {/* Category Tabs */}
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.horizontalRow}
        >
          {CATEGORY_TABS.map((tab) => {
            const active = category === tab.id;
            return (
              <Pressable
                key={tab.id}
                onPress={() => setCategory(tab.id)}
                style={[styles.categoryPill, active && styles.categoryPillActive]}
              >
                <Text style={[styles.categoryPillText, active && { color: Colors.white }]}>
                  {tab.label}
                  {tab.id === "bookmarks" && overview ? ` (${overview.bookmarks_count})` : ""}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>

        {/* Subject Filter Chips */}
        {overview && overview.subject_cards.length > 0 && category !== "bookmarks" ? (
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.horizontalRow}
          >
            <Pressable
              onPress={() => setSelectedSubjectId("")}
              style={[styles.subjectChip, !selectedSubjectId && styles.subjectChipActive]}
            >
              <Text
                style={[styles.subjectChipText, !selectedSubjectId && { color: Colors.white }]}
              >
                All Subjects
              </Text>
            </Pressable>
            {overview.subject_cards.map((sub) => {
              const active = selectedSubjectId === sub.subject_id;
              return (
                <Pressable
                  key={sub.subject_id}
                  onPress={() => setSelectedSubjectId(active ? "" : sub.subject_id)}
                  style={[styles.subjectChip, active && styles.subjectChipActive]}
                >
                  <Text style={[styles.subjectChipText, active && { color: Colors.white }]}>
                    {sub.subject_name}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>
        ) : null}

        {/* Resource Cards */}
        {loadingList ? (
          <View style={styles.listLoading}>
            <ActivityIndicator size="small" color={Colors.primaryBlue} />
            <Text style={styles.listLoadingText}>Loading resources...</Text>
          </View>
        ) : category === "bookmarks" ? (
          bookmarks.length === 0 ? (
            <Card style={styles.emptyCard}>
              <Ionicons name="bookmark-outline" size={32} color={Colors.mutedText} />
              <Text style={styles.emptyTitle}>No saved bookmarks yet</Text>
              <Text style={styles.emptyText}>
                Tap the bookmark icon on any textbook or paper to save it here.
              </Text>
            </Card>
          ) : (
            <View style={styles.cardList}>
              {bookmarks.map((bm) => (
                <Card key={bm.id} style={styles.resourceCard}>
                  <View style={styles.rowBetween}>
                    <PillBadge label={bm.subject_name} tone="blue" />
                    <Pressable
                      onPress={() =>
                        void handleToggleBookmark(bm.resource_type, bm.resource_id, bm.id)
                      }
                      accessibilityLabel="Remove bookmark"
                    >
                      <Ionicons name="bookmark" size={22} color={Colors.accentCoral} />
                    </Pressable>
                  </View>
                  <Text style={styles.resourceTitle}>{bm.title}</Text>
                  <Text style={styles.resourceSub}>{bm.subtitle}</Text>
                  <PrimaryButton
                    title={
                      bm.resource_type === "book"
                        ? "Open Textbook"
                        : downloadingId === bm.resource_id
                          ? `Downloading ${downloadProgress}%...`
                          : "Open PDF"
                    }
                    loading={downloadingId === bm.resource_id}
                    onPress={() => {
                      if (bm.resource_type === "book") {
                        router.push({ pathname: "/book/[bookId]", params: { bookId: bm.resource_id } });
                      } else {
                        void handleOpenPdf(bm.resource_id, bm.file_url, bm.download_allowed);
                      }
                    }}
                  />
                </Card>
              ))}
            </View>
          )
        ) : items.length === 0 ? (
          <Card style={styles.emptyCard}>
            <MobileMascot mood="encouraging" size="md" compact />
            <Text style={styles.emptyTitle}>
              No verified{" "}
              {overview?.subject_cards.find((s) => s.subject_id === selectedSubjectId)
                ?.subject_name
                ? `${overview.subject_cards.find((s) => s.subject_id === selectedSubjectId)?.subject_name} `
                : ""}
              resources available yet
            </Text>
            <Text style={styles.emptyText}>
              Try selecting another subject or category once resources are verified and published for{" "}
              {overview?.academic_class.name} ({overview?.board.name}).
            </Text>
          </Card>
        ) : (
          <View style={styles.cardList}>
            {items.map((item) => (
              <Card key={item.id} style={styles.resourceCard}>
                <View style={styles.rowBetween}>
                  <View style={styles.pillRow}>
                    <PillBadge label={item.subject_name} tone="blue" />
                    <PillBadge
                      label={item.language === "urdu" ? "Urdu" : "English"}
                      tone="cream"
                    />
                  </View>
                  <Pressable
                    onPress={() =>
                      void handleToggleBookmark(item.resource_type, item.id, item.bookmark_id)
                    }
                    accessibilityLabel={item.is_bookmarked ? "Remove bookmark" : "Bookmark"}
                  >
                    <Ionicons
                      name={item.is_bookmarked ? "bookmark" : "bookmark-outline"}
                      size={22}
                      color={item.is_bookmarked ? Colors.accentCoral : Colors.mutedText}
                    />
                  </Pressable>
                </View>

                <Text style={styles.resourceTitle}>{item.title}</Text>
                <Text style={styles.resourceSub}>{item.subtitle}</Text>

                <PrimaryButton
                  title={
                    item.resource_type === "book"
                      ? "Read Textbook & Chapters"
                      : downloadingId === item.id
                        ? `Downloading ${downloadProgress}%...`
                        : "Open PDF Document"
                  }
                  loading={downloadingId === item.id}
                  onPress={() => {
                    if (item.resource_type === "book") {
                      router.push({ pathname: "/book/[bookId]", params: { bookId: item.id } });
                    } else {
                      void handleOpenPdf(item.id, item.file_url, item.download_allowed);
                    }
                  }}
                />
              </Card>
            ))}
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, gap: Spacing.md, paddingBottom: 36 },
  headerBanner: {
    backgroundColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    padding: Spacing.lg,
    gap: 8,
  },
  pillRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  bannerPill: {
    backgroundColor: "rgba(255,255,255,0.18)",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: Radii.pill,
  },
  bannerPillText: { color: Colors.white, fontSize: 12, fontWeight: "700" },
  bannerTitle: { color: Colors.white, fontSize: 22, fontWeight: "800" },
  bannerSub: { color: "rgba(255,255,255,0.85)", fontSize: 13 },
  searchBar: {
    marginTop: 6,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    backgroundColor: Colors.white,
    borderRadius: Radii.md,
    paddingHorizontal: 12,
    height: 44,
  },
  searchInput: { flex: 1, fontSize: 14, color: Colors.darkText },
  horizontalRow: { gap: 8, paddingVertical: 2 },
  categoryPill: {
    paddingHorizontal: 14,
    paddingVertical: 9,
    borderRadius: Radii.pill,
    backgroundColor: Colors.white,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
  },
  categoryPillActive: {
    backgroundColor: Colors.primaryBlue,
    borderColor: Colors.primaryBlue,
  },
  categoryPillText: { fontSize: 13, fontWeight: "700", color: Colors.darkText },
  subjectChip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: Radii.sm,
    backgroundColor: Colors.white,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
  },
  subjectChipActive: {
    backgroundColor: Colors.learningGreen,
    borderColor: Colors.learningGreen,
  },
  subjectChipText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  listLoading: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 28,
  },
  listLoadingText: { fontSize: 14, color: Colors.mutedText, fontWeight: "600" },
  emptyCard: { alignItems: "center", padding: Spacing.xl, gap: 8 },
  emptyTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  emptyText: { fontSize: 13, color: Colors.mutedText, textAlign: "center", lineHeight: 19 },
  cardList: { gap: 12 },
  resourceCard: { gap: 10 },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  resourceTitle: { fontSize: 16, fontWeight: "800", color: Colors.darkText },
  resourceSub: { fontSize: 13, color: Colors.mutedText },
});
