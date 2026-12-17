import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import type {
  AcademicClass,
  AcademicSession,
  AdminDashboardStats,
  AdminStudentSummary,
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

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 45000,
  headers: {
    "Content-Type": "application/json",
    "X-Client-Type": "web",
  },
});

let refreshPromise: Promise<void> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;

export function registerSessionExpiredHandler(handler: () => void): void {
  onSessionExpiredCallback = handler;
}

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const AUTH_NO_REFRESH_PATHS = [
  "/auth/login",
  "/auth/register",
  "/auth/refresh",
  "/auth/logout",
  "/auth/forgot-password",
  "/auth/reset-password",
];

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiErrorPayload>) => {
    const originalRequest = error.config as RetryableRequestConfig | undefined;
    const status = error.response?.status;
    const requestUrl = originalRequest?.url ?? "";

    const shouldSkipRefresh =
      !originalRequest ||
      originalRequest._retry ||
      status !== 401 ||
      AUTH_NO_REFRESH_PATHS.some((path) => requestUrl.includes(path));

    if (shouldSkipRefresh) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      if (!refreshPromise) {
        refreshPromise = apiClient
          .post("/auth/refresh")
          .then(() => undefined)
          .finally(() => {
            refreshPromise = null;
          });
      }
      await refreshPromise;
      return apiClient(originalRequest);
    } catch (refreshError) {
      if (onSessionExpiredCallback) {
        onSessionExpiredCallback();
      }
      return Promise.reject(refreshError);
    }
  }
);

export function getApiErrorMessage(error: unknown, fallback = "Something went wrong. Please try again."): string {
  if (axios.isAxiosError<ApiErrorPayload>(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg).join(". ");
    }
    if (error.response?.data?.message) {
      return error.response.data.message;
    }
    if (error.code === "ERR_NETWORK") {
      return "Unable to connect to the SmartStudy AI server. Please check your connection.";
    }
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}

export const authApi = {
  register: async (payload: RegisterRequest): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/auth/register", payload);
    return data;
  },
  login: async (payload: LoginRequest): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/auth/login", payload);
    return data;
  },
  logout: async (): Promise<void> => {
    await apiClient.post("/auth/logout");
  },
  me: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },
  forgotPassword: async (email: string): Promise<ForgotPasswordResponse> => {
    const { data } = await apiClient.post<ForgotPasswordResponse>("/auth/forgot-password", {
      email,
    });
    return data;
  },
  resetPassword: async (token: string, new_password: string): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>("/auth/reset-password", {
      token,
      new_password,
    });
    return data;
  },
  changePassword: async (
    current_password: string,
    new_password: string
  ): Promise<{ message: string }> => {
    const { data } = await apiClient.post<{ message: string }>("/auth/change-password", {
      current_password,
      new_password,
    });
    return data;
  },
};

export const academicsApi = {
  getBoards: async (): Promise<EducationBoard[]> => {
    const { data } = await apiClient.get<EducationBoard[]>("/academics/boards");
    return data;
  },
  getClasses: async (): Promise<AcademicClass[]> => {
    const { data } = await apiClient.get<AcademicClass[]>("/academics/classes");
    return data;
  },
  getSessions: async (): Promise<AcademicSession[]> => {
    const { data } = await apiClient.get<AcademicSession[]>("/academics/sessions");
    return data;
  },
  getSubjects: async (params: { class_id?: string; board_id?: string }): Promise<Subject[]> => {
    const { data } = await apiClient.get<Subject[]>("/academics/subjects", { params });
    return data;
  },
};

export const studentsApi = {
  completeOnboarding: async (payload: StudentOnboardingRequest): Promise<StudentProfile> => {
    const { data } = await apiClient.post<StudentProfile>("/students/onboarding", payload);
    return data;
  },
  getProfile: async (): Promise<StudentProfile> => {
    const { data } = await apiClient.get<StudentProfile>("/students/profile");
    return data;
  },
  updateProfile: async (payload: StudentProfileUpdateRequest): Promise<StudentProfile> => {
    const { data } = await apiClient.put<StudentProfile>("/students/profile", payload);
    return data;
  },
  getDashboard: async (): Promise<StudentDashboardData> => {
    const { data } = await apiClient.get<StudentDashboardData>("/students/dashboard");
    return data;
  },
  getSubjects: async (): Promise<Subject[]> => {
    const { data } = await apiClient.get<Subject[]>("/students/subjects");
    return data;
  },
};

