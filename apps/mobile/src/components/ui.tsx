import { Ionicons } from "@expo/vector-icons";
import React from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  type TextInputProps,
  View,
  type ViewStyle,
} from "react-native";

import { Colors, Radii, Spacing } from "@/theme/tokens";

interface ButtonProps {
  title: string;
  onPress: () => void;
  variant?: "primary" | "coral" | "green" | "outline" | "ghost";
  disabled?: boolean;
  loading?: boolean;
  style?: ViewStyle;
}

export function PrimaryButton({
  title,
  onPress,
  variant = "primary",
  disabled = false,
  loading = false,
  style,
}: ButtonProps) {
  const bgMap = {
    primary: Colors.primaryBlue,
    coral: Colors.accentCoral,
    green: Colors.learningGreen,
    outline: Colors.white,
    ghost: "transparent",
  };

  const textMap = {
    primary: Colors.white,
    coral: Colors.white,
    green: Colors.white,
    outline: Colors.primaryBlue,
    ghost: Colors.primaryBlue,
  };

  return (
    <Pressable
      onPress={onPress}
      disabled={disabled || loading}
      accessibilityRole="button"
      style={({ pressed }) => [
        styles.button,
        {
          backgroundColor: bgMap[variant],
          borderWidth: variant === "outline" ? 1.5 : 0,
          borderColor: variant === "outline" ? Colors.primaryBlue : "transparent",
          opacity: disabled || loading ? 0.55 : pressed ? 0.9 : 1,
        },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={textMap[variant]} size="small" />
      ) : (
        <Text style={[styles.buttonText, { color: textMap[variant] }]}>{title}</Text>
      )}
    </Pressable>
  );
}

export function Card({
  children,
  style,
}: {
  children: React.ReactNode;
  style?: ViewStyle;
}) {
  return <View style={[styles.card, style]}>{children}</View>;
}

interface TextFieldProps extends TextInputProps {
  label: string;
  error?: string;
  rightElement?: React.ReactNode;
}

export function TextField({ label, error, rightElement, style, ...props }: TextFieldProps) {
  return (
    <View style={styles.fieldGroup}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <View style={[styles.inputWrapper, error ? styles.inputWrapperError : null]}>
        <TextInput
          placeholderTextColor={Colors.mutedText}
          style={[styles.input, style]}
          {...props}
        />
        {rightElement}
      </View>
      {error ? <Text style={styles.fieldError}>{error}</Text> : null}
    </View>
  );
}

export function PillBadge({
  label,
  tone = "blue",
}: {
  label: string;
  tone?: "blue" | "coral" | "green" | "cream";
}) {
  const tones = {
    blue: { bg: Colors.primaryBlueSoft, text: Colors.primaryBlue },
    coral: { bg: Colors.accentCoralSoft, text: Colors.accentCoral },
    green: { bg: Colors.learningGreenSoft, text: Colors.learningGreenDark },
    cream: { bg: Colors.warmBackground, text: Colors.mutedText },
  };
  return (
    <View style={[styles.badge, { backgroundColor: tones[tone].bg }]}>
      <Text style={[styles.badgeText, { color: tones[tone].text }]}>{label}</Text>
    </View>
  );
}

export function BannerAlert({
  message,
  type = "error",
}: {
  message: string;
  type?: "error" | "success" | "info";
}) {
  const palette = {
    error: { bg: Colors.errorBg, border: Colors.errorBorder, text: Colors.errorText },
    success: {
      bg: Colors.learningGreenSoft,
      border: Colors.learningGreen,
      text: Colors.learningGreenDark,
    },
    info: { bg: Colors.primaryBlueSoft, border: Colors.primaryBlue, text: Colors.primaryBlue },
  }[type];

  return (
    <View style={[styles.alert, { backgroundColor: palette.bg, borderColor: palette.border }]}>
      <Text style={[styles.alertText, { color: palette.text }]}>{message}</Text>
    </View>
  );
}

export function LoadingView({ label = "Loading..." }: { label?: string }) {
  return (
    <View style={styles.centered}>
      <ActivityIndicator size="large" color={Colors.primaryBlue} />
      <Text style={styles.centeredText}>{label}</Text>
    </View>
  );
}

