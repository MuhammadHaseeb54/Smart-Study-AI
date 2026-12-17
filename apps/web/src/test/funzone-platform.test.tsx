import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LabelDiagramGame } from "@/components/funzone/games/label-diagram-game";
import { MemoryMatchGame } from "@/components/funzone/games/memory-match-game";
import { ScienceLabGame } from "@/components/funzone/games/science-lab-game";
import { WordHuntGame } from "@/components/funzone/games/word-hunt-game";
import { SharedGameShell } from "@/components/funzone/shared-game-shell";
import type { FunZoneSessionState } from "@/lib/funzone-api";

function makeSession(overrides: Partial<FunZoneSessionState>): FunZoneSessionState {
  return {
    session_id: "sess-1",
    activity_slug: "memory_match",
    title: "Physics Laws & Core Formulas",
    status: "in_progress",
    student_medium: "english",
    interface_language: "english",
    content_language: "english",
    difficulty: "easy",
    is_timed: false,
    time_limit_seconds: null,
    remaining_seconds: null,
    time_taken_seconds: 12,
    score: 20,
    max_score: 80,
    accuracy: 25,
    stars_earned: 0,
    points_awarded: 0,
    hints_used: 0,
    max_hints: 3,
    current_stage: 1,
    total_stages: 4,
    is_general_brain_game: false,
    source_reference: "Punjab Textbook Board — Physics",
    source_book_id: null,
    source_chapter_id: null,
    source_page: null,
    started_at: new Date().toISOString(),
    ended_at: null,
    game_state: {},
    progress_state: {},
    summary: null,
    ...overrides,
  };
}

describe("FunZone Interactive Games, Urdu RTL & Diagram Positioning", () => {
  it("renders SharedGameShell in Urdu RTL when Urdu UI is active while preserving content language badge", () => {
    const session = makeSession({
      title: "فزکس کے قوانین",
      student_medium: "urdu",
      interface_language: "urdu",
      content_language: "urdu",
    });

    const { container } = render(
      <SharedGameShell
        session={session}
        uiLang="urdu"
        elapsedSeconds={45}
        remainingSeconds={null}
        paused={false}
        hintText="نیوٹن کا دوسرا قانون F = ma"
        completedResult={null}
        onRequestHint={vi.fn()}
      >
        <div>Game Content</div>
      </SharedGameShell>
    );

    const rootRtl = container.querySelector('[dir="rtl"]');
    expect(rootRtl).not.toBeNull();
    expect(screen.getByText("فزکس کے قوانین")).toBeInTheDocument();
    expect(screen.getByText("نیوٹن کا دوسرا قانون F = ma")).toBeInTheDocument();
  });

  it("renders Urdu Word Hunt grid with RTL wrapper and tap-to-select letters", () => {
    const submitMock = vi.fn().mockResolvedValue(null);
    const session = makeSession({
      activity_slug: "word_hunt",
      title: "سائنس کے الفاظ",
      student_medium: "urdu",
      content_language: "urdu",
      game_state: {
        size: 3,
        is_rtl: true,
        grid: [
          ["ق", "و", "ت"],
          ["ا", "ب", "پ"],
          ["خ", "ل", "ی"],
        ],
        words: [{ id: "w1", word: "قوت", clue: "Force", found: false, coords: [] }],
      },
      progress_state: { found_word_ids: [], found_cells: {} },
    });

    const { container } = render(
      <WordHuntGame
        session={session}
        onSubmitEvent={submitMock}
        onAllComplete={vi.fn()}
      />
    );

    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
    expect(screen.getByText("قوت")).toBeInTheDocument();
    fireEvent.click(screen.getByText("ق"));
    fireEvent.click(screen.getByText("ت"));
    expect(submitMock).toHaveBeenCalledWith(
      "word_found",
      expect.objectContaining({ word: "قوت" }),
      expect.any(String)
    );
  });

  it("renders Label the Diagram with normalized percentage coordinates and tap-to-place interaction", () => {
    const submitMock = vi.fn().mockResolvedValue(null);
    const session = makeSession({
      activity_slug: "label_diagram",
      title: "Structure of a Plant Cell",
      game_state: {
        diagram_key: "plant_cell",
        markers: [
          { id: "m1", number: 1, x: 14, y: 24 },
          { id: "m3", number: 3, x: 28, y: 44 },
        ],
        label_tray: [
          { label_id: "m1", text: "Cell Wall" },
          { label_id: "m3", text: "Nucleus" },
        ],
      },
      progress_state: { placements: {}, checked: false },
    });

    render(
      <LabelDiagramGame
        session={session}
        onSubmitEvent={submitMock}
        onAllComplete={vi.fn()}
      />
    );

    // Tap label in tray, then tap marker #1
    fireEvent.click(screen.getByText("Cell Wall"));
    const markerButtons = screen.getAllByText("#1");
    fireEvent.click(markerButtons[0]);

    expect(submitMock).toHaveBeenCalledWith(
      "diagram_label",
      { marker_id: "m1", label_id: "m1" },
      expect.any(String)
    );
  });

  it("renders Memory Match face-down cards and flips on click", () => {
    const submitMock = vi.fn().mockResolvedValue(null);
    const session = makeSession({
      activity_slug: "memory_match",
      game_state: {
        cards: [
          { card_id: "p1_L", side: "left", text: "Ohm's Law" },
          { card_id: "p1_R", side: "right", text: "V = IR" },
        ],
      },
      progress_state: { matched_card_ids: [], matched_pair_ids: [], attempts: 0 },
    });

    render(
      <MemoryMatchGame
        session={session}
        onSubmitEvent={submitMock}
        onAllComplete={vi.fn()}
      />
    );

    const buttons = screen.getAllByRole("button");
    fireEvent.click(buttons[0]);
    expect(screen.getByText("Ohm's Law")).toBeInTheDocument();
  });

  it("renders Virtual Science Lab Circuit Builder and triggers simulation_step when switch toggled", () => {
    const submitMock = vi.fn().mockResolvedValue(null);
    const session = makeSession({
      activity_slug: "science_lab",
      title: "Circuit Builder",
      game_state: {
        experiment_key: "circuit_builder",
        objectives: ["Close the switch."],
        assessment: { prompt: "What is I?", options: ["2 A", "3 A"] },
      },
      progress_state: {
        controls: { voltage: 6, resistance: 3, switch_closed: false },
        simulation: {
          voltage_v: 6,
          resistance_ohm: 3,
          current_a: 0,
          power_w: 0,
          switch_closed: false,
          bulb_brightness_pct: 0,
          observation_en: "Circuit OPEN",
        },
      },
    });

    render(
      <ScienceLabGame
        session={session}
        onSubmitEvent={submitMock}
        onAllComplete={vi.fn()}
      />
    );

    fireEvent.click(screen.getByText("OPEN (OFF)"));
    expect(submitMock).toHaveBeenCalledWith(
      "simulation_step",
      { controls: { voltage: 6, resistance: 3, switch_closed: true } },
      expect.any(String)
    );
  });
});
