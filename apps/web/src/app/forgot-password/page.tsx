"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, KeyRound, Loader2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { AuthShell } from "@/components/auth/auth-shell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authApi, getApiErrorMessage } from "@/lib/api-client";

const requestSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
});

const resetSchema = z
  .object({
    token: z.string().trim().min(16, "Please enter a valid reset token."),
    new_password: z
      .string()
      .min(8, "Password must be at least 8 characters long.")
      .regex(/[A-Z]/, "Must contain an uppercase letter.")
      .regex(/[a-z]/, "Must contain a lowercase letter.")
      .regex(/\d/, "Must contain a number."),
    confirm_password: z.string().min(1, "Please confirm your new password."),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

export default function ForgotPasswordPage() {
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [infoMessage, setInfoMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const requestForm = useForm<z.infer<typeof requestSchema>>({
    resolver: zodResolver(requestSchema),
    defaultValues: { email: "" },
  });

  const resetForm = useForm<z.infer<typeof resetSchema>>({
    resolver: zodResolver(resetSchema),
    defaultValues: { token: "", new_password: "", confirm_password: "" },
  });

  const handleRequestSubmit = async (values: z.infer<typeof requestSchema>) => {
    setErrorMsg(null);
    try {
      const resp = await authApi.forgotPassword(values.email);
      setInfoMessage(resp.message);
      if (resp.dev_reset_token) {
        setDevToken(resp.dev_reset_token);
        resetForm.setValue("token", resp.dev_reset_token);
      }
      setStep("reset");
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err));
    }
  };

  const handleResetSubmit = async (values: z.infer<typeof resetSchema>) => {
    setErrorMsg(null);
    try {
      const resp = await authApi.resetPassword(values.token, values.new_password);
      setInfoMessage(resp.message);
      setStep("done");
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err));
    }
  };

  return (
    <AuthShell
      variant="forgot"
      title="Reset Your Password"
      description={
        step === "request"
          ? "Enter the email linked to your SmartStudy AI account."
          : step === "reset"
            ? "Enter your reset token and choose a strong new password."
            : "Password updated successfully!"
      }
    >
      <div className="space-y-4">
        <div className="flex items-center gap-2 rounded-2xl bg-brand-blue-soft/60 px-3.5 py-2.5 text-xs font-bold text-brand-blue">
          <KeyRound className="h-4 w-4 shrink-0" />
          <span>Secure step-by-step account recovery</span>
        </div>
            {errorMsg ? <Alert variant="error">{errorMsg}</Alert> : null}
            {infoMessage ? (
              <Alert variant={step === "done" ? "success" : "info"}>{infoMessage}</Alert>
            ) : null}

            {devToken && step === "reset" ? (
              <div className="rounded-2xl border border-brand-cream-dark bg-brand-yellow-soft/50 p-3 text-xs">
                <p className="font-bold text-brand-ink">Development Reset Token (Pre-filled):</p>
                <p className="mt-1 break-all font-mono text-brand-blue">{devToken}</p>
              </div>
            ) : null}

            {step === "request" ? (
              <form
                onSubmit={requestForm.handleSubmit(handleRequestSubmit)}
                className="space-y-4"
                noValidate
              >
                <div className="space-y-1.5">
                  <Label htmlFor="email">Email Address</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="student@example.com"
                    className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 focus:bg-white"
                    {...requestForm.register("email")}
                  />
                  {requestForm.formState.errors.email ? (
                    <p className="text-xs font-semibold text-brand-coral">
                      {requestForm.formState.errors.email.message}
                    </p>
                  ) : null}
                </div>

                <Button
                  type="submit"
                  size="lg"
                  className="h-12 w-full rounded-2xl font-extrabold"
                  disabled={requestForm.formState.isSubmitting}
                >
                  {requestForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Sending instructions...
                    </>
                  ) : (
                    "Request Password Reset"
                  )}
                </Button>
              </form>
            ) : null}

            {step === "reset" ? (
              <form
                onSubmit={resetForm.handleSubmit(handleResetSubmit)}
                className="space-y-4"
                noValidate
              >
                <div className="space-y-1.5">
                  <Label htmlFor="token">Reset Token</Label>
                  <Input
                    id="token"
                    type="text"
                    className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 focus:bg-white"
                    {...resetForm.register("token")}
                  />
                  {resetForm.formState.errors.token ? (
                    <p className="text-xs font-semibold text-brand-coral">
                      {resetForm.formState.errors.token.message}
                    </p>
                  ) : null}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="new_password">New Password</Label>
                  <Input
                    id="new_password"
                    type="password"
                    className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 focus:bg-white"
                    {...resetForm.register("new_password")}
                  />
                  {resetForm.formState.errors.new_password ? (
                    <p className="text-xs font-semibold text-brand-coral">
                      {resetForm.formState.errors.new_password.message}
                    </p>
                  ) : null}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="confirm_password">Confirm New Password</Label>
                  <Input
                    id="confirm_password"
                    type="password"
                    className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 focus:bg-white"
                    {...resetForm.register("confirm_password")}
                  />
                  {resetForm.formState.errors.confirm_password ? (
                    <p className="text-xs font-semibold text-brand-coral">
                      {resetForm.formState.errors.confirm_password.message}
                    </p>
                  ) : null}
                </div>

                <Button
                  type="submit"
                  size="lg"
                  className="h-12 w-full rounded-2xl font-extrabold"
                  disabled={resetForm.formState.isSubmitting}
                >
                  {resetForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Resetting password...
                    </>
                  ) : (
                    "Update Password"
                  )}
                </Button>
              </form>
            ) : null}

            {step === "done" ? (
              <Button variant="primary" size="lg" className="h-12 w-full rounded-2xl font-extrabold" asChild>
                <Link href="/login">Continue to Login</Link>
              </Button>
            ) : null}

            <div className="pt-2 text-center">
              <Link
                href="/login"
                className="inline-flex items-center gap-1.5 text-sm font-extrabold text-brand-blue hover:underline"
              >
                <ArrowLeft className="h-4 w-4" />
                Back to Login
              </Link>
            </div>
      </div>
    </AuthShell>
  );
}
