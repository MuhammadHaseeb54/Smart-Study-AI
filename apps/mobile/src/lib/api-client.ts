import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import type {
  AcademicClass,
  AcademicSession,
  ApiErrorPayload,
  AuthResponse,
  EducationBoard,
  ForgotPasswordResponse,
  LoginRequest,
  RegisterRequest,
  StudentDashboardData,
  StudentOnboardingRequest,
  StudentProfile,
  StudentProfileUpdateRequest,
  Subject,
  User,
} from "@smartstudy/shared-types";

import {
  clearAllTokens,
  getAccessToken,
  getRefreshToken,
  setAccessToken,
  setRefreshToken,
} from "@/lib/token-storage";

export const MOBILE_API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const mobileApiClient = axios.create({
  baseURL: MOBILE_API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
    "X-Client-Type": "mobile",
  },
});

let refreshInFlight: Promise<string> | null = null;
let sessionExpiredListener: ((reason?: string) => void) | null = null;

export function registerMobileSessionExpiredHandler(
  listener: (reason?: string) => void
): void {
  sessionExpiredListener = listener;
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const NO_REFRESH_PATHS = [
  "/auth/login",
  "/auth/register",
  "/auth/refresh",
  "/auth/logout",
  "/auth/forgot-password",
  "/auth/reset-password",
];

mobileApiClient.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

async function performTokenRefresh(): Promise<string> {
  const storedRefresh = await getRefreshToken();
  if (!storedRefresh) {
    throw new Error("No refresh token available.");
  }

  const { data } = await axios.post<AuthResponse>(
    `${MOBILE_API_BASE_URL}/auth/refresh`,
    { refresh_token: storedRefresh },
    {
      headers: {
        "Content-Type": "application/json",
        "X-Client-Type": "mobile",
      },
      timeout: 15000,
    }
  );

  if (!data.access_token || !data.refresh_token) {
    throw new Error("Invalid token refresh response.");
  }

  setAccessToken(data.access_token);
  await setRefreshToken(data.refresh_token);
  return data.access_token;
}

mobileApiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorPayload>) => {
    const originalRequest = error.config as RetryableConfig | undefined;
    const status = error.response?.status;
    const url = originalRequest?.url ?? "";

    const skip =
      !originalRequest ||
      originalRequest._retry ||
      status !== 401 ||
      NO_REFRESH_PATHS.some((path) => url.includes(path));

    if (skip) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshInFlight) {
        refreshInFlight = performTokenRefresh().finally(() => {
          refreshInFlight = null;
        });
      }
      const freshAccessToken = await refreshInFlight;
      if (originalRequest.headers) {
        originalRequest.headers.Authorization = `Bearer ${freshAccessToken}`;
      }
      return mobileApiClient(originalRequest);
    } catch (refreshError) {
      await clearAllTokens();
      if (sessionExpiredListener) {
        sessionExpiredListener("Your session has expired. Please sign in again.");
      }
      return Promise.reject(refreshError);
    }
  }
);

export function getMobileErrorMessage(
  error: unknown,
  fallback = "Something went wrong. Please try again."
): string {
  if (axios.isAxiosError<ApiErrorPayload>(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((d) => d.msg).join(". ");
    }
    if (error.code === "ERR_NETWORK") {
      return "Unable to reach the SmartStudy AI server. Check EXPO_PUBLIC_API_URL and your connection.";
    }
  }
  if (error instanceof Error && error.message) return error.message;
  return fallback;
}

export const mobileAuthApi = {
  register: async (payload: RegisterRequest): Promise<AuthResponse> => {
    const { data } = await mobileApiClient.post<AuthResponse>("/auth/register", payload);
    if (data.access_token) setAccessToken(data.access_token);
    if (data.refresh_token) await setRefreshToken(data.refresh_token);
    return data;
  },
  login: async (payload: LoginRequest): Promise<AuthResponse> => {
    const { data } = await mobileApiClient.post<AuthResponse>("/auth/login", payload);
    if (data.access_token) setAccessToken(data.access_token);
    if (data.refresh_token) await setRefreshToken(data.refresh_token);
    return data;
  },
  refreshFromStore: async (): Promise<AuthResponse> => {
    const storedRefresh = await getRefreshToken();
    if (!storedRefresh) {
      throw new Error("No saved session");
    }
    const { data } = await mobileApiClient.post<AuthResponse>("/auth/refresh", {
      refresh_token: storedRefresh,
    });
    if (data.access_token) setAccessToken(data.access_token);
    if (data.refresh_token) await setRefreshToken(data.refresh_token);
    return data;
  },
  logout: async (): Promise<void> => {
    const storedRefresh = await getRefreshToken();
    try {
      await mobileApiClient.post("/auth/logout", { refresh_token: storedRefresh });
    } finally {
      await clearAllTokens();
    }
  },
  me: async (): Promise<User> => {
    const { data } = await mobileApiClient.get<User>("/auth/me");
    return data;
  },
  forgotPassword: async (email: string): Promise<ForgotPasswordResponse> => {
    const { data } = await mobileApiClient.post<ForgotPasswordResponse>("/auth/forgot-password", {
      email,
    });
    return data;
  },
  resetPassword: async (token: string, new_password: string): Promise<{ message: string }> => {
    const { data } = await mobileApiClient.post<{ message: string }>("/auth/reset-password", {
      token,
      new_password,
    });
    return data;
  },
};

export const mobileAcademicsApi = {
  getBoards: async (): Promise<EducationBoard[]> => {
    const { data } = await mobileApiClient.get<EducationBoard[]>("/academics/boards");
    return data;
  },
  getClasses: async (): Promise<AcademicClass[]> => {
    const { data } = await mobileApiClient.get<AcademicClass[]>("/academics/classes");
    return data;
  },
  getSessions: async (): Promise<AcademicSession[]> => {
    const { data } = await mobileApiClient.get<AcademicSession[]>("/academics/sessions");
    return data;
  },
  getSubjects: async (params: { class_id?: string; board_id?: string }): Promise<Subject[]> => {
    const { data } = await mobileApiClient.get<Subject[]>("/academics/subjects", { params });
    return data;
  },
};

export const mobileStudentsApi = {
  completeOnboarding: async (payload: StudentOnboardingRequest): Promise<StudentProfile> => {
    const { data } = await mobileApiClient.post<StudentProfile>("/students/onboarding", payload);
    return data;
  },
  getProfile: async (): Promise<StudentProfile> => {
    const { data } = await mobileApiClient.get<StudentProfile>("/students/profile");
    return data;
  },
  updateProfile: async (payload: StudentProfileUpdateRequest): Promise<StudentProfile> => {
    const { data } = await mobileApiClient.put<StudentProfile>("/students/profile", payload);
    return data;
  },
  getDashboard: async (): Promise<StudentDashboardData> => {
    const { data } = await mobileApiClient.get<StudentDashboardData>("/students/dashboard");
    return data;
  },
  getSubjects: async (): Promise<Subject[]> => {
    const { data } = await mobileApiClient.get<Subject[]>("/students/subjects");
    return data;
  },
};
