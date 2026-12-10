"use client";

import { useEffect, useRef, useState } from "react";
import type { Label } from "@/lib/contract";
import type { CopyFormat } from "@/lib/format";
import styles from "./workspace.module.css";

/** Filled circle = Confirmed, half = Unclear, empty = Missing. Never colour alone. */
export function LabelIcon({ label, size = 12 }: { label: Label; size?: number }) {
  const color = `var(--${label})`;
  return (
    <svg width={size} height={size} viewBox="0 0 12 12" aria-hidden="true" className={styles.labelIcon}>
      {label === "confirmed" && <circle cx="6" cy="6" r="5" fill={color} />}
      {label === "unclear" && (
        <>
          <circle cx="6" cy="6" r="5" fill="none" stroke={color} strokeWidth="1.5" />
          <path d="M6 1a5 5 0 0 1 0 10z" fill={color} />
        </>
      )}
      {label === "missing" && <circle cx="6" cy="6" r="5" fill="none" stroke={color} strokeWidth="1.5" />}
    </svg>
  );
}

export function PencilIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M11 2.5l2.5 2.5L6 12.5H3.5V10z" />
    </svg>
  );
}

export function CrossIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M3 3l8 8M11 3l-8 8" />
    </svg>
  );
}

export function PlusIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M6 1v10M1 6h10" />
    </svg>
  );
}

interface InlineEditProps {
  initial: string;
  label: string;
  onSave: (text: string) => void;
  onCancel: () => void;
  multiline?: boolean;
}

/** Enter saves, Esc cancels, leaving the field saves. Empty text cancels. */
export function InlineEdit({ initial, label, onSave, onCancel, multiline }: InlineEditProps) {
  const [value, setValue] = useState(initial);
  const ref = useRef<HTMLTextAreaElement>(null);
  const done = useRef(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.focus();
    el.setSelectionRange(el.value.length, el.value.length);
  }, []);

  const finish = (save: boolean) => {
    if (done.current) return;
    done.current = true;
    const text = value.trim();
    if (save && text && text !== initial) onSave(text);
    else onCancel();
  };

  return (
    <textarea
      ref={ref}
      aria-label={label}
      className={styles.inlineEdit}
      value={value}
      rows={multiline ? 2 : 1}
      onChange={(e) => setValue(e.target.value)}
      onBlur={() => finish(true)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          finish(true);
        } else if (e.key === "Escape") {
          e.preventDefault();
          e.stopPropagation();
          finish(false);
        }
      }}
    />
  );
}

const COPIED_MS = 2000;

interface CopyControlProps {
  what: string;
  getText: (format: CopyFormat) => string;
  onCopied: (message: string) => void;
}

/**
 * Copies plain text by default, Markdown on request. When the clipboard is
 * blocked, shows the text selected in a box with "Press Ctrl+C to copy".
 */
export function CopyControl({ what, getText, onCopied }: CopyControlProps) {
  const [copied, setCopied] = useState<CopyFormat | null>(null);
  const [fallback, setFallback] = useState<string | null>(null);
  const fallbackRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(null), COPIED_MS);
    return () => clearTimeout(t);
  }, [copied]);

  useEffect(() => {
    fallbackRef.current?.select();
  }, [fallback]);

  const copy = async (format: CopyFormat) => {
    const text = getText(format);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(format);
      onCopied(`${what} copied${format === "markdown" ? " as Markdown" : ""}.`);
    } catch {
      setFallback(text);
    }
  };

  return (
    <div className={styles.copy}>
      <button type="button" className="btn btn-primary" onClick={() => copy("text")}>
        {copied === "text" ? "Copied" : `Copy ${what.toLowerCase()}`}
      </button>
      <button type="button" className={`link-btn ${styles.copyMd}`} onClick={() => copy("markdown")}>
        {copied === "markdown" ? "Copied" : "as Markdown"}
      </button>
      {fallback !== null && (
        <div className={styles.copyFallback} role="dialog" aria-label="Copy manually">
          <p>Your browser blocked copying. Press Ctrl+C to copy.</p>
          <textarea ref={fallbackRef} readOnly value={fallback} rows={8} />
          <button type="button" className="btn" onClick={() => setFallback(null)}>
            Close
          </button>
        </div>
      )}
    </div>
  );
}