export function ErrorView({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <View style={styles.centered}>
      <Ionicons name="alert-circle-outline" size={44} color={Colors.accentCoral} />
      <Text style={styles.errorTitle}>Unable to load data</Text>
      <Text style={styles.centeredText}>{message}</Text>
      {onRetry ? (
        <PrimaryButton title="Try Again" onPress={onRetry} style={{ marginTop: 12, minWidth: 160 }} />
      ) : null}
    </View>
  );
}

export function ComingSoonView({
  title,
  description,
  iconName,
  urduNote,
}: {
  title: string;
  description: string;
  iconName: keyof typeof Ionicons.glyphMap;
  urduNote?: string;
}) {
  return (
    <View style={styles.comingSoonWrap}>
      <Card style={styles.comingSoonCard}>
        <View style={styles.comingSoonIcon}>
          <Ionicons name={iconName} size={34} color={Colors.primaryBlue} />
        </View>
        <PillBadge label="Coming Soon" tone="coral" />
        <Text style={styles.comingSoonTitle}>{title}</Text>
        <Text style={styles.comingSoonDesc}>{description}</Text>
        {urduNote ? (
          <View style={styles.urduBox}>
            <Text style={styles.urduText}>{urduNote}</Text>
          </View>
        ) : null}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  button: {
    height: 50,
    borderRadius: Radii.md,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: Spacing.lg,
  },
  buttonText: {
    fontSize: 15,
    fontWeight: "700",
  },
  card: {
    backgroundColor: Colors.white,
    borderRadius: Radii.lg,
    padding: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    shadowColor: "#1D2433",
    shadowOpacity: 0.06,
    shadowOffset: { width: 0, height: 4 },
    shadowRadius: 12,
    elevation: 2,
  },
  fieldGroup: {
    marginBottom: Spacing.md,
  },
  fieldLabel: {
    fontSize: 14,
    fontWeight: "700",
    color: Colors.darkText,
    marginBottom: 6,
  },
  inputWrapper: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: Colors.white,
    borderWidth: 1.5,
    borderColor: Colors.warmBorder,
    borderRadius: Radii.md,
    paddingHorizontal: 14,
  },
  inputWrapperError: {
    borderColor: Colors.errorText,
  },
  input: {
    flex: 1,
    height: 48,
    fontSize: 15,
    color: Colors.darkText,
  },
  fieldError: {
    marginTop: 5,
    fontSize: 12,
    fontWeight: "600",
    color: Colors.errorText,
  },
  badge: {
    alignSelf: "flex-start",
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: Radii.pill,
  },
  badgeText: {
    fontSize: 12,
    fontWeight: "700",
  },
  alert: {
    borderRadius: Radii.md,
    borderWidth: 1,
    padding: 12,
    marginBottom: Spacing.md,
  },
  alertText: {
    fontSize: 13,
    fontWeight: "600",
    lineHeight: 19,
  },
  centered: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: Spacing.xl,
    backgroundColor: Colors.warmBackground,
  },
  centeredText: {
    marginTop: 10,
    fontSize: 14,
    color: Colors.mutedText,
    textAlign: "center",
    lineHeight: 20,
  },
  errorTitle: {
    marginTop: 10,
    fontSize: 18,
    fontWeight: "800",
    color: Colors.darkText,
  },
  comingSoonWrap: {
    flex: 1,
    backgroundColor: Colors.warmBackground,
    padding: Spacing.lg,
    justifyContent: "center",
  },
  comingSoonCard: {
    alignItems: "center",
    padding: Spacing.xl,
    gap: 12,
  },
  comingSoonIcon: {
    width: 68,
    height: 68,
    borderRadius: 20,
    backgroundColor: Colors.primaryBlueSoft,
    alignItems: "center",
    justifyContent: "center",
  },
  comingSoonTitle: {
    fontSize: 22,
    fontWeight: "800",
    color: Colors.darkText,
    textAlign: "center",
  },
  comingSoonDesc: {
    fontSize: 14,
    color: Colors.mutedText,
    textAlign: "center",
    lineHeight: 21,
  },
  urduBox: {
    marginTop: 8,
    width: "100%",
    backgroundColor: Colors.learningGreenSoft,
    borderRadius: Radii.md,
    padding: 12,
  },
  urduText: {
    fontSize: 15,
    color: Colors.darkText,
    textAlign: "right",
    writingDirection: "rtl",
    lineHeight: 26,
  },
});
