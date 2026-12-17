import { AuthShell } from "@/components/auth/auth-shell";
import { LoginForm } from "@/components/auth/login-form";
import { RouteGuard } from "@/components/auth/route-guard";

export default function AdminLoginPage() {
  return (
    <RouteGuard mode="guest-only">
      <AuthShell
        variant="admin"
        subtitle="Admin Portal"
        title="Administrator Sign In"
        description="Authorized personnel only. Manage Punjab boards, classes, sessions, textbooks, and AI indexing."
      >
        <LoginForm adminMode />
      </AuthShell>
    </RouteGuard>
  );
}
