import { AuthShell } from "@/components/auth/auth-shell";
import { LoginForm } from "@/components/auth/login-form";
import { RouteGuard } from "@/components/auth/route-guard";

export default function LoginPage() {
  return (
    <RouteGuard mode="guest-only">
      <AuthShell
        variant="login"
        title="Welcome Back!"
        description="Sign in to continue your SmartStudy AI learning adventure."
      >
        <LoginForm />
      </AuthShell>
    </RouteGuard>
  );
}
