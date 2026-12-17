import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { BannerAlert, Card, PillBadge, PrimaryButton } from "@/components/ui";
import { useAuth } from "@/context/auth-context";
import { Colors, Radii, Spacing } from "@/theme/tokens";

export default function WelcomeScreen() {
  const router = useRouter();
  const { sessionNotice, clearSessionNotice } = useAuth();

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.container}
        showsVerticalScrollIndicator={false}
      >
        {sessionNotice ? (
          <BannerAlert message={sessionNotice} type="info" />
        ) : null}

        <View style={styles.brandRow}>
          <View style={styles.logoMark}>
            <Ionicons name="book" size={26} color={Colors.white} />
          </View>
          <View>
            <Text style={styles.brandTitle}>
              SmartStudy <Text style={{ color: Colors.primaryBlue }}>AI</Text>
            </Text>
            <Text style={styles.brandSub}>Punjab Class 8 • 9 • 10</Text>
          </View>
        </View>

        <View style={styles.heroBlock}>
          <PillBadge label="Learn Smarter. Prepare Better. Achieve More." tone="coral" />
          <Text style={styles.heading}>
            Your complete learning companion for Punjab Board exams.
          </Text>
          <Text style={styles.subtitle}>
            Configure your class, Punjab BISE board, medium, subjects, and study goals in minutes.
            Prepare with clarity in English, Urdu, and Roman Urdu.
          </Text>
        </View>

        <Card style={styles.highlightCard}>
          <View style={styles.featureRow}>
            <View style={[styles.iconBox, { backgroundColor: Colors.primaryBlueSoft }]}>
              <Ionicons name="school-outline" size={20} color={Colors.primaryBlue} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.featureTitle}>All 9 Punjab BISE Boards</Text>
              <Text style={styles.featureDesc}>
                BISE Lahore, Gujranwala, Rawalpindi, Faisalabad, Multan &amp; more.
              </Text>
            </View>
          </View>

          <View style={styles.featureRow}>
            <View style={[styles.iconBox, { backgroundColor: Colors.learningGreenSoft }]}>
              <Ionicons name="language-outline" size={20} color={Colors.learningGreenDark} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.featureTitle}>English, Urdu &amp; Roman Urdu</Text>
              <Text style={styles.urduLine}>
                آسان اردو اور رومن اردو میں سیکھنے کی سہولت
              </Text>
            </View>
          </View>

          <View style={styles.featureRow}>
            <View style={[styles.iconBox, { backgroundColor: Colors.accentCoralSoft }]}>
              <Ionicons name="shield-checkmark-outline" size={20} color={Colors.accentCoral} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.featureTitle}>Synced Across Web &amp; Mobile</Text>
              <Text style={styles.featureDesc}>
                Your class, subjects, and daily study goals stay saved securely.
              </Text>
            </View>
          </View>
        </Card>

        <View style={styles.actions}>
          <PrimaryButton
            title="Create Free Student Account"
            variant="primary"
            onPress={() => {
              clearSessionNotice();
              router.push("/(auth)/register");
            }}
          />
          <PrimaryButton
            title="I Already Have an Account — Log In"
            variant="outline"
            onPress={() => {
              clearSessionNotice();
              router.push("/(auth)/login");
            }}
          />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: Colors.warmBackground,
  },
  container: {
    padding: Spacing.lg,
    paddingBottom: Spacing.xl * 1.5,
    gap: Spacing.lg,
  },
  brandRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    marginTop: Spacing.sm,
  },
  logoMark: {
    width: 48,
    height: 48,
    borderRadius: 14,
    backgroundColor: Colors.primaryBlue,
    alignItems: "center",
    justifyContent: "center",
  },
  brandTitle: {
    fontSize: 22,
    fontWeight: "800",
    color: Colors.darkText,
  },
  brandSub: {
    fontSize: 12,
    fontWeight: "700",
    color: Colors.mutedText,
  },
  heroBlock: {
    gap: 12,
  },
  heading: {
    fontSize: 28,
    fontWeight: "800",
    color: Colors.darkText,
    lineHeight: 35,
  },
  subtitle: {
    fontSize: 15,
    color: Colors.mutedText,
    lineHeight: 23,
  },
  highlightCard: {
    gap: 16,
  },
  featureRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
  },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: Radii.sm,
    alignItems: "center",
    justifyContent: "center",
  },
  featureTitle: {
    fontSize: 15,
    fontWeight: "700",
    color: Colors.darkText,
  },
  featureDesc: {
    fontSize: 13,
    color: Colors.mutedText,
    marginTop: 2,
    lineHeight: 19,
  },
  urduLine: {
    fontSize: 14,
    color: Colors.learningGreenDark,
    marginTop: 4,
    textAlign: "right",
    writingDirection: "rtl",
    lineHeight: 24,
  },
  actions: {
    gap: 12,
    marginTop: Spacing.xs,
  },
});
