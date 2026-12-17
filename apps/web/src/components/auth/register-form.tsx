"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, Eye, EyeOff, Loader2, Lock, Mail, ShieldCheck, Sparkles, User } from "lucide-react";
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
import { useAuthStore } from "@/store/auth-store";

export const registerSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(2, "Please enter your full name (at least 2 characters).")
      .max(150, "Full name is too long."),
    email: z.string().trim().email("Please enter a valid email address."),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters long.")
      .regex(/[A-Z]/, "Password must include at least one uppercase letter.")
      .regex(/[a-z]/, "Password must include at least one lowercase letter.")
      .regex(/\d/, "Password must include at least one number."),
    confirm_password: z.string().min(1, "Please confirm your password."),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

export type RegisterFormValues = z.infer<typeof registerSchema>;

export function RegisterForm() {
  const router = useRouter();
  const setUser = useAuthStore((s) => s.setUser);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      confirm_password: "",
    },
  });

  const watchedPassword = watch("password") || "";
  const passwordChecks = [
    { label: "8+ chars", met: watchedPassword.length >= 8 },
    { label: "A-Z", met: /[A-Z]/.test(watchedPassword) },
    { label: "a-z", met: /[a-z]/.test(watchedPassword) },
    { label: "0-9", met: /\d/.test(watchedPassword) },
  ];

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      const response = await authApi.register({
        full_name: values.full_name,
        email: values.email,
        password: values.password,
      });
      setUser(response.user);
      router.replace("/onboarding");
    } catch (error) {
      setServerError(getApiErrorMessage(error, "Could not create your account."));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      {serverError ? <Alert variant="error">{serverError}</Alert> : null}

      <div className="space-y-1.5">
        <Label htmlFor="full_name" className="text-xs font-extrabold uppercase tracking-wide text-brand-ink">
          Full Name
        </Label>
        <div className="relative">
          <span className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-lg bg-brand-coral-soft text-brand-coral">
            <User className="h-3.5 w-3.5" />
          </span>
          <Input
            id="full_name"
            type="text"
            autoComplete="name"
            placeholder="e.g., Amina Tariq"
            className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 pl-12 text-sm font-medium transition focus:bg-white"
            aria-invalid={Boolean(errors.full_name)}
            {...register("full_name")}
          />
        </div>
        {errors.full_name ? (
          <p className="text-xs font-semibold text-brand-coral">{errors.full_name.message}</p>
        ) : null}
      </div>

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
            placeholder="student@example.com"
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
        <Label htmlFor="password" className="text-xs font-extrabold uppercase tracking-wide text-brand-ink">
          Password
        </Label>
        <div className="relative">
          <span className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-lg bg-brand-yellow-soft text-brand-yellow-dark">
            <Lock className="h-3.5 w-3.5" />
          </span>
          <Input
            id="password"
            type={showPassword ? "text" : "password"}
            autoComplete="new-password"
            placeholder="At least 8 chars, A-Z, a-z, 0-9"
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
        {/* Cute Live Password Strength Chips */}
        <div className="flex flex-wrap gap-1.5 pt-1">
          {passwordChecks.map((chk) => (
            <span
              key={chk.label}
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold transition ${
                chk.met
                  ? "bg-brand-green-soft text-brand-green-dark"
                  : "bg-brand-cream text-brand-muted"
              }`}
            >
              <CheckCircle2 className={`h-3 w-3 ${chk.met ? "text-brand-green-dark" : "opacity-40"}`} />
              {chk.label}
            </span>
          ))}
        </div>
        {errors.password ? (
          <p className="text-xs font-semibold text-brand-coral">{errors.password.message}</p>
        ) : null}
      </div>

      <div className="space-y-1.5">
        <Label htmlFor="confirm_password" className="text-xs font-extrabold uppercase tracking-wide text-brand-ink">
          Confirm Password
        </Label>
        <div className="relative">
          <span className="pointer-events-none absolute left-3 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-lg bg-brand-green-soft text-brand-green-dark">
            <ShieldCheck className="h-3.5 w-3.5" />
          </span>
          <Input
            id="confirm_password"
            type={showConfirm ? "text" : "password"}
            autoComplete="new-password"
            placeholder="Re-enter your password"
            className="h-12 rounded-2xl border-2 border-brand-cream-dark bg-brand-cream/35 pl-12 pr-11 text-sm font-medium transition focus:bg-white"
            aria-invalid={Boolean(errors.confirm_password)}
            {...register("confirm_password")}
          />
          <button
            type="button"
            onClick={() => setShowConfirm((prev) => !prev)}
            className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-1 text-brand-muted hover:bg-brand-cream hover:text-brand-ink"
            aria-label={showConfirm ? "Hide confirm password" : "Show confirm password"}
          >
            {showConfirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        {errors.confirm_password ? (
          <p className="text-xs font-semibold text-brand-coral">{errors.confirm_password.message}</p>
        ) : null}
      </div>

      <Button
        type="submit"
        variant="coral"
        size="lg"
        className="h-12 w-full rounded-2xl text-base font-extrabold shadow-soft transition hover:-translate-y-0.5"
        disabled={isSubmitting}
      >
        {isSubmitting ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Creating your account...
          </>
        ) : (
          <>
            <Sparkles className="h-4 w-4 text-brand-yellow" />
            Create Student Account
          </>
        )}
      </Button>

      <div className="flex items-center justify-center gap-1.5 pt-0.5 text-xs font-semibold text-brand-muted">
        <ShieldCheck className="h-3.5 w-3.5 text-brand-green-dark" />
        <span>Your password is securely hashed and never stored in plain text.</span>
      </div>

      <div className="rounded-2xl border border-brand-blue/20 bg-brand-blue-soft/60 px-4 py-3 text-center text-sm font-semibold text-brand-ink">
        Already have an account?{" "}
        <Link href="/login" className="font-extrabold text-brand-blue hover:underline">
          Log in here →
        </Link>
      </div>
    </form>
  );
}
