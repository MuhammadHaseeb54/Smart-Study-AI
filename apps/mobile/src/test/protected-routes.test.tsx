import { render, waitFor } from "@testing-library/react-native";
import React from "react";

import RootLayout from "../../app/_layout";

const mockReplace = jest.fn();
let mockSegments = ["(tabs)", "home"];
let mockAuthState = {
  user: null as null | {
    id: string;
    full_name: string;
    email: string;
    role: "student" | "admin";
    is_active: boolean;
    is_verified: boolean;
    onboarding_completed: boolean;
    created_at: string;
    updated_at: string;
  },
  isRestoring: false,
  sessionNotice: null,
  clearSessionNotice: jest.fn(),
  signIn: jest.fn(),
  signUp: jest.fn(),
  signOut: jest.fn(),
  refreshUser: jest.fn(),
  setUserState: jest.fn(),
};

jest.mock("expo-router", () => {
  const ReactLib = require("react");
  const { View } = require("react-native");
  const StackComponent = ({ children }: { children?: React.ReactNode }) =>
    ReactLib.createElement(View, null, children);
  StackComponent.Screen = () => null;
  return {
    Stack: StackComponent,
    useRouter: () => ({ replace: mockReplace, push: jest.fn() }),
    useSegments: () => mockSegments,
  };
});

jest.mock("expo-status-bar", () => ({
  StatusBar: () => null,
}));

jest.mock("react-native-safe-area-context", () => {
  const ReactLib = require("react");
  return {
    SafeAreaProvider: ({ children }: { children: React.ReactNode }) =>
      ReactLib.createElement(ReactLib.Fragment, null, children),
  };
});

jest.mock("@/context/auth-context", () => ({
  AuthProvider: ({ children }: { children: React.ReactNode }) => children,
  useAuth: () => mockAuthState,
}));

describe("Mobile Protected Routes", () => {
  beforeEach(() => {
    mockReplace.mockReset();
  });

  it("redirects unauthenticated users from protected tabs to /(auth)/welcome", async () => {
    mockSegments = ["(tabs)", "home"];
    mockAuthState.user = null;

    render(<RootLayout />);

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/(auth)/welcome");
    });
  });

  it("redirects student with incomplete onboarding to /(onboarding)", async () => {
    mockSegments = ["(tabs)", "home"];
    mockAuthState.user = {
      id: "s-1",
      full_name: "Student",
      email: "s@example.com",
      role: "student",
      is_active: true,
      is_verified: false,
      onboarding_completed: false,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    };

    render(<RootLayout />);

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/(onboarding)");
    });
  });

  it("blocks admin accounts from accessing the student mobile tabs", () => {
    mockSegments = ["(tabs)", "home"];
    mockAuthState.user = {
      id: "a-1",
      full_name: "Admin",
      email: "admin@smartstudy.pk",
      role: "admin",
      is_active: true,
      is_verified: true,
      onboarding_completed: false,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    };

    const { getByText } = render(<RootLayout />);
    expect(getByText("Use the Web Admin Portal")).toBeTruthy();
  });
});
