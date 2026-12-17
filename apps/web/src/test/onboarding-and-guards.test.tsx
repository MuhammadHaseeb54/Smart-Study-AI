import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RouteGuard } from "@/components/auth/route-guard";
import { OnboardingWizard } from "@/components/onboarding/onboarding-wizard";
import { academicsApi, studentsApi } from "@/lib/api-client";
import { useAuthStore } from "@/store/auth-store";

const mockReplace = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mockReplace, push: vi.fn() }),
  usePathname: () => "/onboarding",
}));

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  return {
    ...actual,
    academicsApi: {
      getClasses: vi.fn(),
      getBoards: vi.fn(),
      getSessions: vi.fn(),
      getSubjects: vi.fn(),
    },
    studentsApi: {
      ...actual.studentsApi,
      completeOnboarding: vi.fn(),
    },
  };
});

describe("Onboarding Wizard and Role-Based Route Guards", () => {
  beforeEach(() => {
    mockReplace.mockReset();
  });

  it("redirects students away from /admin routes and unboarded students to /onboarding", async () => {
    useAuthStore.setState({
      initialized: true,
      isLoading: false,
      user: {
        id: "stu-1",
        full_name: "Student One",
        email: "stu1@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: false,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    const { rerender } = render(
      <RouteGuard mode="admin">
        <div>Admin Secret</div>
      </RouteGuard>
    );

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/onboarding");
    });
    expect(screen.queryByText("Admin Secret")).not.toBeInTheDocument();

    mockReplace.mockReset();
    rerender(
      <RouteGuard mode="student-app">
        <div>Student Dashboard</div>
      </RouteGuard>
    );

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/onboarding");
    });
  });

  it("completes all 8 onboarding steps and submits selected Class 9 & BISE Lahore configuration", async () => {
    const user = userEvent.setup();

    useAuthStore.setState({
      initialized: true,
      isLoading: false,
      user: {
        id: "stu-2",
        full_name: "Usman Raza",
        email: "usman@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: false,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    vi.mocked(academicsApi.getClasses).mockResolvedValue([
      { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
    ]);
    vi.mocked(academicsApi.getBoards).mockResolvedValue([
      { id: "brd-lhr", name: "BISE Lahore", code: "BISE_LHR", authority_type: "BISE", is_active: true },
    ]);
    vi.mocked(academicsApi.getSessions).mockResolvedValue([
      { id: "ses-26", name: "2026-2027", start_date: "2026-04-01", end_date: "2027-03-31", is_active: true },
    ]);
    vi.mocked(academicsApi.getSubjects).mockResolvedValue([
      { id: "sub-phy", class_id: "cls-9", board_id: null, name: "Physics", code: "PHY-9", is_active: true },
      { id: "sub-mth", class_id: "cls-9", board_id: null, name: "Mathematics", code: "MTH-9", is_active: true },
    ]);
    vi.mocked(studentsApi.completeOnboarding).mockResolvedValue({
      id: "prof-1",
      user_id: "stu-2",
      full_name: "Usman Raza",
      email: "usman@example.com",
      board_id: "brd-lhr",
      class_id: "cls-9",
      academic_session_id: "ses-26",
      board: { id: "brd-lhr", name: "BISE Lahore", code: "BISE_LHR", authority_type: "BISE", is_active: true },
      academic_class: { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
      academic_session: { id: "ses-26", name: "2026-2027", start_date: "2026-04-01", end_date: "2027-03-31", is_active: true },
      medium: "english",
      preferred_language: "roman_urdu",
      target_marks: 500,
      daily_study_minutes: 90,
      exam_date: null,
      onboarding_completed: true,
      subjects: [
        { id: "sub-phy", class_id: "cls-9", board_id: null, name: "Physics", code: "PHY-9", is_active: true },
      ],
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    });

    render(<OnboardingWizard />);

    // Step 1: Class 9
    await user.click(await screen.findByText("Class 9"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 2: BISE Lahore
    await user.click(await screen.findByText("BISE Lahore"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 3: Session (pre-selected)
    await user.click(await screen.findByText("2026-2027"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 4: English Medium
    await user.click(await screen.findByText("English Medium"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 5: Roman Urdu
    await user.click(await screen.findByText("Roman Urdu"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 6: Subjects
    await user.click(await screen.findByText("Physics"));
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 7: Study Goals
    await user.click(screen.getByRole("button", { name: /continue/i }));

    // Step 8: Confirm & Submit
    await user.click(
      await screen.findByRole("button", { name: /complete setup & open dashboard/i })
    );

    await waitFor(() => {
      expect(studentsApi.completeOnboarding).toHaveBeenCalledWith(
        expect.objectContaining({
          class_id: "cls-9",
          board_id: "brd-lhr",
          academic_session_id: "ses-26",
          medium: "english",
          preferred_language: "roman_urdu",
          subject_ids: ["sub-phy"],
          daily_study_minutes: 90,
        })
      );
      expect(mockReplace).toHaveBeenCalledWith("/dashboard");
    });
  });
});
