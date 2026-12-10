"use client";

import { useEffect, useRef } from "react";
import styles from "./heroCharacter.module.css";

/**
 * Hero character: a freelancer gripping their head behind a laptop.
 *
 * Cut from art/hero-reference.png by scripts/extract-hero-character.mjs into
 * transparent layers on one 800x457 canvas. The hands and sweat drop move with
 * CSS; the pupils follow "watched" message bubbles (data-watch, set by
 * MessageStream), clipped to the eye openings by a CSS mask.
 * Stacking order: base, pupils, hands, front (ears/sleeves the palms slide behind), drop.
 */
const CANVAS_WIDTH = 800;
/** Midpoint between the two eyes, in canvas pixels. */
const EYES_CENTER = { x: 406, y: 171 };
/** Furthest the pupils travel, in canvas pixels (the eyes are wide but short). */
const LOOK_RANGE = { x: 5, y: 2 };
/** Fraction of the remaining distance covered each frame: smooth, unhurried eye movement. */
const EASE = 0.07;
/** A bubble fainter than this is about to vanish; look elsewhere. */
const MIN_OPACITY = 0.3;
/** How long the eyes stay on one bubble before glancing to the other side. */
const DWELL_MS = 2200;

const LAYERS_BELOW = [{ src: "/hero/char-base.webp", className: styles.base }];
const LAYERS_ABOVE = [
  { src: "/hero/char-hand-left.webp", className: styles.handLeft },
  { src: "/hero/char-hand-right.webp", className: styles.handRight },
  { src: "/hero/char-front.webp", className: styles.front },
  { src: "/hero/char-drop.webp", className: styles.drop },
];

function Layer({ src, className, priority = false }: { src: string; className?: string; priority?: boolean }) {
  return (
    // Plain <img>: the layers must stay pixel-aligned and are already small WebPs.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt=""
      width={800}
      height={457}
      className={`${styles.layer} ${className ?? ""}`}
      fetchPriority={priority ? "high" : "auto"}
      draggable={false}
    />
  );
}

interface Gaze {
  target: Element | null;
  since: number;
  /** -1 = looking left, 1 = looking right */
  side: number;
}

/**
 * Keeps looking at the current bubble for DWELL_MS while it is visible, then
 * switches to the newest visible watched bubble on the other side (any side if none).
 */
function nextGaze(gaze: Gaze, now: number, eyesX: number): Gaze {
  const visible = (el: Element) => el.isConnected && Number(getComputedStyle(el).opacity) >= MIN_OPACITY;
  if (gaze.target && visible(gaze.target) && now - gaze.since < DWELL_MS) return gaze;
  const sideOf = (el: Element) => {
    const r = el.getBoundingClientRect();
    return r.left + r.width / 2 < eyesX ? -1 : 1;
  };
  const candidates = [...document.querySelectorAll("[data-watch]")].filter(visible).reverse();
  const pick = candidates.find((el) => sideOf(el) !== gaze.side) ?? candidates[0] ?? null;
  if (!pick) return { target: null, since: now, side: gaze.side };
  if (pick === gaze.target) return gaze;
  return { target: pick, since: now, side: sideOf(pick) };
}

function useEyesFollowBubbles(stageRef: React.RefObject<HTMLDivElement | null>, pupilsRef: React.RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let frame = 0;
    let gaze: Gaze = { target: null, since: 0, side: 0 };
    const look = { x: 0, y: 0 };

    const tick = () => {
      frame = requestAnimationFrame(tick);
      const stage = stageRef.current;
      const pupils = pupilsRef.current;
      if (!stage || !pupils) return;

      const box = stage.getBoundingClientRect();
      const scale = box.width / CANVAS_WIDTH;
      const eyesX = box.left + EYES_CENTER.x * scale;
      gaze = nextGaze(gaze, performance.now(), eyesX);
      const target = gaze.target;

      let goal = { x: 0, y: 0 };
      if (target) {
        const t = target.getBoundingClientRect();
        const dx = t.left + t.width / 2 - eyesX;
        const dy = t.top + t.height / 2 - (box.top + EYES_CENTER.y * scale);
        const length = Math.hypot(dx, dy) || 1;
        goal = { x: (dx / length) * LOOK_RANGE.x, y: (dy / length) * LOOK_RANGE.y };
      }
      look.x += (goal.x - look.x) * EASE;
      look.y += (goal.y - look.y) * EASE;
      pupils.style.transform = `translate3d(${(look.x * scale).toFixed(2)}px, ${(look.y * scale).toFixed(2)}px, 0)`;
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [stageRef, pupilsRef]);
}

export function HeroCharacter({ className = "" }: { className?: string }) {
  const stageRef = useRef<HTMLDivElement>(null);
  const pupilsRef = useRef<HTMLDivElement>(null);
  useEyesFollowBubbles(stageRef, pupilsRef);

  return (
    <div
      ref={stageRef}
      className={`${styles.stage} ${className}`}
      role="img"
      aria-label="A freelancer holding their head in frustration behind a laptop"
    >
      {LAYERS_BELOW.map((layer) => (
        <Layer key={layer.src} {...layer} priority />
      ))}
      <div className={styles.eyes}>
        <div ref={pupilsRef} className={styles.pupils}>
          <Layer src="/hero/char-pupils.webp" />
        </div>
      </div>
      {LAYERS_ABOVE.map((layer) => (
        <Layer key={layer.src} {...layer} />
      ))}
    </div>
  );
}
