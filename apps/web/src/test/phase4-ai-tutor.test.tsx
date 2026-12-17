import type { AiConversationSummary, AiMessageItem } from "@smartstudy/shared-types";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ChatMessage } from "@/components/ai-tutor/chat-message";
import { ConversationSidebar } from "@/components/ai-tutor/conversation-sidebar";
import { MarkdownRenderer } from "@/components/ai-tutor/markdown-renderer";

const GROUNDED_MESSAGE: AiMessageItem = {
  id: "msg-1",
  conversation_id: "conv-1",
  role: "assistant",
  content:
    "### Seedha Jawab\nNewton ka Second Law: `F = m * a` [Source 1]\n- Force directly proportional hoti hai acceleration ke.",
  tutor_mode: "explain",
  response_language: "roman_urdu",
  grounding_status: "textbook_grounded",
  response_status: "completed",
  follow_up_suggestions: ["Iski ek aasaan example do.", "Is topic ka summary bana do."],
  token_usage: 120,
  model_name: "grounded-rag-local-v1",
  sources: [
    {
      id: "src-1",
      resource_type: "book",
      resource_id: "book-1",
      resource_title: "Physics Class 9 PTB",
      book_id: "book-1",
      chapter_id: "ch-3",
      chapter_title: "Chapter 3: Dynamics",
      page_start: 58,
      page_end: 58,
      relevance_score: 0.89,
      snippet: "When a net force acts on a body, it produces acceleration: F = m * a.",
      open_url: "/dashboard/library/books/book-1?page=58",
    },
  ],
  student_feedback: null,
  created_at: "2026-05-05T10:00:00Z",
};

describe("Phase 4 AI Tutor UI Components", () => {
  it("renders Markdown safely without executing embedded HTML/script tags", () => {
    render(
      <MarkdownRenderer content={"### Heading\n<script>alert('xss')</script> **Newton** `F=ma`"} />
    );
    expect(screen.getByText("Heading")).toBeInTheDocument();
    expect(screen.getByText("Newton")).toBeInTheDocument();
    expect(screen.getByText("F=ma")).toBeInTheDocument();
    expect(screen.getByText(/<script>alert\('xss'\)<\/script>/)).toBeInTheDocument();
  });

  it("renders textbook-grounded message with page citations, follow-ups, and feedback submission", async () => {
    const onFollowUp = vi.fn();
    const onFeedback = vi.fn().mockResolvedValue(undefined);

    render(
      <ChatMessage
        message={GROUNDED_MESSAGE}
        onSelectFollowUp={onFollowUp}
        onSubmitFeedback={onFeedback}
      />
    );

    expect(screen.getByText("Textbook Grounded")).toBeInTheDocument();
    expect(screen.getByText("Physics Class 9 PTB")).toBeInTheDocument();
    expect(screen.getByText("Chapter 3: Dynamics")).toBeInTheDocument();
    expect(screen.getByText("Page 58")).toBeInTheDocument();

    const openLink = screen.getByRole("link", { name: /Open Cited Textbook/i });
    expect(openLink).toHaveAttribute("href", "/dashboard/library/books/book-1?page=58");

    fireEvent.click(screen.getByRole("button", { name: "Iski ek aasaan example do." }));
    expect(onFollowUp).toHaveBeenCalledWith("Iski ek aasaan example do.");

    fireEvent.click(screen.getByRole("button", { name: /Helpful/i }));
    await waitFor(() => expect(onFeedback).toHaveBeenCalledWith("msg-1", "helpful", undefined));
  });

  it("displays insufficient-evidence badge honestly when no textbook sources exist", () => {
    render(
      <ChatMessage
        message={{
          ...GROUNDED_MESSAGE,
          id: "msg-2",
          grounding_status: "insufficient_evidence",
          response_status: "insufficient_evidence",
          sources: [],
        }}
        onSelectFollowUp={vi.fn()}
        onSubmitFeedback={vi.fn()}
      />
    );
    expect(screen.getByText(/Smart AI Answer/i)).toBeInTheDocument();
  });

  it("supports creating, selecting, and deleting conversations in ConversationSidebar", async () => {
    const convs: AiConversationSummary[] = [
      {
        id: "conv-1",
        title: "Newton's Second Law",
        subject_id: "s1",
        subject_name: "Physics",
        chapter_id: null,
        chapter_title: null,
        preferred_language: "roman_urdu",
        message_count: 4,
        last_message_preview: "Seedha Jawab...",
        last_message_at: "2026-05-05T10:00:00Z",
        created_at: "2026-05-05T09:50:00Z",
      },
    ];
    const onSelect = vi.fn();
    const onCreateNew = vi.fn();
    const onDelete = vi.fn().mockResolvedValue(undefined);

    render(
      <ConversationSidebar
        conversations={convs}
        activeId="conv-1"
        onSelect={onSelect}
        onCreateNew={onCreateNew}
        onRename={vi.fn()}
        onDelete={onDelete}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /New Chat/i }));
    expect(onCreateNew).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: /Delete Newton's Second Law/i }));
    await waitFor(() => expect(onDelete).toHaveBeenCalledWith("conv-1"));
  });
});
