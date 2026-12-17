import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import React, { useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { BannerAlert, Card, PrimaryButton, TextField } from "@/components/ui";
import { getMobileErrorMessage, mobileAuthApi } from "@/lib/api-client";
import { Colors, Spacing } from "@/theme/tokens";

export default function ForgotPasswordScreen() {
  const router = useRouter();
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const handleRequest = async () => {
    setError(null);
    if (!email.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    setLoading(true);
    try {
      const resp = await mobileAuthApi.forgotPassword(email.trim());
      setInfo(resp.message);
      if (resp.dev_reset_token) {
        setToken(resp.dev_reset_token);
      }
      setStep("reset");
    } catch (err) {
      setError(getMobileErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    setError(null);
    if (token.trim().length < 16) {
      setError("Please enter a valid reset token.");
      return;
    }
    if (newPassword.length < 8) {
      setError("Password must be at least 8 characters with A-Z, a-z, and 0-9.");
      return;
    }
    setLoading(true);
    try {
      const resp = await mobileAuthApi.resetPassword(token.trim(), newPassword);
      setInfo(resp.message);
      setStep("done");
    } catch (err) {
      setError(getMobileErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <Pressable onPress={() => router.back()} style={styles.backBtn}>
            <Ionicons name="arrow-back" size={20} color={Colors.primaryBlue} />
            <Text style={styles.backText}>Back to Login</Text>
          </Pressable>

          <Text style={styles.title}>Reset Password</Text>
          <Text style={styles.subtitle}>
            Recover access to your SmartStudy AI student account.
          </Text>

          <Card>
            {error ? <BannerAlert message={error} type="error" /> : null}
            {info ? (
              <BannerAlert message={info} type={step === "done" ? "success" : "info"} />
            ) : null}

            {step === "request" ? (
              <>
                <TextField
                  label="Email Address"
                  placeholder="student@example.com"
                  keyboardType="email-address"
                  autoCapitalize="none"
                  value={email}
                  onChangeText={setEmail}
                />
                <PrimaryButton
                  title="Send Reset Instructions"
                  onPress={handleRequest}
                  loading={loading}
                />
              </>
            ) : null}

            {step === "reset" ? (
              <>
                <TextField
                  label="Reset Token"
                  placeholder="Paste reset token"
                  autoCapitalize="none"
                  value={token}
                  onChangeText={setToken}
                />
                <TextField
                  label="New Password"
                  placeholder="At least 8 chars, A-Z, a-z, 0-9"
                  secureTextEntry
                  value={newPassword}
                  onChangeText={setNewPassword}
                />
                <PrimaryButton
                  title="Update Password"
                  onPress={handleReset}
                  loading={loading}
                />
              </>
            ) : null}

            {step === "done" ? (
              <PrimaryButton
                title="Back to Login"
                onPress={() => router.replace("/(auth)/login")}
              />
            ) : null}
          </Card>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  container: { padding: Spacing.lg },
  backBtn: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: Spacing.md },
  backText: { fontSize: 15, fontWeight: "700", color: Colors.primaryBlue },
  title: { fontSize: 26, fontWeight: "800", color: Colors.darkText },
  subtitle: { fontSize: 14, color: Colors.mutedText, marginTop: 6, marginBottom: Spacing.lg },
});
