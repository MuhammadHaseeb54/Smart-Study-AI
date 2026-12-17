import * as FileSystem from "expo-file-system";
import * as Sharing from "expo-sharing";
import * as WebBrowser from "expo-web-browser";
import { Platform } from "react-native";
import type {
  BookItem,
  BookmarkItem,
  ChapterItem,
  ContentLanguage,
  LearningMaterialItem,
  LibraryResourceSummary,
  ModelPaperItem,
  PaginatedResponse,
  PairingSchemeItem,
  PastPaperItem,
  ResourceType,
  StudentLibraryOverview,
} from "@smartstudy/shared-types";

import { MOBILE_API_BASE_URL, mobileApiClient } from "@/lib/api-client";
import { getAccessToken } from "@/lib/token-storage";

export function resolveMobileAssetUrl(relativePath: string): string {
  if (/^https?:\/\//i.test(relativePath)) return relativePath;
  const origin = MOBILE_API_BASE_URL.replace(/\/api\/v1\/?$/, "");
  return `${origin}${relativePath.startsWith("/") ? "" : "/"}${relativePath}`;
}

function getCacheFileUri(resourceId: string): string {
  const baseDir = FileSystem.cacheDirectory ?? FileSystem.documentDirectory ?? "";
  return `${baseDir}smartstudy_doc_${resourceId.replace(/[^a-zA-Z0-9_-]/g, "")}.pdf`;
}

export async function isPdfDownloadedLocally(resourceId: string): Promise<boolean> {
  if (Platform.OS === "web") return false;
  try {
    const info = await FileSystem.getInfoAsync(getCacheFileUri(resourceId));
    return Boolean(info.exists && !info.isDirectory && (info.size ?? 0) > 0);
  } catch {
    return false;
  }
}

export async function downloadAndOpenPdf(params: {
  resourceId: string;
  fileUrl: string;
  downloadAllowed: boolean;
  onProgress?: (percent: number) => void;
}): Promise<{ localUri: string | null; downloaded: boolean }> {
  const fullUrl = resolveMobileAssetUrl(params.fileUrl);
  const accessToken = getAccessToken();

  if (Platform.OS === "web") {
    await WebBrowser.openBrowserAsync(fullUrl);
    return { localUri: null, downloaded: false };
  }

  const targetUri = getCacheFileUri(params.resourceId);
  const existing = await FileSystem.getInfoAsync(targetUri);

  let finalUri = targetUri;
  if (!existing.exists || (existing.size ?? 0) === 0) {
    const headers: Record<string, string> = {};
    if (accessToken) {
      headers.Authorization = `Bearer ${accessToken}`;
    }
    const downloadUrl = params.downloadAllowed ? `${fullUrl}?download=1` : fullUrl;
    const downloadTask = FileSystem.createDownloadResumable(
      downloadUrl,
      targetUri,
      { headers },
      (progress) => {
        if (params.onProgress && progress.totalBytesExpectedToWrite > 0) {
          const pct = Math.round(
            (progress.totalBytesWritten / progress.totalBytesExpectedToWrite) * 100
          );
          params.onProgress(Math.min(100, Math.max(0, pct)));
        }
      }
    );

    const result = await downloadTask.downloadAsync();
    if (!result || result.status !== 200) {
      try {
        await FileSystem.deleteAsync(targetUri, { idempotent: true });
      } catch {
        // ignore cleanup error
      }
      throw new Error(
        result?.status === 403
          ? "Download is restricted for this resource."
          : "Unable to download PDF. Please check your connection."
      );
    }
    finalUri = result.uri;
  } else {
    params.onProgress?.(100);
  }

  const canShare = await Sharing.isAvailableAsync();
  if (canShare) {
    await Sharing.shareAsync(finalUri, {
      mimeType: "application/pdf",
      UTI: "com.adobe.pdf",
    });
  } else {
    await WebBrowser.openBrowserAsync(fullUrl);
  }

  return { localUri: finalUri, downloaded: true };
}

export const mobileContentApi = {
  getLibraryOverview: async (): Promise<StudentLibraryOverview> => {
    const { data } = await mobileApiClient.get<StudentLibraryOverview>("/library/overview");
    return data;
  },
  searchLibrary: async (params?: {
    search?: string;
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    language?: ContentLanguage;
    resource_type?: ResourceType;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<LibraryResourceSummary>> => {
    const { data } = await mobileApiClient.get<PaginatedResponse<LibraryResourceSummary>>(
      "/library/search",
      { params }
    );
    return data;
  },
  getBook: async (bookId: string): Promise<BookItem> => {
    const { data } = await mobileApiClient.get<BookItem>(`/books/${bookId}`);
    return data;
  },
  getBookChapters: async (bookId: string): Promise<ChapterItem[]> => {
    const { data } = await mobileApiClient.get<ChapterItem[]>(`/books/${bookId}/chapters`);
    return data;
  },
  listMaterials: async (params?: {
    book_id?: string;
    subject_id?: string;
    board_id?: string;
    class_id?: string;
  }): Promise<PaginatedResponse<LearningMaterialItem>> => {
    const { data } = await mobileApiClient.get<PaginatedResponse<LearningMaterialItem>>(
      "/learning-materials",
      { params }
    );
    return data;
  },
  listPastPapers: async (params?: {
    board_id?: string;
    class_id?: string;
    subject_id?: string;
    exam_year?: number;
  }): Promise<PaginatedResponse<PastPaperItem>> => {
    const { data } = await mobileApiClient.get<PaginatedResponse<PastPaperItem>>("/past-papers", {
      params,
    });
    return data;
  },
  listModelPapers: async (params?: {
    board_id?: string;
    class_id?: string;
    subject_id?: string;
  }): Promise<PaginatedResponse<ModelPaperItem>> => {
    const { data } = await mobileApiClient.get<PaginatedResponse<ModelPaperItem>>("/model-papers", {
      params,
    });
    return data;
  },
  listPairingSchemes: async (params?: {
    board_id?: string;
    class_id?: string;
    subject_id?: string;
  }): Promise<PaginatedResponse<PairingSchemeItem>> => {
    const { data } = await mobileApiClient.get<PaginatedResponse<PairingSchemeItem>>(
      "/pairing-schemes",
      { params }
    );
    return data;
  },
  listBookmarks: async (): Promise<BookmarkItem[]> => {
    const { data } = await mobileApiClient.get<BookmarkItem[]>("/bookmarks");
    return data;
  },
  addBookmark: async (resourceType: ResourceType, resourceId: string): Promise<BookmarkItem> => {
    const { data } = await mobileApiClient.post<BookmarkItem>("/bookmarks", {
      resource_type: resourceType,
      resource_id: resourceId,
    });
    return data;
  },
  removeBookmark: async (bookmarkId: string): Promise<void> => {
    await mobileApiClient.delete(`/bookmarks/${bookmarkId}`);
  },
};
