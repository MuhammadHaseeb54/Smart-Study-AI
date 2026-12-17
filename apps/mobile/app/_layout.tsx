import { Stack, useRouter, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import React, { useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { Card, LoadingView, PillBadge, PrimaryButton } from "@/components/ui";
import { AuthProvider, useAuth } from "@/context/auth-context";
import { Colors, Spacing } from "@/theme/tokens";

function RootNavigator() {
  const { user, isRestoring, signOut } = useAuth();
  const segments = useSegments();
  const router = useRouter();

  useEffect(() => {
    if (isRestoring) return;
    if (user?.role === "admin") return;

    const inAuthGroup = segments[0] === "(auth)";
    const inOnboardingGroup = segments[0] === "(onboarding)";
    const inStudentArea =
      segments[0] === "(tabs)" ||
      segments[0] === "book" ||
      segments[0] === "timer" ||
      segments[0] === "progress" ||
      segments[0] === "notifications" ||
      segments[0] === "study-preferences" ||
      segments[0] === "practice-attempt" ||
      segments[0] === "practice-result" ||
      segments[0] === "past-paper-analysis" ||
      segments[0] === "fun-learning" ||
      segments[0] === "flashcards" ||
      segments[0] === "achievements" ||
      segments[0] === "leaderboard" ||
      segments[0] === "recommendations";

    if (!user) {
      if (!inAuthGroup) {
        router.replace("/(auth)/welcome");
      }
      return;
    }

    if (!user.onboarding_completed) {
      if (!inOnboardingGroup) {
        router.replace("/(onboarding)");
      }
      return;
    }

    if (!inStudentArea) {
      router.replace("/(tabs)/home");
    }
  }, [isRestoring, router, segments, user]);

  if (isRestoring) {
    return <LoadingView label="Restoring your SmartStudy AI session..." />;
  }

  // Strictly prevent admin accounts from entering the student mobile experience
  if (user?.role === "admin") {
    return (
      <View style={styles.adminBlock}>
        <Card style={{ width: "100%", gap: 12 }}>
          <PillBadge label="Administrator Account" tone="coral" />
          <Text style={styles.adminTitle}>Use the Web Admin Portal</Text>
          <Text style={styles.adminDesc}>
            You signed in as an administrator ({user.email}). The mobile app is dedicated to
            Class 8, 9, and 10 students. Please manage boards, classes, subjects, and students
            from the SmartStudy AI web admin dashboard.
          </Text>
          <PrimaryButton title="Sign Out" variant="coral" onPress={() => void signOut()} />
        </Card>
      </View>
    );
  }

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Screen name="index" />
      <Stack.Screen name="(auth)" />
      <Stack.Screen name="(onboarding)" />
      <Stack.Screen name="(tabs)" />
      <Stack.Screen name="book/[bookId]" />
      <Stack.Screen name="timer" />
      <Stack.Screen name="progress" />
      <Stack.Screen name="notifications" />
      <Stack.Screen name="study-preferences" />
      <Stack.Screen name="practice-attempt" />
      <Stack.Screen name="practice-result" />
      <Stack.Screen name="past-paper-analysis" />
      <Stack.Screen name="fun-learning" />
      <Stack.Screen name="flashcards" />
      <Stack.Screen name="achievements" />
      <Stack.Screen name="leaderboard" />
      <Stack.Screen name="recommendations" />
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <StatusBar style="dark" />
      <AuthProvider>
        <RootNavigator />
      </AuthProvider>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  adminBlock: {
    flex: 1,
    backgroundColor: Colors.warmBackground,
    padding: Spacing.lg,
    justifyContent: "center",
    alignItems: "center",
  },
  adminTitle: {
    fontSize: 22,
    fontWeight: "800",
    color: Colors.darkText,
  },
  adminDesc: {
    fontSize: 14,
    color: Colors.mutedText,
    lineHeight: 21,
  },
});
