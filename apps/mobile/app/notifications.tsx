import { Ionicons } from "@expo/vector-icons";
import type { StudentNotificationItem } from "@smartstudy/shared-types";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { BannerAlert, Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function MobileNotificationsScreen() {
  const router = useRouter();
  const [items, setItems] = useState<StudentNotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await mobilePlannerApi.listNotifications(false);
      setItems(list);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load reminders."));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadData();
    }, [loadData])
  );

  const handleMarkRead = async (id: string) => {
    setBusy(true);
    try {
      const updated = await mobilePlannerApi.markNotificationRead(id);
      setItems((prev) => prev.map((n) => (n.id === id ? updated : n)));
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to mark notification read."));
    } finally {
      setBusy(false);
    }
  };

  const handleMarkAll = async () => {
    setBusy(true);
    try {
      await mobilePlannerApi.markAllNotificationsRead();
      await loadData();
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to mark all notifications read."));
    } finally {
      setBusy(false);
    }
  };

  if (loading && items.length === 0) {
    return <LoadingView label="Loading reminders..." />;
  }

  const unreadCount = items.filter((i) => !i.read_at).length;

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        refreshControl={
          <RefreshControl
            refreshing={loading}
            onRefresh={() => void loadData()}
            tintColor={Colors.primaryBlue}
          />
        }
      >
        <View style={styles.topBar}>
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.darkText} />
          </Pressable>
          <Text style={styles.title}>Study Reminders</Text>
        </View>

        {error ? <BannerAlert message={error} type="error" /> : null}

        {unreadCount > 0 ? (
          <PrimaryButton
            title={`Mark All Read (${unreadCount})`}
            variant="outline"
            loading={busy}
            onPress={() => void handleMarkAll()}
          />
        ) : null}

        {items.length === 0 ? (
          <Card>
            <Text style={styles.muted}>You&apos;re all caught up — no reminders right now!</Text>
          </Card>
        ) : (
          items.map((item) => {
            const unread = !item.read_at;
            return (
              <Card
                key={item.id}
                style={{
                  gap: 6,
                  borderColor: unread ? Colors.primaryBlue : Colors.warmBorder,
                }}
              >
                <View style={styles.rowBetween}>
                  <PillBadge
                    label={item.notification_type.replace("_", " ")}
                    tone={unread ? "blue" : "cream"}
                  />
                  {unread ? (
                    <Pressable disabled={busy} onPress={() => void handleMarkRead(item.id)}>
                      <Text style={styles.linkText}>Mark Read</Text>
                    </Pressable>
                  ) : null}
                </View>
                <Text style={styles.boldText}>{item.title}</Text>
                <Text style={styles.muted}>{item.message}</Text>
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
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  boldText: { fontSize: 15, fontWeight: "700", color: Colors.darkText },
  muted: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  linkText: { fontSize: 12, fontWeight: "700", color: Colors.primaryBlue },
});
