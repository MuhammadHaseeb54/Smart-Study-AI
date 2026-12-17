"use client";

import type { BookItem, ChapterItem } from "@smartstudy/shared-types";
import { ArrowDown, ArrowUp, Pencil, Plus, Trash2 } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import { ContentStatusBadge } from "@/components/admin/content-status-badge";
import { AdminShell } from "@/components/layout/admin-shell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import { contentApi } from "@/lib/content-api";

function AdminChaptersContent() {
  const searchParams = useSearchParams();
  const initialBookId = searchParams.get("bookId") ?? "";

  const [books, setBooks] = useState<BookItem[]>([]);
  const [selectedBookId, setSelectedBookId] = useState(initialBookId);
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [loadingBooks, setLoadingBooks] = useState(true);
  const [loadingChapters, setLoadingChapters] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Chapter form
  const [editingId, setEditingId] = useState<string | null>(null);
  const [chapterNumber, setChapterNumber] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [startPage, setStartPage] = useState("");
  const [endPage, setEndPage] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  // Force delete confirmation when chapter has dependent materials
  const [pendingDeleteChapter, setPendingDeleteChapter] = useState<ChapterItem | null>(null);

  useEffect(() => {
    setLoadingBooks(true);
    contentApi
      .listBooks({ page: 1, page_size: 100 })
      .then((resp) => {
        setBooks(resp.items);
        if (!initialBookId && resp.items.length > 0) {
          setSelectedBookId((prev) => prev || resp.items[0].id);
        }
      })
      .catch((err) => setError(getApiErrorMessage(err)))
      .finally(() => setLoadingBooks(false));
  }, [initialBookId]);

  const loadChapters = useCallback(async () => {
    if (!selectedBookId) {
      setChapters([]);
      return;
    }
    setLoadingChapters(true);
    try {
      setChapters(await contentApi.getBookChapters(selectedBookId));
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoadingChapters(false);
    }
  }, [selectedBookId]);

  useEffect(() => {
    void loadChapters();
  }, [loadChapters]);

  const selectedBook = books.find((b) => b.id === selectedBookId) ?? null;

  const resetForm = () => {
    setEditingId(null);
    setChapterNumber("");
    setTitle("");
    setDescription("");
    setStartPage("");
    setEndPage("");
    setIsActive(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBookId) return;
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      const payload = {
        chapter_number: chapterNumber.trim(),
        title: title.trim(),
        description: description.trim() || null,
        start_page: startPage.trim() ? Number(startPage) : null,
        end_page: endPage.trim() ? Number(endPage) : null,
        is_active: isActive,
      };
      if (editingId) {
        await contentApi.updateChapter(editingId, payload);
        setSuccess("Chapter updated.");
      } else {
        await contentApi.createChapter({
          book_id: selectedBookId,
          ...payload,
          display_order: chapters.length + 1,
        });
        setSuccess("Chapter added to textbook.");
      }
      resetForm();
      await loadChapters();
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleMove = async (index: number, direction: -1 | 1) => {
    if (!selectedBookId) return;
    const swapIdx = index + direction;
    if (swapIdx < 0 || swapIdx >= chapters.length) return;
    const next = [...chapters];
    const [moved] = next.splice(index, 1);
    next.splice(swapIdx, 0, moved);

    setError(null);
    try {
      const updated = await contentApi.reorderChapters(
        selectedBookId,
        next.map((c, idx) => ({ chapter_id: c.id, display_order: idx + 1 }))
      );
      setChapters(updated);
      setSuccess("Chapter order saved.");
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  const handleDelete = async (chapter: ChapterItem, force = false) => {
    setError(null);
    setSuccess(null);
    if (chapter.materials_count > 0 && !force) {
      setPendingDeleteChapter(chapter);
      return;
    }
    try {
      await contentApi.deleteChapter(chapter.id, force);
      setPendingDeleteChapter(null);
      setSuccess(`Chapter "${chapter.title}" deleted.`);
      await loadChapters();
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-brand-ink sm:text-3xl">Chapter Management</h1>
        <p className="mt-1 text-sm text-brand-muted">
          Manually configure accurate chapter numbers, page ranges, and ordering for each textbook.
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {success ? <Alert variant="success">{success}</Alert> : null}

      {pendingDeleteChapter ? (
        <Alert variant="error" title="Confirm Deletion of Linked Chapter">
          <p>
            Chapter <strong>{pendingDeleteChapter.title}</strong> is linked to{" "}
            <strong>{pendingDeleteChapter.materials_count}</strong> learning material(s). Deleting
            it will unlink those materials from this chapter.
          </p>
          <div className="mt-3 flex gap-2">
            <Button
              variant="destructive"
              size="sm"
              onClick={() => void handleDelete(pendingDeleteChapter, true)}
            >
              Confirm &amp; Delete Chapter
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPendingDeleteChapter(null)}
            >
              Cancel
            </Button>
          </div>
        </Alert>
      ) : null}

      {/* Select Textbook */}
      <Card>
        <CardHeader>
          <CardTitle>Select Textbook</CardTitle>
        </CardHeader>
        <CardContent>
          {loadingBooks ? (
            <Spinner label="Loading textbooks..." />
          ) : books.length === 0 ? (
            <p className="text-sm text-brand-muted">
              Upload a textbook first before adding chapters.
            </p>
          ) : (
            <div className="flex flex-wrap items-center gap-4">
              <select
                aria-label="Select textbook"
                value={selectedBookId}
                onChange={(e) => {
                  setSelectedBookId(e.target.value);
                  resetForm();
                }}
                className="h-11 min-w-[280px] flex-1 rounded-xl border-2 border-brand-cream-dark bg-white px-3.5 text-sm font-semibold focus:border-brand-blue focus:outline-none"
              >
                {books.map((book) => (
                  <option key={book.id} value={book.id}>
                    {book.title} — {book.class_name} ({book.board_name})
                  </option>
                ))}
              </select>
              {selectedBook ? (
                <div className="flex items-center gap-2">
                  <ContentStatusBadge status={selectedBook.status} />
                  {selectedBook.total_pages ? (
                    <Badge variant="blue">{selectedBook.total_pages} PDF pages</Badge>
                  ) : null}
                </div>
              ) : null}
            </div>
          )}
        </CardContent>
      </Card>

      {selectedBookId ? (
        <>
          <Card>
            <CardHeader>
              <CardTitle>{editingId ? "Edit Chapter" : "Add Chapter"}</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1.5">
                  <Label htmlFor="ch_num">Chapter Number *</Label>
                  <Input
                    id="ch_num"
                    placeholder="e.g., 1 or Unit 1"
                    value={chapterNumber}
                    onChange={(e) => setChapterNumber(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="ch_title">Chapter Title *</Label>
                  <Input
                    id="ch_title"
                    placeholder="e.g., Matrices and Determinants"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="ch_start">Start Page</Label>
                    <Input
                      id="ch_start"
                      type="number"
                      min={1}
                      value={startPage}
                      onChange={(e) => setStartPage(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="ch_end">End Page</Label>
                    <Input
                      id="ch_end"
                      type="number"
                      min={1}
                      value={endPage}
                      onChange={(e) => setEndPage(e.target.value)}
                    />
                  </div>
                </div>
                <div className="space-y-1.5 sm:col-span-2 lg:col-span-4">
                  <Label htmlFor="ch_desc">Description (Optional)</Label>
                  <Input
                    id="ch_desc"
                    placeholder="Key topics covered in this chapter"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                  />
                </div>
                <div className="flex items-center justify-between sm:col-span-2 lg:col-span-4">
                  <label className="flex items-center gap-2 text-sm font-semibold">
                    <input
                      type="checkbox"
                      checked={isActive}
                      onChange={(e) => setIsActive(e.target.checked)}
                      className="h-4 w-4 accent-brand-blue"
                    />
                    Visible to students
                  </label>
                  <div className="flex gap-2">
                    {editingId ? (
                      <Button type="button" variant="outline" onClick={resetForm}>
                        Cancel
                      </Button>
                    ) : null}
                    <Button type="submit" disabled={saving}>
                      <Plus className="h-4 w-4" />
                      {editingId ? "Save Chapter" : "Add Chapter"}
                    </Button>
                  </div>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Chapters ({chapters.length})</CardTitle>
            </CardHeader>
            <CardContent>
              {loadingChapters ? (
                <Spinner label="Loading chapters..." />
              ) : chapters.length === 0 ? (
                <p className="py-8 text-center text-sm text-brand-muted">
                  No chapters added to this textbook yet.
                </p>
              ) : (
                <div className="divide-y divide-brand-cream-dark/60">
                  {chapters.map((ch, idx) => (
                    <div
                      key={ch.id}
                      className="flex flex-wrap items-center justify-between gap-4 py-3.5"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant="blue">Ch. {ch.chapter_number}</Badge>
                          <p className="font-bold text-brand-ink">{ch.title}</p>
                          {!ch.is_active ? <Badge variant="cream">Hidden</Badge> : null}
                        </div>
                        <p className="text-xs text-brand-muted">
                          {ch.start_page
                            ? `Pages ${ch.start_page}${ch.end_page ? `–${ch.end_page}` : "+"}`
                            : "Page range not set"}{" "}
                          • {ch.materials_count} linked material(s)
                        </p>
                      </div>

                      <div className="flex items-center gap-1.5">
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={idx === 0}
                          onClick={() => void handleMove(idx, -1)}
                          title="Move up"
                        >
                          <ArrowUp className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={idx === chapters.length - 1}
                          onClick={() => void handleMove(idx, 1)}
                          title="Move down"
                        >
                          <ArrowDown className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => {
                            setEditingId(ch.id);
                            setChapterNumber(ch.chapter_number);
                            setTitle(ch.title);
                            setDescription(ch.description ?? "");
                            setStartPage(ch.start_page ? String(ch.start_page) : "");
                            setEndPage(ch.end_page ? String(ch.end_page) : "");
                            setIsActive(ch.is_active);
                          }}
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-red-600 hover:bg-red-50"
                          onClick={() => void handleDelete(ch, false)}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}

export default function AdminChaptersPage() {
  return (
    <AdminShell>
      <Suspense fallback={<Spinner label="Loading chapter manager..." />}>
        <AdminChaptersContent />
      </Suspense>
    </AdminShell>
  );
}
