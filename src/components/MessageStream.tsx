"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./messageStream.module.css";

/**
 * Endless stream of vague client messages around the hero character.
 * A new bubble appears in the next free lane every few seconds, rises and
 * fades out, then is removed. Messages go through the whole list (shuffled)
 * before any repeats. With reduced motion, four still bubbles are shown instead.
 *
 * Text in [brackets] is the vague part and gets the dotted underline.
 */
const MESSAGES = [
  "can u make it [modern]?",
  "something [simple] pls",
  "need it [ASAP] 🙏",
  "budget is [flexible]",
  "make it [pop]",
  "clean but [fun]",
  "like apple but [cheaper]",
  "just a [small] website",
  "needs to feel [premium]",
  "make the logo [bigger]",
  "more [wow factor]",
  "you know [what i mean]",
  "[similar to] airbnb",
  "need it by friday [ish]",
  "minimal but [full of info]",
  "can it go [viral]?",
  "add some [AI]",
  "should be [easy] right?",
  "just a [quick] change",
  "make it look [expensive]",
  "a bit [more blue]",
  "for [everyone] basically",
  "like competitors but [better]",
  "users should [love] it",
  "not too [corporate]",
  "a [few] pages max",
  "we'll sort content [later]",
  "[mobile friendly] obviously",
  "make it [stand out]",
  "[fresh] vibe pls",
];

const STILL = MESSAGES.slice(0, 4);

const LIFETIME_MS = 4800; // must match the rise animation duration in the CSS
const LANES_DESKTOP = 8;
const LANES_MOBILE = 3;
const MOBILE_QUERY = "(max-width: 767px)";

interface Bubble {
  id: number;
  text: string;
  lane: number;
  /** The character's eyes follow this bubble (see HeroCharacter). */
  watched: boolean;
}

function shuffled<T>(items: readonly T[]): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

function Message({ text }: { text: string }) {
  const match = /^(.*)\[(.+)\](.*)$/.exec(text);
  if (!match) return <>{text}</>;
  const [, before, vague, after] = match;
  return (
    <>
      {before}
      <mark>{vague}</mark>
      {after}
    </>
  );
}

export function MessageStream() {
  const [mode, setMode] = useState<"pending" | "stream" | "still">("pending");
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const queue = useRef<string[]>([]);
  const nextId = useRef(0);
  const nextLane = useRef(0);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setMode(reduced.matches ? "still" : "stream");
    update();
    reduced.addEventListener("change", update);
    return () => reduced.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (mode !== "stream") return;
    let timer: number | undefined;

    const spawn = () => {
      const lanes = window.matchMedia(MOBILE_QUERY).matches ? LANES_MOBILE : LANES_DESKTOP;
      if (queue.current.length === 0) queue.current = shuffled(MESSAGES);
      const text = queue.current.shift() as string;
      const lane = nextLane.current % lanes;
      nextLane.current = lane + 1;
      const id = nextId.current++;
      // Every 3rd bubble on desktop (every 2nd on phones) alternates sides, so the eyes look left, then right.
      const watched = id % (lanes === LANES_MOBILE ? 2 : 3) === 0;
      const bubble = { id, text, lane, watched };
      setBubbles((current) => [...current, bubble]);
      // One bubble per lane at a time: the next one in this lane starts as this one ends.
      timer = window.setTimeout(spawn, LIFETIME_MS / lanes);
    };

    const onVisibility = () => {
      window.clearTimeout(timer);
      if (document.visibilityState === "visible") spawn();
    };

    spawn();
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [mode]);

  const remove = (id: number) => setBubbles((current) => current.filter((b) => b.id !== id));

  return (
    <div className={styles.stream}>
      {/* Screen readers get a short, stable sample instead of a moving stream. */}
      <ul className="visually-hidden" aria-label="Examples of vague client messages">
        {STILL.map((text) => (
          <li key={text}>{text.replace(/[[\]]/g, "")}</li>
        ))}
      </ul>

      {mode === "still" &&
        STILL.map((text, lane) => (
          <p key={text} className={`${styles.bubble} ${styles[`lane${lane}`]}`} aria-hidden="true">
            <Message text={text} />
          </p>
        ))}

      {mode === "stream" &&
        bubbles.map((b) => (
          <p
            key={b.id}
            className={`${styles.bubble} ${styles.rising} ${styles[`lane${b.lane}`]}`}
            aria-hidden="true"
            data-watch={b.watched ? "" : undefined}
            onAnimationEnd={() => remove(b.id)}
          >
            <Message text={b.text} />
          </p>
        ))}
    </div>
  );
}
