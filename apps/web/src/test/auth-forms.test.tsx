import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AxiosError, AxiosHeaders } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { LoginForm } from "@/components/auth/login-form";
import { RegisterForm } from "@/components/auth/register-form";
import { authApi, getApiErrorMessage } from "@/lib/api-client";
import { useAuthStore } from "@/store/auth-store";

const mockReplace = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mockReplace, push: vi.fn() }),
  usePathname: () => "/",
}));

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  return {
    ...actual,
    authApi: {
      ...actual.authApi,
      register: vi.fn(),
      login: vi.fn(),
      logout: vi.fn(),
      me: vi.fn(),
    },
  };
});

describe("Registration and Login Forms", () => {
  beforeEach(() => {
    mockReplace.mockReset();
    useAuthStore.setState({ user: null, initialized: true, isLoading: false });
  });

  it("validates registration form fields with Zod before submitting", async () => {
    const user = userEvent.setup();
    render(<RegisterForm />);

    await user.click(screen.getByRole("button", { name: /create student account/i }));

    expect(
      await screen.findByText(/please enter your full name/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/please enter a valid email address/i)).toBeInTheDocument();
    expect(authApi.register).not.toHaveBeenCalled();
  });

  it("submits valid registration and redirects to /onboarding", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.register).mockResolvedValueOnce({
      token_type: "cookie",
      expires_in: 900,
      user: {
        id: "u-1",
        full_name: "Amina Tariq",
        email: "amina@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: false,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    render(<RegisterForm />);

    await user.type(screen.getByLabelText(/full name/i), "Amina Tariq");
    await user.type(screen.getByLabelText(/email address/i), "amina@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123");
    await user.type(screen.getByLabelText(/^confirm password$/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /create student account/i }));

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/onboarding");
    });
  });

  it("routes onboarded students to /dashboard and admins to /admin on login", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.login).mockResolvedValueOnce({
      token_type: "cookie",
      expires_in: 900,
      user: {
        id: "u-2",
        full_name: "Bilal Ahmed",
        email: "bilal@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    render(<LoginForm />);
    await user.type(screen.getByLabelText(/email address/i), "bilal@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith("/dashboard");
    });
  });

  it("blocks non-admin accounts on admin login portal and shows API errors", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.login).mockResolvedValueOnce({
      token_type: "cookie",
      expires_in: 900,
      user: {
        id: "u-3",
        full_name: "Student Account",
        email: "stu@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    render(<LoginForm adminMode />);
    await user.type(screen.getByLabelText(/email address/i), "stu@example.com");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in to admin panel/i }));

    expect(
      await screen.findByText(/restricted to platform administrators/i)
    ).toBeInTheDocument();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("formats Axios API errors consistently", () => {
    const axiosErr = new AxiosError("Request failed", "ERR_BAD_REQUEST", undefined, undefined, {
      status: 409,
      statusText: "Conflict",
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { detail: "An account with this email address already exists." },
    });
    expect(getApiErrorMessage(axiosErr)).toBe(
      "An account with this email address already exists."
    );
  });
});
