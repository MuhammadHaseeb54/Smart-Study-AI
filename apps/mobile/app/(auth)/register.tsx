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

const registerSchema = z
  .object({
    full_name: z.string().trim().min(2, "Enter your full name (at least 2 characters)."),
    email: z.string().trim().email("Enter a valid email address."),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .regex(/[A-Z]/, "Include at least one uppercase letter.")
      .regex(/[a-z]/, "Include at least one lowercase letter.")
      .regex(/\d/, "Include at least one number."),
    confirm_password: z.string().min(1, "Confirm your password."),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

type FormValues = z.infer<typeof registerSchema>;

export default function RegisterScreen() {
  const router = useRouter();
  const { signUp } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { full_name: "", email: "", password: "", confirm_password: "" },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      await signUp({
        full_name: values.full_name,
        email: values.email,
        password: values.password,
      });
      router.replace("/(onboarding)");
    } catch (error) {
      setServerError(getMobileErrorMessage(error, "Unable to create account."));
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

          <Text style={styles.title}>Create Student Account</Text>
          <Text style={styles.subtitle}>
            Set up your SmartStudy AI account to pick your Class, Punjab Board, and Subjects.
          </Text>

          <Card>
            {serverError ? <BannerAlert message={serverError} type="error" /> : null}

            <Controller
              control={control}
              name="full_name"
              render={({ field: { onChange, onBlur, value } }) => (
                <TextField
                  label="Full Name"
                  placeholder="e.g., Amina Tariq"
                  autoCapitalize="words"
                  value={value}
                  onBlur={onBlur}
                  onChangeText={onChange}
                  error={errors.full_name?.message}
                />
              )}
            />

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
                  placeholder="At least 8 chars, A-Z, a-z, 0-9"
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

            <Controller
              control={control}
              name="confirm_password"
              render={({ field: { onChange, onBlur, value } }) => (
                <TextField
                  label="Confirm Password"
                  placeholder="Re-enter your password"
                  secureTextEntry={!showPassword}
                  value={value}
                  onBlur={onBlur}
                  onChangeText={onChange}
                  error={errors.confirm_password?.message}
                />
              )}
            />

            <PrimaryButton
              title="Create Account"
              onPress={handleSubmit(onSubmit)}
              loading={isSubmitting}
              style={{ marginTop: 6 }}
            />
          </Card>

          <View style={styles.footerRow}>
            <Text style={styles.footerText}>Already have an account? </Text>
            <Pressable onPress={() => router.replace("/(auth)/login")}>
              <Text style={styles.footerLink}>Log In</Text>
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
  footerRow: { flexDirection: "row", justifyContent: "center", marginTop: Spacing.lg },
  footerText: { fontSize: 14, color: Colors.mutedText },
  footerLink: { fontSize: 14, fontWeight: "700", color: Colors.primaryBlue },
});
