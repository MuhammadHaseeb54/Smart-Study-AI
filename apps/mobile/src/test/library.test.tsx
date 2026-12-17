import { fireEvent, render, waitFor } from "@testing-library/react-native";
import React from "react";

import LearnTabScreen from "../../app/(tabs)/learn";
import { mobileContentApi } from "@/lib/content-api";

const mockPush = jest.fn();

jest.mock("expo-router", () => ({
  useRouter: () => ({ push: mockPush, replace: jest.fn(), back: jest.fn() }),
  useLocalSearchParams: () => ({}),
  useFocusEffect: (cb: () => void) => {
    const ReactLib = require("react");
    ReactLib.useEffect(() => {
      cb();
    }, [cb]);
  },
}));

jest.mock("@/lib/content-api", () => {
  const actual = jest.requireActual("@/lib/content-api");
  return {
    ...actual,
    mobileContentApi: {
      getLibraryOverview: jest.fn(),
      searchLibrary: jest.fn(),
      listBookmarks: jest.fn(),
      addBookmark: jest.fn(),
      removeBookmark: jest.fn(),
    },
  };
});

describe("Mobile Digital Learning Library (Learn Tab)", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("loads profile-filtered textbooks and navigates to native Book Detail screen", async () => {
    (mobileContentApi.getLibraryOverview as jest.Mock).mockResolvedValue({
      student_first_name: "Hamza",
      board: { id: "brd-lhr", name: "BISE Lahore", code: "BISE_LHR", authority_type: "BISE", is_active: true },
      academic_class: { id: "cls-9", name: "Class 9", grade_number: 9, is_active: true },
      academic_session: null,
      subject_cards: [
        {
          subject_id: "sub-m",
          subject_name: "Mathematics",
          subject_code: "MTH-9",
          books_count: 1,
          materials_count: 0,
          past_papers_count: 0,
          model_papers_count: 0,
          pairing_schemes_count: 0,
        },
      ],
      featured_books: [],
      recent_resources: [],
      bookmarks_count: 0,
    });
    (mobileContentApi.searchLibrary as jest.Mock).mockResolvedValue({
      items: [
        {
          resource_type: "book",
          id: "book-99",
          title: "Mathematics Textbook Class 9",
          subtitle: "PCTB Official Edition",
          board_id: "brd-lhr",
          board_name: "BISE Lahore",
          class_id: "cls-9",
          class_name: "Class 9",
          subject_id: "sub-m",
          subject_name: "Mathematics",
          language: "english",
          file_url: "/api/v1/books/book-99/file",
          download_allowed: true,
          published_at: "2026-01-01T00:00:00Z",
          is_bookmarked: false,
          bookmark_id: null,
        },
      ],
      total: 1,
      page: 1,
      page_size: 30,
      total_pages: 1,
    });

    const { findByText } = render(<LearnTabScreen />);

    expect(await findByText("Digital Learning Library")).toBeTruthy();
    expect(await findByText("Mathematics Textbook Class 9")).toBeTruthy();

    fireEvent.press(await findByText("Read Textbook & Chapters"));

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith({
        pathname: "/book/[bookId]",
        params: { bookId: "book-99" },
      });
    });
  });
});
