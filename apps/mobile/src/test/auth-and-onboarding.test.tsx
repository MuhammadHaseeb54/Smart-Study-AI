import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import LoginScreen from "../../app/(auth)/login";
import WelcomeScreen from "../../app/(auth)/welcome";
import MobileOnboardingScreen from "../../app/(onboarding)/index";
import { mobileAcademicsApi, mobileStudentsApi } from "@/lib/api-client";

const mockPush = jest.fn();
const mockReplace = jest.fn();
const mockBack = jest.fn();

jest.mock("expo-router", () => ({
  useRouter: () => ({ push: mockPush, replace: mockReplace, back: mockBack }),
  useSegments: () => ["(auth)"],
  useFocusEffect: (cb: () => void) => cb(),
}));

const mockSignIn = jest.fn();
const mockSignUp = jest.fn();
const mockSignOut = jest.fn();
const mockSetUserState = jest.fn();

jest.mock("@/context/auth-context", () => ({
  useAuth: () => ({
    user: {
      id: "stu-mobile-1",
      full_name: "Hamza Tariq",
      email: "hamza@example.com",
      role: "student",
      is_active: true,
      is_verified: false,
      onboarding_completed: false,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
    isRestoring: false,
    sessionNotice: null,
    clearSessionNotice: jest.fn(),
    signIn: mockSignIn,
    signUp: mockSignUp,
    signOut: mockSignOut,
    refreshUser: jest.fn(),
    setUserState: mockSetUserState,
  }),
}));

jest.mock("@/lib/api-client", () => {
  const actual = jest.requireActual("@/lib/api-client");
  return {
    ...actual,
    mobileAcademicsApi: {
      getClasses: jest.fn(),
      getBoards: jest.fn(),
      getSessions: jest.fn(),
      getSubjects: jest.fn(),
    },
    mobileStudentsApi: {
      completeOnboarding: jest.fn(),
    },
  };
});

describe("Mobile Auth Screens and Onboarding Flow", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders Welcome screen and navigates to Register and Login", () => {
    const { getByText } = render(<WelcomeScreen />);
    expect(getByText(/Your complete learning companion/i)).toBeTruthy();

    fireEvent.press(getByText("Create Free Student Account"));
    expect(mockPush).toHaveBeenCalledWith("/(auth)/register");

    fireEvent.press(getByText(/I Already Have an Account/i));
    expect(mockPush).toHaveBeenCalledWith("/(auth)/login");
  });

  it("submits Login credentials and navigates based on onboarding status", async () => {
    mockSignIn.mockResolvedValueOnce({
      id: "stu-1",
      full_name: "Amina",
      email: "amina@example.com",
      role: "student",
      is_active: true,
      is_verified: false,
      onboarding_completed: true,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    });

    const { getByPlaceholderText, getByText } = render(<LoginScreen />);
    fireEvent.changeText(getByPlaceholderText("student@example.com"), "amina@example.com");
    fireEvent.changeText(getByPlaceholderText("Enter your password"), "StrongPassword123");
    fireEvent.press(getByText("Log In"));

    await waitFor(() => {
      expect(mockSignIn).toHaveBeenCalledWith({
        email: "amina@example.com",
        password: "StrongPassword123",
        remember_me: true,
      });
      expect(mockReplace).toHaveBeenCalledWith("/(tabs)/home");
    });
  });

  it("completes 8-step mobile onboarding and redirects to home tabs", async () => {
    (mobileAcademicsApi.getClasses as jest.Mock).mockResolvedValue([
      { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
    ]);
    (mobileAcademicsApi.getBoards as jest.Mock).mockResolvedValue([
      {
        id: "brd-lhr",
        name: "BISE Lahore",
        code: "BISE_LHR",
        authority_type: "BISE",
        is_active: true,
      },
    ]);
    (mobileAcademicsApi.getSessions as jest.Mock).mockResolvedValue([
      {
        id: "ses-26",
        name: "2026-2027",
        start_date: "2026-04-01",
        end_date: "2027-03-31",
        is_active: true,
      },
    ]);
    (mobileAcademicsApi.getSubjects as jest.Mock).mockResolvedValue([
      {
        id: "sub-phy",
        class_id: "cls-9",
        board_id: null,
        name: "Physics",
        code: "PHY-9",
        is_active: true,
      },
    ]);
    (mobileStudentsApi.completeOnboarding as jest.Mock).mockResolvedValue({
      onboarding_completed: true,
    });

    const { findByText, getByText } = render(<MobileOnboardingScreen />);

    // Step 1: Class 9
    fireEvent.press(await findByText("Class 9"));
    fireEvent.press(getByText("Continue"));

    // Step 2: BISE Lahore
    fireEvent.press(await findByText("BISE Lahore"));
    fireEvent.press(getByText("Continue"));

    // Step 3: Session
    fireEvent.press(await findByText("2026-2027"));
    fireEvent.press(getByText("Continue"));

    // Step 4: Medium
    fireEvent.press(await findByText("English Medium"));
    fireEvent.press(getByText("Continue"));

    // Step 5: Language
    fireEvent.press(await findByText("Roman Urdu"));
    fireEvent.press(getByText("Continue"));

    // Step 6: Subjects
    fireEvent.press(await findByText("Physics"));
    fireEvent.press(getByText("Continue"));

    // Step 7: Study Goals
    fireEvent.press(getByText("Continue"));

    // Step 8: Confirm & Submit
    fireEvent.press(await findByText("Complete Setup"));

    await waitFor(() => {
      expect(mobileStudentsApi.completeOnboarding).toHaveBeenCalledWith(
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
      expect(mockReplace).toHaveBeenCalledWith("/(tabs)/home");
    });
  });
});
