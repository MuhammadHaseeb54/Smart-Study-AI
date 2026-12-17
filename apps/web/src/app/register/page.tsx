import { AuthShell } from "@/components/auth/auth-shell";
import { RegisterForm } from "@/components/auth/register-form";
import { RouteGuard } from "@/components/auth/route-guard";

export default function RegisterPage() {
  return (
    <RouteGuard mode="guest-only">
      <AuthShell
        variant="register"
        title="Create Your Free Account"
        description="Join Class 9 & 10 (Matric) students across Punjab and study with Zuno."
      >
        <RegisterForm />
      </AuthShell>
    </RouteGuard>
  );
}
