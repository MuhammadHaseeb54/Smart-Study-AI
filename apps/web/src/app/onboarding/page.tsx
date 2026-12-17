import { RouteGuard } from "@/components/auth/route-guard";
import { OnboardingWizard } from "@/components/onboarding/onboarding-wizard";

export default function OnboardingPage() {
  return (
    <RouteGuard mode="student-onboarding">
      <OnboardingWizard />
    </RouteGuard>
  );
}
