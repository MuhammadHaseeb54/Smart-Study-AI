"use client";

import type {
  FlashcardDeckDetail,
  FlashcardDeckSummary,
  FlashcardItem,
  FlashcardProgressSummary,
  FlashcardRating,
  Subject,
} from "@smartstudy/shared-types";
import { Layers, Plus, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { FlashcardViewer } from "@/components/gamification/flashcard-viewer";
import { StudentShell } from "@/components/layout/student-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function FlashcardsPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [filterSubject, setFilterSubject] = useState("");
  const [decks, setDecks] = useState<FlashcardDeckSummary[]>([]);
  const [progress, setProgress] = useState<FlashcardProgressSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Study Session Queue
  const [studyTitle, setStudyTitle] = useState<string | null>(null);
  const [studyCards, setStudyCards] = useState<FlashcardItem[]>([]);
  const [cardIdx, setCardIdx] = useState(0);
  const [busyReview, setBusyReview] = useState(false);

  // Personal Deck / AI Deck Creator
  const [showPersonalForm, setShowPersonalForm] = useState(false);
  const [personalTitle, setPersonalTitle] = useState("");
  const [personalSubjectId, setPersonalSubjectId] = useState("");
  const [frontText, setFrontText] = useState("");
  const [backText, setBackText] = useState("");
  const [generatingAi, setGeneratingAi] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [profRes, decksRes, progRes] = await Promise.all([
        apiClient.get<{ subjects: Subject[] }>("/students/profile"),
        gamificationApi.listFlashcardDecks({
          subject_id: filterSubject || undefined,
        }),
        gamificationApi.getFlashcardProgress(),
      ]);
      const subs = profRes.data.subjects || [];
      setSubjects(subs);
      if (subs[0]) setPersonalSubjectId((p) => p || subs[0].id);
      setDecks(decksRes);
      setProgress(progRes);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load flashcards."));
    } finally {
      setLoading(false);
    }
  }, [filterSubject]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleOpenDeck = async (deckId: string) => {
    setError(null);
    try {
      const detail: FlashcardDeckDetail = await gamificationApi.getFlashcardDeck(deckId);
      if (detail.cards.length === 0) {
        setError("This deck has no cards yet.");
        return;
      }
      setStudyTitle(detail.title);
      setStudyCards(detail.cards);
      setCardIdx(0);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to open deck."));
    }
  };

  const handleReviewDue = async () => {
    setError(null);
    try {
      const due = await gamificationApi.listDueFlashcards(25);
      if (due.length === 0) {
        setNotice("You are all caught up! No due flashcards right now.");
        return;
      }
      setStudyTitle("Due Spaced-Repetition Queue");
      setStudyCards(due);
      setCardIdx(0);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load due cards."));
    }
  };

  const handleRateCard = async (rating: FlashcardRating) => {
    const card = studyCards[cardIdx];
    if (!card) return;
    setBusyReview(true);
    setError(null);
    try {
      const res = await gamificationApi.reviewFlashcard(card.id, rating);
      setNotice(
        `Saved "${rating}" — next review scheduled in ${
          res.interval_days < 1 ? "soon" : `${res.interval_days} day(s)`
        }${res.points_awarded > 0 ? ` (+${res.points_awarded} pts)` : ""}.`
      );
      if (cardIdx < studyCards.length - 1) {
        setCardIdx((i) => i + 1);
      } else {
        setStudyCards([]);
        setStudyTitle(null);
        await loadData();
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to record flashcard review."));
    } finally {
      setBusyReview(false);
    }
  };

  const handleToggleFavorite = async () => {
    const card = studyCards[cardIdx];
    if (!card) return;
    try {
      const updated = await gamificationApi.toggleFavoriteFlashcard(card.id, !card.is_favorite);
      setStudyCards((prev) => prev.map((c) => (c.id === card.id ? updated : c)));
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to update favorite."));
    }
  };

  const handleCreatePersonal = async () => {
    if (!personalTitle.trim() || !personalSubjectId || !frontText.trim() || !backText.trim()) {
      setError("Enter deck title, subject, front question, and back answer.");
      return;
    }
    setError(null);
    try {
      await gamificationApi.createPersonalDeck({
        title: personalTitle.trim(),
        subject_id: personalSubjectId,
        cards: [{ question: frontText.trim(), answer: backText.trim() }],
      });
      setPersonalTitle("");
      setFrontText("");
      setBackText("");
      setShowPersonalForm(false);
      setNotice("Personal flashcard deck created!");
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create personal deck."));
    }
  };

  const handleGenerateAiDeck = async () => {
    if (!personalSubjectId) {
      setError("Select a subject first.");
      return;
    }
    setGeneratingAi(true);
    setError(null);
    try {
      const created = await gamificationApi.generateAiDeck({
        subject_id: personalSubjectId,
        card_count: 6,
        visibility: "personal",
      });
      setNotice(`Generated "${created.title}" (${created.cards.length} textbook-grounded cards).`);
      await loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to generate textbook flashcards."));
    } finally {
      setGeneratingAi(false);
    }
  };

  return (
    <StudentShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Interactive Flashcards &amp; Spaced Repetition
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Flip cards, rate recall (Again / Difficult / Good / Easy), and review on adaptive
              configurable intervals.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void handleReviewDue()}>
              <Layers className="h-4 w-4" />
              Review Due Cards
            </Button>
            <Button
              variant="outline"
              disabled={generatingAi}
              onClick={() => void handleGenerateAiDeck()}
            >
              <Sparkles className="h-4 w-4" />
              {generatingAi ? "Generating..." : "AI Textbook Deck"}
            </Button>
            <Button variant="outline" onClick={() => setShowPersonalForm((p) => !p)}>
              <Plus className="h-4 w-4" />
              Personal Deck
            </Button>
          </div>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {notice ? <Alert variant="success">{notice}</Alert> : null}

        {progress ? (
          <div className="grid gap-4 lg:grid-cols-[220px_1fr]">
            {/* Page 10 Circular Mastery Ring */}
            {(() => {
              const trackedTotal = Math.max(
                0,
                progress.mastered_count + progress.learning_count
              );
              const masteryPct =
                trackedTotal > 0
                  ? Math.round((progress.mastered_count / trackedTotal) * 100)
                  : 0;
              const radius = 38;
              const circumference = 2 * Math.PI * radius;
              const dashOffset = circumference - (masteryPct / 100) * circumference;
              return (
                <Card className="border-brand-blue/30 bg-brand-blue-dark text-white">
                  <CardContent className="flex flex-col items-center justify-center gap-2 p-5 text-center">
                    <div className="relative flex h-24 w-24 items-center justify-center">
                      <svg className="h-24 w-24 -rotate-90" viewBox="0 0 96 96">
                        <circle
                          cx="48"
                          cy="48"
                          r={radius}
                          fill="none"
                          stroke="rgba(255,255,255,0.2)"
                          strokeWidth="8"
                        />
                        <circle
                          cx="48"
                          cy="48"
                          r={radius}
                          fill="none"
                          stroke="#F5C443"
                          strokeWidth="8"
                          strokeLinecap="round"
                          strokeDasharray={circumference}
                          strokeDashoffset={dashOffset}
                        />
                      </svg>
                      <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-xl font-extrabold leading-none">
                          {masteryPct}%
                        </span>
                        <span className="text-[10px] font-semibold text-white/75">mastery</span>
                      </div>
                    </div>
                    <p className="text-xs font-bold text-white/85">
                      {progress.due_now} card{progress.due_now === 1 ? "" : "s"} due now
                    </p>
                  </CardContent>
                </Card>
              );
            })()}

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Card className="border-brand-coral/30 bg-brand-coral-soft/25">
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Due Now</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-coral">
                    {progress.due_now}
                  </p>
                </CardContent>
              </Card>
              <Card className="border-brand-green/35 bg-brand-green-soft/30">
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Mastered</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-green-dark">
                    {progress.mastered_count}
                  </p>
                </CardContent>
              </Card>
              <Card className="border-brand-blue/30 bg-brand-blue-soft/30">
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">Learning</p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                    {progress.learning_count}
                  </p>
                </CardContent>
              </Card>
              <Card className="border-brand-yellow/60 bg-brand-yellow-soft/35">
                <CardContent className="p-4">
                  <p className="text-xs font-bold uppercase text-brand-muted">
                    Favorites • Reviews
                  </p>
                  <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                    {progress.favorites_count} ★ / {progress.total_reviews}
                  </p>
                </CardContent>
              </Card>
            </div>
          </div>
        ) : null}

        {studyCards.length > 0 && studyCards[cardIdx] ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-extrabold text-brand-ink">{studyTitle}</h2>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setStudyCards([]);
                  setStudyTitle(null);
                }}
              >
                Close Deck
              </Button>
            </div>
            <FlashcardViewer
              card={studyCards[cardIdx]}
              index={cardIdx}
              total={studyCards.length}
              busy={busyReview}
              onReview={(rating) => void handleRateCard(rating)}
              onToggleFavorite={() => void handleToggleFavorite()}
            />
          </div>
        ) : null}

        {showPersonalForm ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">Create Personal Flashcard Deck</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  value={personalTitle}
                  onChange={(e) => setPersonalTitle(e.target.value)}
                  placeholder="Deck title (e.g. Physics Formulas)"
                />
                <select
                  value={personalSubjectId}
                  onChange={(e) => setPersonalSubjectId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  value={frontText}
                  onChange={(e) => setFrontText(e.target.value)}
                  placeholder="Front: Term or Question"
                />
                <Input
                  value={backText}
                  onChange={(e) => setBackText(e.target.value)}
                  placeholder="Back: Definition or Answer"
                />
              </div>
              <Button onClick={() => void handleCreatePersonal()}>Create Deck</Button>
            </CardContent>
          </Card>
        ) : null}

        {/* Filter & Decks Grid */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-extrabold text-brand-ink">Available Flashcard Decks</h2>
          <select
            value={filterSubject}
            onChange={(e) => setFilterSubject(e.target.value)}
            className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
          >
            <option value="">All My Subjects</option>
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : decks.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-brand-muted">
              No flashcard decks available yet. Create a personal deck or generate an AI textbook
              deck above!
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {decks.map((deck) => (
              <Card key={deck.id}>
                <CardContent className="space-y-3 p-5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge variant="blue">{deck.subject_name}</Badge>
                    <Badge variant="cream">{deck.visibility}</Badge>
                    {deck.source_type === "ai_generated" ? (
                      <Badge variant="coral">AI Assisted</Badge>
                    ) : null}
                  </div>
                  <div>
                    <h3 className="font-bold text-brand-ink">{deck.title}</h3>
                    {deck.chapter_title ? (
                      <p className="text-xs text-brand-muted">{deck.chapter_title}</p>
                    ) : null}
                  </div>
                  <p className="text-xs text-brand-muted">
                    {deck.total_cards} cards • <strong>{deck.due_cards}</strong> due •{" "}
                    {deck.mastered_cards} mastered
                  </p>
                  <Button
                    size="sm"
                    className="w-full"
                    onClick={() => void handleOpenDeck(deck.id)}
                  >
                    Study Deck
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </StudentShell>
  );
}
