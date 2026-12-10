"use client";

import { useMemo } from "react";
import type { VagueWord } from "@/lib/contract";
import { segmentRequest } from "@/lib/highlight";
import type { WorkspacePoint } from "@/lib/workspace";
import styles from "./workspace.module.css";

interface Props {
  request: string;
  points: WorkspacePoint[];
  vagueWords: VagueWord[];
  activePointId: string | null;
  onActivate: (pointId: string | null) => void;
}

/**
 * The client's words, exactly as pasted. Every segment is a text node:
 * highlights come from offsets, never from injected HTML.
 */
export function OriginalRequest({ request, points, vagueWords, activePointId, onActivate }: Props) {
  const segments = useMemo(() => segmentRequest(request, points, vagueWords), [request, points, vagueWords]);

  return (
    <div className={styles.original}>
      <p className={styles.caption}>Client&rsquo;s request, as pasted</p>
      <p className={styles.request}>
        {segments.map((s) => {
          const active = activePointId !== null && s.pointIds.includes(activePointId);
          const vague = s.vague ? (
            <span className={styles.vague} title={`${s.vague.word}: ${s.vague.why}`}>
              {s.text}
            </span>
          ) : (
            s.text
          );
          if (!s.label) return <span key={s.start}>{vague}</span>;
          return (
            <mark
              key={s.start}
              data-label={s.label}
              data-active={active || undefined}
              className={styles.mark}
              onMouseEnter={() => onActivate(s.pointIds[0])}
              onMouseLeave={() => onActivate(null)}
            >
              {vague}
            </mark>
          );
        })}
      </p>
      <div className={styles.legend}>
        <span>
          <i className={styles.swatch} data-label="confirmed" />
          Quoted in a Confirmed point
        </span>
        <span>
          <i className={styles.swatch} data-label="unclear" />
          Quoted in an Unclear point
        </span>
        <span>
          <i className={styles.swatchVague} />
          Vague word
        </span>
        <span className={styles.legendNote}>Point at any item to see its words here. Missing items have nothing to quote.</span>
      </div>
    </div>
  );
}
