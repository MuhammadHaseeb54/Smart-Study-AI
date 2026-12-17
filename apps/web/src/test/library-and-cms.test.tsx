import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AdminContentReviewPage from "@/app/admin/content/review/page";
import StudentLibraryPage from "@/app/dashboard/library/page";
import { academicsApi } from "@/lib/api-client";
import { contentApi } from "@/lib/content-api";
import { useAuthStore } from "@/store/auth-store";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
  usePathname: () => "/dashboard/library",
  useSearchParams: () => new URLSearchParams(),
}));

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  return {
    ...actual,
    academicsApi: {
      getBoards: vi.fn(),
      getClasses: vi.fn(),
      getSessions: vi.fn(),
      getSubjects: vi.fn(),
    },
  };
});

vi.mock("@/lib/content-api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/content-api")>();
  return {
    ...actual,
    contentApi: {
      ...actual.contentApi,
      getLibraryOverview: vi.fn(),
      searchLibrary: vi.fn(),
      listBookmarks: vi.fn(),
      addBookmark: vi.fn(),
      removeBookmark: vi.fn(),
      getAdminPendingReview: vi.fn(),
      transitionResource: vi.fn(),
    },
  };
});

describe("Phase 2 Web Student Digital Library & Admin Content Review", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders Student Digital Library with profile-scoped subject cards and bookmarks toggle", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      initialized: true,
      isLoading: false,
      user: {
        id: "stu-1",
        full_name: "Fatima Zahra",
        email: "fatima@example.com",
        role: "student",
        is_active: true,
        is_verified: false,
        onboarding_completed: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    vi.mocked(academicsApi.getBoards).mockResolvedValue([
      { id: "brd-1", name: "BISE Lahore", code: "BISE_LHR", authority_type: "BISE", is_active: true },
    ]);
    vi.mocked(academicsApi.getClasses).mockResolvedValue([
      { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
    ]);
    vi.mocked(academicsApi.getSessions).mockResolvedValue([
      { id: "ses-1", name: "2026-2027", start_date: null, end_date: null, is_active: true },
    ]);
    vi.mocked(academicsApi.getSubjects).mockResolvedValue([
      { id: "sub-m", class_id: "cls-9", board_id: null, name: "Mathematics", code: "MTH-9", is_active: true },
    ]);
    vi.mocked(contentApi.getLibraryOverview).mockResolvedValue({
      student_first_name: "Fatima",
      board: { id: "brd-1", name: "BISE Lahore", code: "BISE_LHR", authority_type: "BISE", is_active: true },
      academic_class: { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
      academic_session: { id: "ses-1", name: "2026-2027", start_date: null, end_date: null, is_active: true },
      subject_cards: [
        {
          subject_id: "sub-m",
          subject_name: "Mathematics",
          subject_code: "MTH-9",
          books_count: 1,
          materials_count: 2,
          past_papers_count: 3,
          model_papers_count: 1,
          pairing_schemes_count: 1,
        },
      ],
      featured_books: [],
      recent_resources: [],
      bookmarks_count: 0,
    });
    vi.mocked(contentApi.searchLibrary).mockResolvedValue({
      items: [
        {
          resource_type: "book",
          id: "book-1",
          title: "Mathematics Textbook",
          subtitle: "2026 Edition • PCTB",
          board_id: "brd-1",
          board_name: "BISE Lahore",
          class_id: "cls-9",
          class_name: "Class 9",
          subject_id: "sub-m",
          subject_name: "Mathematics",
          language: "english",
          file_url: "/api/v1/books/book-1/file",
          download_allowed: true,
          published_at: "2026-01-01T00:00:00Z",
          is_bookmarked: false,
          bookmark_id: null,
        },
      ],
      total: 1,
      page: 1,
      page_size: 12,
      total_pages: 1,
    });
    vi.mocked(contentApi.addBookmark).mockResolvedValue({
      id: "bm-1",
      resource_type: "book",
      resource_id: "book-1",
      title: "Mathematics Textbook",
      subtitle: "2026 Edition",
      subject_name: "Mathematics",
      board_name: "BISE Lahore",
      class_name: "Class 9",
      language: "english",
      file_url: "/api/v1/books/book-1/file",
      download_allowed: true,
      created_at: "2026-01-01T00:00:00Z",
    });

    render(<StudentLibraryPage />);

    expect(await screen.findByText(/Fatima's Digital Library/i)).toBeInTheDocument();
    expect(await screen.findByText("Mathematics Textbook")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /bookmark resource/i }));
    await waitFor(() => {
      expect(contentApi.addBookmark).toHaveBeenCalledWith("book", "book-1");
    });
  });

  it("allows Admin to verify and publish pending resources in Content Review", async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      initialized: true,
      isLoading: false,
      user: {
        id: "adm-1",
        full_name: "SmartStudy Admin",
        email: "admin@smartstudy.pk",
        role: "admin",
        is_active: true,
        is_verified: true,
        onboarding_completed: false,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });

    vi.mocked(contentApi.getAdminPendingReview).mockResolvedValue([
      {
        resource_type: "book",
        id: "book-draft-1",
        title: "Physics Class 9 Draft",
        board_name: "BISE Lahore",
        class_name: "Class 9",
        subject_name: "Physics",
        session_name: "2026-2027",
        language: "english",
        status: "pending_review",
        source_name: "PCTB",
        copyright_status: "official_open",
        attribution: "PCTB Official",
        file_url: "/api/v1/books/book-draft-1/file",
        uploaded_by_name: "SmartStudy Admin",
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
        published_at: null,
      },
    ]);
    vi.mocked(contentApi.transitionResource).mockResolvedValue();

    render(<AdminContentReviewPage />);

    expect(await screen.findByText("Physics Class 9 Draft")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /verify & publish/i }));

    await waitFor(() => {
      expect(contentApi.transitionResource).toHaveBeenCalledWith(
        "book",
        "book-draft-1",
        "publish"
      );
    });
  });
});
