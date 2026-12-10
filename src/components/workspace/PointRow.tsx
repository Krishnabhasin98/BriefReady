"use client";

import { useEffect, useRef, useState } from "react";
import { LABELS, type Label } from "@/lib/contract";
import { LABEL_HINTS, LABEL_NAMES } from "@/lib/strings";
import { needsUserConfirmation, type WorkspacePoint } from "@/lib/workspace";
import { CrossIcon, InlineEdit, LabelIcon, PencilIcon } from "./bits";
import styles from "./workspace.module.css";

interface Props {
  point: WorkspacePoint;
  active: boolean;
  onActivate: (id: string | null) => void;
  onRelabel: (label: Label, confirmedByUser?: boolean) => void;
  onEdit: (text: string) => void;
  onDelete: () => void;
}

function spokenSummary(p: WorkspacePoint): string {
  const label = p.confirmedByUser ? "Confirmed by you" : LABEL_NAMES[p.label];
  const quote = p.quote && p.label !== "missing" ? ` Quoted: ${p.quote}.` : " Not mentioned in the request.";
  return `${label}. ${p.text}.${quote}${p.edited ? " Edited by you." : ""}`;
}

export function PointRow({ point, active, onActivate, onRelabel, onEdit, onDelete }: Props) {
  const [editing, setEditing] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [askConfirm, setAskConfirm] = useState(false);
  const rowRef = useRef<HTMLDivElement>(null);
  const pickerRef = useRef<HTMLDivElement>(null);
  const firstOptionRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!menuOpen) return;
    firstOptionRef.current?.focus();
    const close = (e: MouseEvent) => {
      if (!pickerRef.current?.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [menuOpen]);

  const choose = (label: Label) => {
    setMenuOpen(false);
    if (label === "confirmed" && point.label !== "confirmed" && needsUserConfirmation(point)) {
      setAskConfirm(true);
      return;
    }
    onRelabel(label);
    rowRef.current?.focus();
  };

  const quoteShown = point.quote !== null && point.label !== "missing";

  return (
    <div
      ref={rowRef}
      className={styles.point}
      data-active={active || undefined}
      tabIndex={0}
      aria-label={spokenSummary(point)}
      onMouseEnter={() => onActivate(point.id)}
      onMouseLeave={() => onActivate(null)}
      onFocus={(e) => e.target === e.currentTarget && onActivate(point.id)}
      onKeyDown={(e) => {
        if (e.target !== e.currentTarget || e.ctrlKey || e.metaKey || e.altKey) return;
        const key = e.key.toLowerCase();
        if (key === "l") {
          e.preventDefault();
          setMenuOpen(true);
        } else if (key === "e") {
          e.preventDefault();
          setEditing(true);
        } else if (e.key === "Delete" || e.key === "Backspace") {
          e.preventDefault();
          onDelete();
        }
      }}
    >
      <div className={styles.picker} ref={pickerRef}>
        <button
          type="button"
          className={`${styles.labelBtn} ink-${point.label}`}
          aria-haspopup="menu"
          aria-expanded={menuOpen}
          aria-label={`${LABEL_NAMES[point.label]}. Change label`}
          onClick={() => setMenuOpen((o) => !o)}
        >
          <LabelIcon label={point.label} />
          {LABEL_NAMES[point.label]}
          <svg width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
            <path d="M2 4l3 3 3-3" />
          </svg>
        </button>
        {menuOpen && (
          <div
            className={styles.menu}
            role="menu"
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                setMenuOpen(false);
                rowRef.current?.focus();
              }
              if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const items = [...e.currentTarget.querySelectorAll<HTMLButtonElement>("[role=menuitemradio]")];
                const i = items.indexOf(document.activeElement as HTMLButtonElement);
                const next = (i + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
                items[next]?.focus();
              }
            }}
          >
            {LABELS.map((label, i) => (
              <button
                key={label}
                ref={i === 0 ? firstOptionRef : undefined}
                type="button"
                role="menuitemradio"
                aria-checked={label === point.label}
                className={styles.menuItem}
                onClick={() => choose(label)}
              >
                <span className={`${styles.menuName} ink-${label}`}>
                  <LabelIcon label={label} />
                  {LABEL_NAMES[label]}
                </span>
                <span className={styles.menuHint}>{LABEL_HINTS[label]}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className={styles.pointBody}>
        {editing ? (
          <InlineEdit
            initial={point.text}
            label="Edit point"
            onSave={(text) => {
              onEdit(text);
              setEditing(false);
              rowRef.current?.focus();
            }}
            onCancel={() => {
              setEditing(false);
              rowRef.current?.focus();
            }}
          />
        ) : (
          <div className={styles.pointText}>
            <button type="button" className={styles.textBtn} onClick={() => setEditing(true)}>
              {point.text}
            </button>
            {point.confirmedByUser && <span className={styles.tag}>Confirmed by you</span>}
            {point.source === "user" && !point.confirmedByUser && <span className={styles.tag}>Added by you</span>}
            {point.edited && point.source !== "user" && !point.confirmedByUser && (
              <span className={styles.tag}>Edited by you</span>
            )}
          </div>
        )}
        {quoteShown ? (
          <q className={styles.quote}>{point.quote}</q>
        ) : (
          <span className={styles.noQuote}>Not mentioned in the request</span>
        )}
        {askConfirm && (
          <div className={styles.askConfirm} role="alert">
            <p>
              The client&rsquo;s words aren&rsquo;t quoted for this, so it can&rsquo;t be Confirmed from the request.
              Did they confirm it some other way?
            </p>
            <div className={styles.askActions}>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  onRelabel("confirmed", true);
                  setAskConfirm(false);
                }}
              >
                Mark Confirmed by me
              </button>
              <button type="button" className="link-btn" onClick={() => setAskConfirm(false)}>
                Keep as {LABEL_NAMES[point.label]}
              </button>
            </div>
          </div>
        )}
      </div>

      <div className={styles.rowActions}>
        <button type="button" className={styles.iconBtn} aria-label={`Edit "${point.text}"`} onClick={() => setEditing(true)}>
          <PencilIcon />
        </button>
        <button type="button" className={styles.iconBtn} aria-label={`Delete "${point.text}"`} onClick={onDelete}>
          <CrossIcon />
        </button>
      </div>
    </div>
  );
}
