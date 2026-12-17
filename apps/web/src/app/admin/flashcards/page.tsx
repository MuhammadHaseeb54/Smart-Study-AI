"use client";

import type {
  AcademicClass,
  FlashcardDeckSummary,
  Subject,
} from "@smartstudy/shared-types";
import { CheckCircle2, Plus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { apiClient, getApiErrorMessage } from "@/lib/api-client";
import { gamificationApi } from "@/lib/gamification-api";

export default function AdminFlashcardsPage() {
  const [decks, setDecks] = useState<FlashcardDeckSummary[]>([]);
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [classId, setClassId] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [cardFront, setCardFront] = useState("");
  const [cardBack, setCardBack] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dRes, cRes, sRes] = await Promise.all([
        gamificationApi.listAdminFlashcardDecks(),
        apiClient.get<AcademicClass[]>("/academics/classes"),
        apiClient.get<Subject[]>("/academics/subjects"),
      ]);
      setDecks(dRes);
      setClasses(cRes.data);
      setSubjects(sRes.data);
      if (cRes.data[0]) setClassId((p) => p || cRes.data[0].id);
      if (sRes.data[0]) setSubjectId((p) => p || sRes.data[0].id);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load flashcard decks."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreateDeck = async () => {
    if (!title.trim() || !classId || !subjectId || !cardFront.trim() || !cardBack.trim()) {
      setError("Complete deck title, class, subject, and starter card front/back.");
      return;
    }
    setError(null);
    try {
      await gamificationApi.createAdminFlashcardDeck({
        title: title.trim(),
        class_id: classId,
        subject_id: subjectId,
        status: "published",
        cards: [{ question: cardFront.trim(), answer: cardBack.trim() }],
      });
      setTitle("");
      setCardFront("");
      setCardBack("");
      setShowCreate(false);
      setSuccess("Shared flashcard deck published.");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create deck."));
    }
  };

  return (
    <AdminShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-brand-ink">
              Shared Flashcards &amp; AI Deck Review
            </h1>
            <p className="mt-1 text-sm text-brand-muted">
              Create shared syllabus flashcard decks and review AI-generated shared decks before
              publication.
            </p>
          </div>
          <Button onClick={() => setShowCreate((p) => !p)}>
            <Plus className="h-4 w-4" />
            {showCreate ? "Close" : "Create Shared Deck"}
          </Button>
        </div>

        {error ? <Alert variant="error">{error}</Alert> : null}
        {success ? <Alert variant="success">{success}</Alert> : null}

        {showCreate ? (
          <Card className="border-brand-blue/30">
            <CardHeader>
              <CardTitle className="text-base">New Shared Flashcard Deck</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-3">
                <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Deck Title" />
                <select
                  value={classId}
                  onChange={(e) => setClassId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {classes.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
                <select
                  value={subjectId}
                  onChange={(e) => setSubjectId(e.target.value)}
                  className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
                >
                  {subjects.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  value={cardFront}
                  onChange={(e) => setCardFront(e.target.value)}
                  placeholder="First card Front (Question / Term)"
                />
                <Input
                  value={cardBack}
                  onChange={(e) => setCardBack(e.target.value)}
                  placeholder="First card Back (Answer / Definition)"
                />
              </div>
              <Button onClick={() => void handleCreateDeck()}>Publish Deck</Button>
            </CardContent>
          </Card>
        ) : null}

        {loading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : decks.length === 0 ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-brand-muted">
              No flashcard decks created yet.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {decks.map((deck) => (
              <Card key={deck.id}>
                <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-brand-ink">{deck.title}</span>
                      <Badge variant={deck.status === "published" ? "green" : "blue"}>
                        {deck.status.replace("_", " ")}
                      </Badge>
                      <Badge variant="cream">{deck.source_type}</Badge>
                      <Badge variant="cream">{deck.visibility}</Badge>
                    </div>
                    <p className="text-xs text-brand-muted">
                      {deck.class_name} • {deck.subject_name} • {deck.total_cards} cards
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {deck.status !== "published" ? (
                      <Button
                        size="sm"
                        onClick={() =>
                          void gamificationApi
                            .updateAdminFlashcardDeckStatus(deck.id, "published")
                            .then(loadAll)
                        }
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Approve &amp; Publish
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          void gamificationApi
                            .updateAdminFlashcardDeckStatus(deck.id, "archived")
                            .then(loadAll)
                        }
                      >
                        Archive
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AdminShell>
  );
}