export const adminApi = {
  getStats: async (): Promise<AdminDashboardStats> => {
    const { data } = await apiClient.get<AdminDashboardStats>("/admin/stats");
    return data;
  },
  getStudents: async (params?: {
    search?: string;
    class_id?: string;
    onboarding_completed?: boolean;
  }): Promise<AdminStudentSummary[]> => {
    const { data } = await apiClient.get<AdminStudentSummary[]>("/admin/students", { params });
    return data;
  },
  updateStudentStatus: async (studentId: string, is_active: boolean): Promise<AdminStudentSummary> => {
    const { data } = await apiClient.patch<AdminStudentSummary>(
      `/admin/students/${studentId}/status`,
      { is_active }
    );
    return data;
  },
  // Boards
  listBoards: async (): Promise<EducationBoard[]> => {
    const { data } = await apiClient.get<EducationBoard[]>("/admin/boards");
    return data;
  },
  createBoard: async (payload: {
    name: string;
    code: string;
    authority_type: string;
    is_active: boolean;
  }): Promise<EducationBoard> => {
    const { data } = await apiClient.post<EducationBoard>("/admin/boards", payload);
    return data;
  },
  updateBoard: async (
    id: string,
    payload: Partial<{ name: string; code: string; authority_type: string; is_active: boolean }>
  ): Promise<EducationBoard> => {
    const { data } = await apiClient.put<EducationBoard>(`/admin/boards/${id}`, payload);
    return data;
  },
  deleteBoard: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/boards/${id}`);
  },
  // Classes
  listClasses: async (): Promise<AcademicClass[]> => {
    const { data } = await apiClient.get<AcademicClass[]>("/admin/classes");
    return data;
  },
  createClass: async (payload: {
    name: string;
    grade_number: number;
    is_active: boolean;
  }): Promise<AcademicClass> => {
    const { data } = await apiClient.post<AcademicClass>("/admin/classes", payload);
    return data;
  },
  updateClass: async (
    id: string,
    payload: Partial<{ name: string; grade_number: number; is_active: boolean }>
  ): Promise<AcademicClass> => {
    const { data } = await apiClient.put<AcademicClass>(`/admin/classes/${id}`, payload);
    return data;
  },
  deleteClass: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/classes/${id}`);
  },
  // Sessions
  listSessions: async (): Promise<AcademicSession[]> => {
    const { data } = await apiClient.get<AcademicSession[]>("/admin/sessions");
    return data;
  },
  createSession: async (payload: {
    name: string;
    start_date: string | null;
    end_date: string | null;
    is_active: boolean;
  }): Promise<AcademicSession> => {
    const { data } = await apiClient.post<AcademicSession>("/admin/sessions", payload);
    return data;
  },
  updateSession: async (
    id: string,
    payload: Partial<{
      name: string;
      start_date: string | null;
      end_date: string | null;
      is_active: boolean;
    }>
  ): Promise<AcademicSession> => {
    const { data } = await apiClient.put<AcademicSession>(`/admin/sessions/${id}`, payload);
    return data;
  },
  deleteSession: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/sessions/${id}`);
  },
  // Subjects
  listSubjects: async (params?: { class_id?: string; board_id?: string }): Promise<Subject[]> => {
    const { data } = await apiClient.get<Subject[]>("/admin/subjects", { params });
    return data;
  },
  createSubject: async (payload: {
    class_id: string;
    board_id: string | null;
    name: string;
    code: string | null;
    is_active: boolean;
  }): Promise<Subject> => {
    const { data } = await apiClient.post<Subject>("/admin/subjects", payload);
    return data;
  },
  updateSubject: async (
    id: string,
    payload: Partial<{
      class_id: string;
      board_id: string | null;
      clear_board_id: boolean;
      name: string;
      code: string | null;
      is_active: boolean;
    }>
  ): Promise<Subject> => {
    const { data } = await apiClient.put<Subject>(`/admin/subjects/${id}`, payload);
    return data;
  },
  deleteSubject: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/subjects/${id}`);
  },
};
