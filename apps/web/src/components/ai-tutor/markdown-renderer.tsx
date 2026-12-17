"use client";

import React from "react";

interface MarkdownRendererProps {
  content: string;
  isRtl?: boolean;
}

function renderInline(text: string): React.ReactNode[] {
  // Safely tokenize bold (**...**), inline math/code (`...`), and [Source N] badges without raw HTML
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\[Source \d+\])/g;
  const parts = text.split(pattern);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-extrabold text-brand-ink">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code
          key={idx}
          dir="ltr"
          className="inline-block rounded-md bg-brand-blue-soft px-1.5 py-0.5 font-mono text-xs font-bold text-brand-blue"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (/^\[Source \d+\]$/.test(part)) {
      return (
        <span
          key={idx}
          dir="ltr"
          className="mx-0.5 inline-flex items-center rounded-md bg-brand-green-soft px-1.5 py-0.5 text-[11px] font-bold text-brand-green-dark"
        >
          {part}
        </span>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export function MarkdownRenderer({ content, isRtl = false }: MarkdownRendererProps) {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let inCodeBlock = false;
  let codeLines: string[] = [];
  let listItems: Array<{ ordered: boolean; text: string }> = [];

  const flushList = (keyBase: number) => {
    if (listItems.length === 0) return;
    const isOrdered = listItems[0].ordered;
    const Tag = isOrdered ? "ol" : "ul";
    blocks.push(
      <Tag
        key={`list-${keyBase}`}
        className={`my-2 space-y-1.5 ${
          isOrdered ? "list-decimal" : "list-disc"
        } ${isRtl ? "pr-5 text-right" : "pl-5"}`}
      >
        {listItems.map((item, idx) => (
          <li key={idx} className="text-sm leading-relaxed text-brand-ink">
            {renderInline(item.text)}
          </li>
        ))}
      </Tag>
    );
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trimEnd();
    if (line.trim().startsWith("```")) {
      flushList(idx);
      if (inCodeBlock) {
        blocks.push(
          <pre
            key={`code-${idx}`}
            dir="ltr"
            className="my-2 overflow-x-auto rounded-xl bg-brand-ink p-3.5 font-mono text-xs text-white"
          >
            <code>{codeLines.join("\n")}</code>
          </pre>
        );
        codeLines = [];
        inCodeBlock = false;
      } else {
        inCodeBlock = true;
      }
      return;
    }

    if (inCodeBlock) {
      codeLines.push(rawLine);
      return;
    }

    const trimmed = line.trim();
    if (!trimmed) {
      flushList(idx);
      return;
    }

    if (trimmed.startsWith("#### ")) {
      flushList(idx);
      blocks.push(
        <h4 key={idx} className="mt-3 text-sm font-extrabold text-brand-blue">
          {renderInline(trimmed.slice(5))}
        </h4>
      );
      return;
    }
    if (trimmed.startsWith("### ") || trimmed.startsWith("## ")) {
      flushList(idx);
      const text = trimmed.replace(/^#{2,3}\s+/, "");
      blocks.push(
        <h3 key={idx} className="mt-3 text-base font-extrabold text-brand-ink">
          {renderInline(text)}
        </h3>
      );
      return;
    }

    const bulletMatch = /^[-*•]\s+(.+)$/.exec(trimmed);
    if (bulletMatch) {
      if (listItems.length > 0 && listItems[0].ordered) flushList(idx);
      listItems.push({ ordered: false, text: bulletMatch[1] });
      return;
    }

    const orderedMatch = /^\d+[.)]\s+(.+)$/.exec(trimmed);
    if (orderedMatch) {
      if (listItems.length > 0 && !listItems[0].ordered) flushList(idx);
      listItems.push({ ordered: true, text: orderedMatch[1] });
      return;
    }

    flushList(idx);
    blocks.push(
      <p key={idx} className="my-1.5 text-sm leading-relaxed text-brand-ink">
        {renderInline(trimmed)}
      </p>
    );
  });

  flushList(lines.length + 1);

  return (
    <div dir={isRtl ? "rtl" : "ltr"} className={isRtl ? "urdu-text text-right" : "text-left"}>
      {blocks}
    </div>
  );
}
