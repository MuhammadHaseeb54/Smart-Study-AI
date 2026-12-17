"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, Loader2, Lock, Mail, Sparkles } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authApi, getApiErrorMessage } from "@/lib/api-client";
import { markPendingWelcomeVoice, triggerWelcomeVoice } from "@/lib/voice";
import { getPostAuthRoute, useAuthStore } from "@/store/auth-store";

export const loginSchema = z.object({
  email: z.string().trim().email("Please enter a valid email address."),
  password: z.string().min(1, "Please enter your password."),
  remember_me: z.boolean(),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

interface LoginFormProps {
  adminMode?: boolean;
}

export function LoginForm({ adminMode = false }: LoginFormProps) {
  const router = useRouter();
  const setUser = useAuthStore((s) => s.setUser);
  const logout = useAuthStore((s) => s.logout);
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
      remember_me: true,
    },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const response = await authApi.login({
        email: values.email,
        password: values.password,
        remember_me: values.remember_me,
      });

      if (adminMode && response.user.role !== "admin") {
        await logout();
        setServerError("This login portal is restricted to platform administrators.");
        return;
      }

      setUser(response.user);
      if (response.user.full_name) {
        markPendingWelcomeVoice(response.user.full_name);
        triggerWelcomeVoice(response.user.full_name, true);
      }
      router.replace(getPostAuthRoute(response.user));
    } catch (error) {
      setServerError(getApiErrorMessage(error, "Unable to sign in. Check your credentials."));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      {serverError ? <Alert variant="error">{serverError}</Alert> : null}

      <div className="space-y-1.5">
        <Label htmlFor="email" className="text-xs font-extrabold uppercase tracking-wide text-brand-ink">
          Email Address
        </Label>
        <div className="relative">
          <span className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-lg bg-brand-blue-soft text-brand-blue">
            <Mail className="h-3.5 w-3.5" />
          </span>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            placeholder={adminMode ? "admin@smartstudy.pk" : "student@example.com"}
            className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 pl-12 text-sm font-medium transition focus:bg-white"
            aria-invalid={Boolean(errors.email)}
            {...register("email")}
          />
        </div>
        {errors.email ? (
          <p className="text-xs font-semibold text-brand-coral">{errors.email.message}</p>
        ) : null}
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <Label htmlFor="password" className="text-xs font-extrabold uppercase tracking-wide text-brand-ink">
            Password
          </Label>
          {!adminMode ? (
            <Link
              href="/forgot-password"
              className="text-xs font-extrabold text-brand-coral hover:underline"
            >
              Forgot password?
            </Link>
          ) : null}
        </div>
        <div className="relative">
          <span className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-lg bg-brand-yellow-soft text-brand-yellow-dark">
            <Lock className="h-3.5 w-3.5" />
          </span>
          <Input
            id="password"
            type={showPassword ? "text" : "password"}
            autoComplete="current-password"
            placeholder="Enter your password"
            className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 pl-12 pr-11 text-sm font-medium transition focus:bg-white"
            aria-invalid={Boolean(errors.password)}
            {...register("password")}
          />
          <button
            type="button"
            onClick={() => setShowPassword((prev) => !prev)}
            className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-1 text-brand-muted hover:bg-brand-cream hover:text-brand-ink"
            aria-label={showPassword ? "Hide password" : "Show password"}
          >
            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        {errors.password ? (
          <p className="text-xs font-semibold text-brand-coral">{errors.password.message}</p>
        ) : null}
      </div>

      <label className="flex cursor-pointer items-center gap-2.5 rounded-2xl border border-brand-cream-dark bg-brand-blue-soft/35 px-3.5 py-2.5 text-xs font-semibold text-brand-ink">
        <input
          type="checkbox"
          className="h-4 w-4 rounded border-brand-cream-dark accent-brand-blue"
          {...register("remember_me")}
        />
        <span>Keep me signed in on this device (secure HttpOnly cookie)</span>
      </label>

      <Button
        type="submit"
        variant={adminMode ? "coral" : "primary"}
        size="lg"
        className="h-12 w-full rounded-2xl text-base font-extrabold shadow-soft transition hover:-translate-y-0.5"
        disabled={isSubmitting}
      >
        {isSubmitting ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Signing in...
          </>
        ) : adminMode ? (
          "Sign In to Admin Panel"
        ) : (
          <>
            <Sparkles className="h-4 w-4 text-brand-yellow" />
            Log In
          </>
        )}
      </Button>

      {!adminMode ? (
        <div className="rounded-2xl border border-brand-yellow bg-brand-yellow-soft/60 px-4 py-3 text-center text-sm font-semibold text-brand-ink">
          New to SmartStudy AI?{" "}
          <Link href="/register" className="font-extrabold text-brand-blue hover:underline">
            Create an account →
          </Link>
        </div>
      ) : (
        <p className="pt-2 text-center text-xs font-semibold text-brand-muted">
          Looking for the student portal?{" "}
          <Link href="/login" className="font-extrabold text-brand-blue hover:underline">
            Go to Student Login
          </Link>
        </p>
      )}
    </form>
  );
}
