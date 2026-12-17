"use client";

import type { AiConversationSummary } from "@smartstudy/shared-types";
import { Check, Edit2, MessageSquare, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

interface ConversationSidebarProps {
  conversations: AiConversationSummary[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onCreateNew: () => void;
  onRename: (id: string, title: string) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export function ConversationSidebar({
  conversations,
  activeId,
  onSelect,
  onCreateNew,
  onRename,
  onDelete,
}: ConversationSidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [titleDraft, setTitleDraft] = useState("");

  const startRename = (conv: AiConversationSummary) => {
    setEditingId(conv.id);
    setTitleDraft(conv.title);
  };

  const commitRename = async (id: string) => {
    if (titleDraft.trim().length >= 2) {
      await onRename(id, titleDraft.trim());
    }
    setEditingId(null);
  };

  return (
    <aside className="flex flex-col rounded-2xl border border-brand-cream-dark bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-extrabold text-brand-ink">Conversations</h2>
        <Button size="sm" variant="primary" onClick={onCreateNew}>
          <Plus className="h-3.5 w-3.5" />
          New Chat
        </Button>
      </div>

      {conversations.length === 0 ? (
        <p className="rounded-xl bg-brand-cream/50 p-4 text-center text-xs text-brand-muted">
          No saved chats yet. Ask a syllabus question to start your first AI Tutor session.
        </p>
      ) : (
        <div className="max-h-[540px] space-y-1.5 overflow-y-auto pr-1">
          {conversations.map((conv) => {
            const selected = conv.id === activeId;
            const isEditing = editingId === conv.id;

            return (
              <div
                key={conv.id}
                className={`group rounded-xl border p-2.5 transition-colors ${
                  selected
                    ? "border-brand-blue bg-brand-blue-soft/60"
                    : "border-transparent bg-brand-cream/30 hover:border-brand-cream-dark"
                }`}
              >
                {isEditing ? (
                  <div className="flex items-center gap-1">
                    <input
                      type="text"
                      value={titleDraft}
                      onChange={(e) => setTitleDraft(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") void commitRename(conv.id);
                        if (e.key === "Escape") setEditingId(null);
                      }}
                      className="min-w-0 flex-1 rounded-lg border border-brand-blue bg-white px-2 py-1 text-xs font-semibold text-brand-ink"
                    />
                    <button
                      type="button"
                      aria-label="Save title"
                      onClick={() => void commitRename(conv.id)}
                      className="rounded-md bg-brand-green p-1 text-white"
                    >
                      <Check className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label="Cancel rename"
                      onClick={() => setEditingId(null)}
                      className="rounded-md bg-brand-cream p-1 text-brand-ink"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ) : (
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => onSelect(conv.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="flex items-center gap-1.5 truncate text-xs font-extrabold text-brand-ink">
                        <MessageSquare className="h-3.5 w-3.5 shrink-0 text-brand-blue" />
                        <span className="truncate">{conv.title}</span>
                      </p>
                      <p className="mt-0.5 truncate text-[11px] text-brand-muted">
                        {conv.subject_name ?? "All Subjects"} • {conv.preferred_language.replace("_", " ")} •{" "}
                        {conv.message_count} msgs
                      </p>
                    </button>
                    <div className="flex shrink-0 items-center gap-1 opacity-75 group-hover:opacity-100">
                      <button
                        type="button"
                        aria-label={`Rename ${conv.title}`}
                        onClick={() => startRename(conv)}
                        className="rounded-md p-1 text-brand-muted hover:bg-white hover:text-brand-blue"
                      >
                        <Edit2 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${conv.title}`}
                        onClick={() => void onDelete(conv.id)}
                        className="rounded-md p-1 text-brand-muted hover:bg-white hover:text-brand-coral"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </aside>
  );
}
