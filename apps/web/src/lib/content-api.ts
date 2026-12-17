import type {
  AdminContentCoverageAnalytics,
  AdminContentStatistics,
  AdminContentSummaryItem,
  AdminRecentContentResponse,
  BookItem,
  BookmarkItem,
  BulkImportResponse,
  ChapterItem,
  ContentLanguage,
  ContentStatus,
  ExamType,
  LearningMaterialItem,
  LibraryResourceSummary,
  MaterialType,
  ModelPaperItem,
  PaginatedResponse,
  PairingSchemeItem,
  PaperType,
  PastPaperItem,
  ResourceType,
  StudentLibraryOverview,
} from "@smartstudy/shared-types";

import { API_BASE_URL, apiClient } from "@/lib/api-client";

export function resolveBackendAssetUrl(relativePath: string): string {
  if (/^https?:\/\//i.test(relativePath)) return relativePath;
  const origin = API_BASE_URL.replace(/\/api\/v1\/?$/, "");
  return `${origin}${relativePath.startsWith("/") ? "" : "/"}${relativePath}`;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatContentStatus(status: ContentStatus): string {
  switch (status) {
    case "draft":
      return "Draft";
    case "pending_review":
      return "Pending Review";
    case "published":
      return "Published";
    case "archived":
      return "Archived";
  }
}

export function formatMaterialType(type: MaterialType): string {
  return type
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatResourceType(type: ResourceType): string {
  switch (type) {
    case "book":
      return "Textbook";
    case "learning_material":
      return "Learning Material";
    case "past_paper":
      return "Past Paper";
    case "model_paper":
      return "Model Paper";
    case "pairing_scheme":
      return "Pairing Scheme";
  }
}

export const contentApi = {
  // --- Books ---
  listBooks: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    academic_session_id?: string;
    language?: ContentLanguage;
    status?: ContentStatus;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<BookItem>> => {
    const { data } = await apiClient.get<PaginatedResponse<BookItem>>("/books", { params });
    return data;
  },
  getBook: async (bookId: string): Promise<BookItem> => {
    const { data } = await apiClient.get<BookItem>(`/books/${bookId}`);
    return data;
  },
  getBookChapters: async (bookId: string): Promise<ChapterItem[]> => {
    const { data } = await apiClient.get<ChapterItem[]>(`/books/${bookId}/chapters`);
    return data;
  },
  createBook: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<BookItem> => {
    const { data } = await apiClient.post<BookItem>("/admin/books", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  updateBook: async (
    bookId: string,
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<BookItem> => {
    const { data } = await apiClient.patch<BookItem>(`/admin/books/${bookId}`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  submitBookReview: async (bookId: string): Promise<BookItem> => {
    const { data } = await apiClient.post<BookItem>(`/admin/books/${bookId}/submit-review`);
    return data;
  },
  publishBook: async (bookId: string): Promise<BookItem> => {
    const { data } = await apiClient.post<BookItem>(`/admin/books/${bookId}/publish`);
    return data;
  },
  archiveBook: async (bookId: string): Promise<BookItem> => {
    const { data } = await apiClient.post<BookItem>(`/admin/books/${bookId}/archive`);
    return data;
  },
  deleteBook: async (bookId: string): Promise<void> => {
    await apiClient.delete(`/admin/books/${bookId}`);
  },

  // --- Chapters ---
  listChapters: async (params?: { book_id?: string; search?: string }): Promise<ChapterItem[]> => {
    const { data } = await apiClient.get<ChapterItem[]>("/chapters", { params });
    return data;
  },
  createChapter: async (payload: {
    book_id: string;
    title: string;
    chapter_number: string;
    description?: string | null;
    start_page?: number | null;
    end_page?: number | null;
    display_order?: number;
    is_active?: boolean;
  }): Promise<ChapterItem> => {
    const { data } = await apiClient.post<ChapterItem>("/admin/chapters", payload);
    return data;
  },
  updateChapter: async (
    chapterId: string,
    payload: Partial<{
      title: string;
      chapter_number: string;
      description: string | null;
      start_page: number | null;
      end_page: number | null;
      display_order: number;
      is_active: boolean;
    }>
  ): Promise<ChapterItem> => {
    const { data } = await apiClient.patch<ChapterItem>(`/admin/chapters/${chapterId}`, payload);
    return data;
  },
  reorderChapters: async (
    bookId: string,
    items: Array<{ chapter_id: string; display_order: number }>
  ): Promise<ChapterItem[]> => {
    const { data } = await apiClient.patch<ChapterItem[]>("/admin/chapters/reorder", {
      book_id: bookId,
      items,
    });
    return data;
  },
  deleteChapter: async (chapterId: string, force = false): Promise<void> => {
    await apiClient.delete(`/admin/chapters/${chapterId}`, { params: { force } });
  },

  // --- Learning Materials ---
  listMaterials: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    chapter_id?: string;
    book_id?: string;
    academic_session_id?: string;
    material_type?: MaterialType;
    language?: ContentLanguage;
    status?: ContentStatus;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<LearningMaterialItem>> => {
    const { data } = await apiClient.get<PaginatedResponse<LearningMaterialItem>>(
      "/learning-materials",
      { params }
    );
    return data;
  },
  createMaterial: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<LearningMaterialItem> => {
    const { data } = await apiClient.post<LearningMaterialItem>(
      "/admin/learning-materials",
      formData,
      {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 120000,
        onUploadProgress: (evt) => {
          if (onUploadProgress && evt.total) {
            onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
      }
    );
    return data;
  },
  updateMaterial: async (id: string, formData: FormData): Promise<LearningMaterialItem> => {
    const { data } = await apiClient.patch<LearningMaterialItem>(
      `/admin/learning-materials/${id}`,
      formData,
      { headers: { "Content-Type": "multipart/form-data" }, timeout: 120000 }
    );
    return data;
  },
  submitMaterialReview: async (id: string): Promise<LearningMaterialItem> => {
    const { data } = await apiClient.post<LearningMaterialItem>(
      `/admin/learning-materials/${id}/submit-review`
    );
    return data;
  },
  publishMaterial: async (id: string): Promise<LearningMaterialItem> => {
    const { data } = await apiClient.post<LearningMaterialItem>(
      `/admin/learning-materials/${id}/publish`
    );
    return data;
  },
  archiveMaterial: async (id: string): Promise<LearningMaterialItem> => {
    const { data } = await apiClient.post<LearningMaterialItem>(
      `/admin/learning-materials/${id}/archive`
    );
    return data;
  },
  deleteMaterial: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/learning-materials/${id}`);
  },

  // --- Past Papers ---
  listPastPapers: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    exam_year?: number;
    exam_type?: ExamType;
    paper_type?: PaperType;
    language?: ContentLanguage;
    status?: ContentStatus;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<PastPaperItem>> => {
    const { data } = await apiClient.get<PaginatedResponse<PastPaperItem>>("/past-papers", {
      params,
    });
    return data;
  },
  createPastPaper: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<PastPaperItem> => {
    const { data } = await apiClient.post<PastPaperItem>("/admin/past-papers", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  updatePastPaper: async (id: string, formData: FormData): Promise<PastPaperItem> => {
    const { data } = await apiClient.patch<PastPaperItem>(`/admin/past-papers/${id}`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
    });
    return data;
  },
  submitPastPaperReview: async (id: string): Promise<PastPaperItem> => {
    const { data } = await apiClient.post<PastPaperItem>(
      `/admin/past-papers/${id}/submit-review`
    );
    return data;
  },
  publishPastPaper: async (id: string): Promise<PastPaperItem> => {
    const { data } = await apiClient.post<PastPaperItem>(`/admin/past-papers/${id}/publish`);
    return data;
  },
  archivePastPaper: async (id: string): Promise<PastPaperItem> => {
    const { data } = await apiClient.post<PastPaperItem>(`/admin/past-papers/${id}/archive`);
    return data;
  },
  deletePastPaper: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/past-papers/${id}`);
  },

  // --- Model Papers ---
  listModelPapers: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    academic_session_id?: string;
    paper_type?: PaperType;
    language?: ContentLanguage;
    status?: ContentStatus;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ModelPaperItem>> => {
    const { data } = await apiClient.get<PaginatedResponse<ModelPaperItem>>("/model-papers", {
      params,
    });
    return data;
  },
  createModelPaper: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<ModelPaperItem> => {
    const { data } = await apiClient.post<ModelPaperItem>("/admin/model-papers", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  updateModelPaper: async (id: string, formData: FormData): Promise<ModelPaperItem> => {
    const { data } = await apiClient.patch<ModelPaperItem>(`/admin/model-papers/${id}`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
    });
    return data;
  },
  submitModelPaperReview: async (id: string): Promise<ModelPaperItem> => {
    const { data } = await apiClient.post<ModelPaperItem>(
      `/admin/model-papers/${id}/submit-review`
    );
    return data;
  },
  publishModelPaper: async (id: string): Promise<ModelPaperItem> => {
    const { data } = await apiClient.post<ModelPaperItem>(`/admin/model-papers/${id}/publish`);
    return data;
  },
  archiveModelPaper: async (id: string): Promise<ModelPaperItem> => {
    const { data } = await apiClient.post<ModelPaperItem>(`/admin/model-papers/${id}/archive`);
    return data;
  },
  deleteModelPaper: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/model-papers/${id}`);
  },

  // --- Pairing Schemes ---
  listPairingSchemes: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    academic_session_id?: string;
    scheme_year?: number;
    language?: ContentLanguage;
    status?: ContentStatus;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<PairingSchemeItem>> => {
    const { data } = await apiClient.get<PaginatedResponse<PairingSchemeItem>>(
      "/pairing-schemes",
      { params }
    );
    return data;
  },
  createPairingScheme: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<PairingSchemeItem> => {
    const { data } = await apiClient.post<PairingSchemeItem>("/admin/pairing-schemes", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    });
    return data;
  },
  updatePairingScheme: async (id: string, formData: FormData): Promise<PairingSchemeItem> => {
    const { data } = await apiClient.patch<PairingSchemeItem>(
      `/admin/pairing-schemes/${id}`,
      formData,
      { headers: { "Content-Type": "multipart/form-data" }, timeout: 120000 }
    );
    return data;
  },
  submitPairingSchemeReview: async (id: string): Promise<PairingSchemeItem> => {
    const { data } = await apiClient.post<PairingSchemeItem>(
      `/admin/pairing-schemes/${id}/submit-review`
    );
    return data;
  },
  publishPairingScheme: async (id: string): Promise<PairingSchemeItem> => {
    const { data } = await apiClient.post<PairingSchemeItem>(
      `/admin/pairing-schemes/${id}/publish`
    );
    return data;
  },
  archivePairingScheme: async (id: string): Promise<PairingSchemeItem> => {
    const { data } = await apiClient.post<PairingSchemeItem>(
      `/admin/pairing-schemes/${id}/archive`
    );
    return data;
  },
  deletePairingScheme: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/pairing-schemes/${id}`);
  },

  // --- Generic Lifecycle Helper for Content Review Queue ---
  transitionResource: async (
    resourceType: ResourceType,
    id: string,
    action: "submit-review" | "publish" | "archive"
  ): Promise<void> => {
    const baseMap: Record<ResourceType, string> = {
      book: "/admin/books",
      learning_material: "/admin/learning-materials",
      past_paper: "/admin/past-papers",
      model_paper: "/admin/model-papers",
      pairing_scheme: "/admin/pairing-schemes",
    };
    await apiClient.post(`${baseMap[resourceType]}/${id}/${action}`);
  },

  // --- Student Library & Bookmarks ---
  getLibraryOverview: async (): Promise<StudentLibraryOverview> => {
    const { data } = await apiClient.get<StudentLibraryOverview>("/library/overview");
    return data;
  },
  searchLibrary: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    academic_session_id?: string;
    language?: ContentLanguage;
    resource_type?: ResourceType;
    exam_year?: number;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<LibraryResourceSummary>> => {
    const { data } = await apiClient.get<PaginatedResponse<LibraryResourceSummary>>(
      "/library/search",
      { params }
    );
    return data;
  },
  listBookmarks: async (): Promise<BookmarkItem[]> => {
    const { data } = await apiClient.get<BookmarkItem[]>("/bookmarks");
    return data;
  },
  addBookmark: async (resourceType: ResourceType, resourceId: string): Promise<BookmarkItem> => {
    const { data } = await apiClient.post<BookmarkItem>("/bookmarks", {
      resource_type: resourceType,
      resource_id: resourceId,
    });
    return data;
  },
  removeBookmark: async (bookmarkId: string): Promise<void> => {
    await apiClient.delete(`/bookmarks/${bookmarkId}`);
  },

  // --- Admin Content Analytics ---
  getAdminContentStatistics: async (): Promise<AdminContentStatistics> => {
    const { data } = await apiClient.get<AdminContentStatistics>("/admin/content/statistics");
    return data;
  },
  getAdminRecentContent: async (): Promise<AdminRecentContentResponse> => {
    const { data } = await apiClient.get<AdminRecentContentResponse>("/admin/content/recent");
    return data;
  },
  getAdminPendingReview: async (includeDrafts = true): Promise<AdminContentSummaryItem[]> => {
    const { data } = await apiClient.get<AdminContentSummaryItem[]>(
      "/admin/content/pending-review",
      { params: { include_drafts: includeDrafts } }
    );
    return data;
  },
  getImportTemplateUrl: (): string => resolveBackendAssetUrl("/admin/content/import-template"),
  bulkImportContent: async (
    formData: FormData,
    onUploadProgress?: (percent: number) => void
  ): Promise<BulkImportResponse> => {
    const { data } = await apiClient.post<BulkImportResponse>(
      "/admin/content/bulk-import",
      formData,
      {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 180000,
        onUploadProgress: (evt) => {
          if (onUploadProgress && evt.total) {
            onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
      }
    );
    return data;
  },
  getCoverageAnalytics: async (params?: {
    board_id?: string;
    class_id?: string;
  }): Promise<AdminContentCoverageAnalytics> => {
    const { data } = await apiClient.get<AdminContentCoverageAnalytics>(
      "/admin/content/coverage-analytics",
      { params }
    );
    return data;
  },
};
