"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { motion, useReducedMotion } from "framer-motion";
import { KeyRound, Loader2, LogOut, Moon, Palette, ShieldCheck, Sun } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authApi, getApiErrorMessage } from "@/lib/api-client";
import { useAuthStore } from "@/store/auth-store";
import { type AppThemeMode, useThemeStore } from "@/store/theme-store";

const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Please enter your current password."),
    new_password: z
      .string()
      .min(8, "Password must be at least 8 characters long.")
      .regex(/[A-Z]/, "Must include an uppercase letter.")
      .regex(/[a-z]/, "Must include a lowercase letter.")
      .regex(/\d/, "Must include a number."),
    confirm_password: z.string().min(1, "Please confirm your new password."),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "New passwords do not match.",
    path: ["confirm_password"],
  });

export default function AccountSettingsPage() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const themeMode = useThemeStore((s) => s.mode);
  const setThemeMode = useThemeStore((s) => s.setMode);
  const reduceMotion = useReducedMotion();
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof changePasswordSchema>>({
    resolver: zodResolver(changePasswordSchema),
  });

  const onSubmit = async (values: z.infer<typeof changePasswordSchema>) => {
    setError(null);
    setSuccess(null);
    try {
      const resp = await authApi.changePassword(values.current_password, values.new_password);
      reset();
      setSuccess(resp.message);
      await logout();
      setTimeout(() => router.replace("/login"), 1200);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to update your password."));
    }
  };

  return (
    <StudentShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">Account Settings</h1>
          <p className="mt-1 text-sm text-brand-muted">
            Customize your visual theme, account security, and active session.
          </p>
        </div>

        {/* Appearance: Light, Dark & Colorful Modes */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Palette className="h-5 w-5 text-brand-coral" />
              Appearance &amp; Theme Mode
            </CardTitle>
            <CardDescription>
              Switch anytime between clean Light Mode, midnight Dark Mode, or vibrant pastel Colorful Mode.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-3">
            {(
              [
                {
                  id: "colorful" as AppThemeMode,
                  title: "Colorful Mode",
                  desc: "Soft pastel rainbow canvas with selective crisp white reading cards.",
                  icon: Palette,
                  preview: "from-[#FFF5EA] via-[#F1EBFF] to-[#E6F9EE]",
                  ring: "border-[#E255EA]",
                },
                {
                  id: "light" as AppThemeMode,
                  title: "Light Mode",
                  desc: "Calm warm cream workspace with clean white cards.",
                  icon: Sun,
                  preview: "from-[#FAF8F4] via-[#FFFFFF] to-[#F3F0E8]",
                  ring: "border-[#FBB03B]",
                },
                {
                  id: "dark" as AppThemeMode,
                  title: "Dark Mode",
                  desc: "Low-glare midnight indigo surfaces for late-night study.",
                  icon: Moon,
                  preview: "from-[#0D1024] via-[#181D3A] to-[#1E1B4B]",
                  ring: "border-[#60A5FA]",
                },
              ]
            ).map((opt) => {
              const Icon = opt.icon;
              const active = themeMode === opt.id;
              return (
                <motion.button
                  key={opt.id}
                  type="button"
                  onClick={() => setThemeMode(opt.id)}
                  whileHover={reduceMotion ? undefined : { y: -3, scale: 1.02 }}
                  whileTap={reduceMotion ? undefined : { scale: 0.98 }}
                  transition={{ type: "spring", stiffness: 420, damping: 28 }}
                  className={`flex flex-col items-start rounded-2xl border-2 p-4 text-left transition ${
                    active
                      ? `${opt.ring} shadow-md ring-2 ring-brand-blue/25`
                      : "border-brand-cream-dark hover:border-brand-blue/50"
                  }`}
                >
                  <div
                    className={`mb-3 flex h-12 w-full items-center justify-between rounded-xl bg-gradient-to-r px-3 ${opt.preview} ring-1 ring-black/5`}
                  >
                    <motion.span
                      animate={
                        reduceMotion || !active
                          ? { rotate: 0, scale: 1 }
                          : { rotate: [0, -14, 14, 0], scale: [1, 1.18, 1] }
                      }
                      transition={{ duration: 0.5 }}
                    >
                      <Icon
                        className={`h-5 w-5 ${opt.id === "dark" ? "text-[#93C5FD]" : "text-[#5B44C6]"}`}
                      />
                    </motion.span>
                    {active ? <Badge variant="blue">Active</Badge> : null}
                  </div>
                  <p className="font-heading text-sm font-extrabold text-brand-ink">{opt.title}</p>
                  <p className="mt-1 text-xs text-brand-muted">{opt.desc}</p>
                </motion.button>
              );
            })}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-brand-green" />
              Account Information
            </CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                Full Name
              </p>
              <p className="mt-1 font-bold text-brand-ink">{user?.full_name}</p>
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                Email Address
              </p>
              <p className="mt-1 font-bold text-brand-ink">{user?.email}</p>
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                Account Role
              </p>
              <div className="mt-1">
                <Badge variant="blue">Student</Badge>
              </div>
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                Session Security
              </p>
              <p className="mt-1 text-sm font-medium text-brand-green-dark">
                Protected by HttpOnly cookie + refresh rotation
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-5 w-5 text-brand-blue" />
              Change Password
            </CardTitle>
            <CardDescription>
              Changing your password signs you out across all devices for security.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              {error ? <Alert variant="error">{error}</Alert> : null}
              {success ? <Alert variant="success">{success}</Alert> : null}

              <div className="space-y-1.5">
                <Label htmlFor="current_password">Current Password</Label>
                <Input
                  id="current_password"
                  type="password"
                  {...register("current_password")}
                />
                {errors.current_password ? (
                  <p className="text-xs font-medium text-red-600">
                    {errors.current_password.message}
                  </p>
                ) : null}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="new_password">New Password</Label>
                <Input id="new_password" type="password" {...register("new_password")} />
                {errors.new_password ? (
                  <p className="text-xs font-medium text-red-600">
                    {errors.new_password.message}
                  </p>
                ) : null}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="confirm_password">Confirm New Password</Label>
                <Input id="confirm_password" type="password" {...register("confirm_password")} />
                {errors.confirm_password ? (
                  <p className="text-xs font-medium text-red-600">
                    {errors.confirm_password.message}
                  </p>
                ) : null}
              </div>

              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Updating...
                  </>
                ) : (
                  "Update Password"
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
            <div>
              <p className="font-bold text-brand-ink">Sign out of SmartStudy AI</p>
              <p className="text-sm text-brand-muted">
                Safely revoke your refresh token and clear your session cookie on this browser.
              </p>
            </div>
            <Button
              variant="outline"
              onClick={async () => {
                await logout();
                router.replace("/login");
              }}
            >
              <LogOut className="h-4 w-4" />
              Log Out
            </Button>
          </CardContent>
        </Card>
      </div>
    </StudentShell>
  );
}
