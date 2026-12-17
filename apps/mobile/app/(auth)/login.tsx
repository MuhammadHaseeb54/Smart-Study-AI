import { Ionicons } from "@expo/vector-icons";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "expo-router";
import React, { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { z } from "zod";

import { BannerAlert, Card, PrimaryButton, TextField } from "@/components/ui";
import { useAuth } from "@/context/auth-context";
import { getMobileErrorMessage } from "@/lib/api-client";
import { Colors, Spacing } from "@/theme/tokens";

const loginSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password."),
});

type FormValues = z.infer<typeof loginSchema>;

export default function LoginScreen() {
  const router = useRouter();
  const { signIn, sessionNotice } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      const user = await signIn({
        email: values.email,
        password: values.password,
        remember_me: true,
      });
      if (user.role === "student") {
        router.replace(user.onboarding_completed ? "/(tabs)/home" : "/(onboarding)");
      }
    } catch (error) {
      setServerError(getMobileErrorMessage(error, "Invalid email or password."));
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        <ScrollView
          contentContainerStyle={styles.container}
          keyboardShouldPersistTaps="handled"
        >
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.primaryBlue} />
            <Text style={styles.backText}>Back</Text>
          </Pressable>

          <Text style={styles.title}>Welcome Back</Text>
          <Text style={styles.subtitle}>
            Sign in to continue your Punjab Board learning journey.
          </Text>

          <Card>
            {sessionNotice ? <BannerAlert message={sessionNotice} type="info" /> : null}
            {serverError ? <BannerAlert message={serverError} type="error" /> : null}

            <Controller
              control={control}
              name="email"
              render={({ field: { onChange, onBlur, value } }) => (
                <TextField
                  label="Email Address"
                  placeholder="student@example.com"
                  keyboardType="email-address"
                  autoCapitalize="none"
                  autoCorrect={false}
                  value={value}
                  onBlur={onBlur}
                  onChangeText={onChange}
                  error={errors.email?.message}
                />
              )}
            />

            <Controller
              control={control}
              name="password"
              render={({ field: { onChange, onBlur, value } }) => (
                <TextField
                  label="Password"
                  placeholder="Enter your password"
                  secureTextEntry={!showPassword}
                  value={value}
                  onBlur={onBlur}
                  onChangeText={onChange}
                  error={errors.password?.message}
                  rightElement={
                    <Pressable
                      onPress={() => setShowPassword((prev) => !prev)}
                      accessibilityLabel="Toggle password visibility"
                    >
                      <Ionicons
                        name={showPassword ? "eye-off-outline" : "eye-outline"}
                        size={20}
                        color={Colors.mutedText}
                      />
                    </Pressable>
                  }
                />
              )}
            />

            <Pressable
              onPress={() => router.push("/(auth)/forgot-password")}
              style={styles.forgotLinkWrap}
            >
              <Text style={styles.forgotLink}>Forgot Password?</Text>
            </Pressable>

            <PrimaryButton
              title="Log In"
              onPress={handleSubmit(onSubmit)}
              loading={isSubmitting}
            />
          </Card>

          <View style={styles.footerRow}>
            <Text style={styles.footerText}>New to SmartStudy AI? </Text>
            <Pressable onPress={() => router.replace("/(auth)/register")}>
              <Text style={styles.footerLink}>Register Free</Text>
            </Pressable>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg, paddingBottom: 40 },
  backBtn: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: Spacing.md },
  backText: { fontSize: 15, fontWeight: "700", color: Colors.primaryBlue },
  title: { fontSize: 26, fontWeight: "800", color: Colors.darkText },
  subtitle: {
    fontSize: 14,
    color: Colors.mutedText,
    marginTop: 6,
    marginBottom: Spacing.lg,
    lineHeight: 20,
  },
  forgotLinkWrap: { alignSelf: "flex-end", marginBottom: Spacing.md },
  forgotLink: { fontSize: 13, fontWeight: "700", color: Colors.primaryBlue },
  footerRow: { flexDirection: "row", justifyContent: "center", marginTop: Spacing.lg },
  footerText: { fontSize: 14, color: Colors.mutedText },
  footerLink: { fontSize: 14, fontWeight: "700", color: Colors.primaryBlue },
});
