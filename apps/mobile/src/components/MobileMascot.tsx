import { Ionicons } from "@expo/vector-icons";
import React from "react";
import { StyleSheet, Text, View } from "react-native";

import { Colors, Radii } from "@/theme/tokens";

export type MobileMascotMood = "waving" | "happy" | "thinking" | "cheering" | "encouraging";

interface MobileMascotProps {
  mood?: MobileMascotMood;
  size?: "sm" | "md" | "lg";
  speechBubble?: string;
  compact?: boolean;
}

const SCALE_MAP: Record<"sm" | "md" | "lg", number> = {
  sm: 0.72,
  md: 1,
  lg: 1.25,
};

/**
 * Zaki — SmartStudy AI's original Owl-Bot learning companion rendered natively in React Native.
 * Uses the official SmartStudy palette (#2547C7, #E65B45, #718875, #F3F0E8, #353535, #FFFFFF).
 */
export function MobileMascot({
  mood = "happy",
  size = "md",
  speechBubble,
  compact = false,
}: MobileMascotProps) {
  const s = SCALE_MAP[size];
  const outer = Math.round(64 * s);
  const bodyW = Math.round(44 * s);
  const bodyH = Math.round(38 * s);
  const visorW = Math.round(32 * s);
  const visorH = Math.round(20 * s);
  const eyeSize = Math.max(5, Math.round(7 * s));
  const pupilSize = Math.max(3, Math.round(3.5 * s));

  const mouthLabel =
    mood === "cheering" ? "◡" : mood === "thinking" ? "–" : mood === "encouraging" ? "‿" : "◡";

  return (
    <View style={styles.wrapper}>
      <View
        accessible
        accessibilityRole="image"
        accessibilityLabel={`Zaki study companion feeling ${mood}`}
        style={[
          styles.halo,
          {
            width: outer,
            height: outer,
            borderRadius: outer / 2,
          },
        ]}
      >
        {/* Antenna + graduation tassel */}
        <View
          style={[
            styles.antennaDot,
            {
              width: Math.max(6, Math.round(8 * s)),
              height: Math.max(6, Math.round(8 * s)),
              borderRadius: Math.round(4 * s),
              top: Math.round(4 * s),
            },
          ]}
        />

        {/* Owl-Bot body */}
        <View
          style={[
            styles.body,
            {
              width: bodyW,
              height: bodyH,
              borderRadius: Math.round(14 * s),
              marginTop: Math.round(6 * s),
            },
          ]}
        >
          {/* Coral waving wing */}
          <View
            style={[
              styles.wing,
              {
                width: Math.max(5, Math.round(7 * s)),
                height: Math.round(14 * s),
                right: -Math.round(4 * s),
                top: mood === "waving" || mood === "cheering" ? Math.round(6 * s) : Math.round(12 * s),
              },
            ]}
          />

          {/* Face visor */}
          <View
            style={[
              styles.visor,
              {
                width: visorW,
                height: visorH,
                borderRadius: Math.round(8 * s),
              },
            ]}
          >
            <View style={styles.eyesRow}>
              <View style={[styles.eye, { width: eyeSize, height: eyeSize, borderRadius: eyeSize / 2 }]}>
                <View
                  style={[
                    styles.pupil,
                    { width: pupilSize, height: pupilSize, borderRadius: pupilSize / 2 },
                  ]}
                />
              </View>
              <View style={[styles.eye, { width: eyeSize, height: eyeSize, borderRadius: eyeSize / 2 }]}>
                <View
                  style={[
                    styles.pupil,
                    { width: pupilSize, height: pupilSize, borderRadius: pupilSize / 2 },
                  ]}
                />
              </View>
            </View>
            <Text style={[styles.mouth, { fontSize: Math.max(8, Math.round(10 * s)) }]}>
              {mouthLabel}
            </Text>
          </View>

          {/* Learning-green chest badge */}
          <View
            style={[
              styles.badge,
              {
                width: Math.round(16 * s),
                height: Math.max(4, Math.round(5 * s)),
                borderRadius: 3,
              },
            ]}
          />
        </View>
      </View>

      {speechBubble && !compact ? (
        <View style={styles.bubble}>
          <Text style={styles.bubbleText}>
            <Text style={styles.bubbleName}>Zaki: </Text>
            {speechBubble}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

export interface MobileStudentLevelInfo {
  level: number;
  title: string;
  currentPoints: number;
  nextLevelPoints: number;
  progressPercent: number;
}

const LEVEL_TIERS = [
  { level: 1, title: "Curious Explorer", min: 0, max: 100 },
  { level: 2, title: "Rising Learner", min: 100, max: 250 },
  { level: 3, title: "Concept Achiever", min: 250, max: 500 },
  { level: 4, title: "Board Scholar", min: 500, max: 1000 },
  { level: 5, title: "Syllabus Champion", min: 1000, max: 2000 },
  { level: 6, title: "SmartStudy Master", min: 2000, max: 4000 },
];

export function getMobileStudentLevel(totalPoints: number): MobileStudentLevelInfo {
  const safePts = Math.max(0, totalPoints);
  const tier = LEVEL_TIERS.find((t) => safePts < t.max) ?? LEVEL_TIERS[LEVEL_TIERS.length - 1];
  const span = Math.max(1, tier.max - tier.min);
  const progressPercent = Math.min(100, Math.round(((safePts - tier.min) / span) * 100));
  return {
    level: tier.level,
    title: tier.title,
    currentPoints: safePts,
    nextLevelPoints: tier.max,
    progressPercent,
  };
}

export interface MobileSubjectTheme {
  icon: keyof typeof Ionicons.glyphMap;
  accentColor: string;
  softBg: string;
}

export function getMobileSubjectTheme(subjectName: string): MobileSubjectTheme {
  const name = subjectName.toLowerCase();
  if (name.includes("physics")) {
    return { icon: "planet-outline", accentColor: Colors.primaryBlue, softBg: Colors.primaryBlueSoft };
  }
  if (name.includes("chem")) {
    return { icon: "flask-outline", accentColor: Colors.accentCoral, softBg: Colors.accentCoralSoft };
  }
  if (name.includes("bio")) {
    return { icon: "leaf-outline", accentColor: Colors.learningGreenDark, softBg: Colors.learningGreenSoft };
  }
  if (name.includes("math")) {
    return { icon: "calculator-outline", accentColor: Colors.primaryBlue, softBg: Colors.primaryBlueSoft };
  }
  if (name.includes("computer")) {
    return { icon: "hardware-chip-outline", accentColor: Colors.accentCoral, softBg: Colors.accentCoralSoft };
  }
  if (name.includes("urdu") || name.includes("islam")) {
    return { icon: "book-outline", accentColor: Colors.learningGreenDark, softBg: Colors.learningGreenSoft };
  }
  return { icon: "library-outline", accentColor: Colors.primaryBlue, softBg: Colors.primaryBlueSoft };
}

const styles = StyleSheet.create({
  wrapper: { flexDirection: "row", alignItems: "center", gap: 10 },
  halo: {
    backgroundColor: Colors.warmBackground,
    borderWidth: 2,
    borderColor: Colors.white,
    alignItems: "center",
    justifyContent: "center",
    position: "relative",
  },
  antennaDot: {
    position: "absolute",
    backgroundColor: Colors.accentCoral,
    zIndex: 2,
  },
  body: {
    backgroundColor: Colors.primaryBlue,
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: 5,
    position: "relative",
  },
  wing: {
    position: "absolute",
    backgroundColor: Colors.accentCoral,
    borderRadius: 6,
  },
  visor: {
    backgroundColor: Colors.darkText,
    alignItems: "center",
    justifyContent: "center",
    paddingTop: 2,
  },
  eyesRow: { flexDirection: "row", gap: 6, alignItems: "center" },
  eye: {
    backgroundColor: Colors.white,
    alignItems: "center",
    justifyContent: "center",
  },
  pupil: { backgroundColor: Colors.primaryBlue },
  mouth: { color: Colors.white, fontWeight: "800", lineHeight: 11 },
  badge: { backgroundColor: Colors.learningGreen },
  bubble: {
    flex: 1,
    backgroundColor: "rgba(255,255,255,0.95)",
    borderRadius: Radii.md,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  bubbleText: { fontSize: 12, color: Colors.darkText, lineHeight: 17, fontWeight: "600" },
  bubbleName: { color: Colors.primaryBlue, fontWeight: "800" },
});
