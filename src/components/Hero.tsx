"use client";

import Image from "next/image";
import { useEffect, useRef, type RefObject } from "react";
import { HeroCharacter } from "./HeroCharacter";
import { MessageStream } from "./MessageStream";
import styles from "./hero.module.css";

/**
 * Landing hero: a freelancer buried under a client's vague message.
 * Character: HeroCharacter (layered cut-out of the team's reference image). Layout idea
 * (giant type behind a flat figure, framed edges, vertical side labels)
 * was inspired by a reference screenshot Oshnik shared on 10 Dec.
 */

interface Props {
  onExample: () => void;
}

const scrollToPaste = () =>
  document.getElementById("paste")?.scrollIntoView({ behavior: "smooth", block: "start" });

/** How far into the hero's bottom fade the red has washed out: the colour line sits here. */
const FADE_SWITCH_POINT = 0.3;

/** Half the height of the soft cream-to-blue blend, in px (the text is about 27px tall). */
const WIPE_BLEND = 18;

/**
 * Scroll-linked wipe for the pinned name. As the hero's red edge rises past the
 * name, Cosmos Blue fills the letters from the bottom up, following the scroll.
 * Writes a CSS variable directly so scrolling causes no React re-renders.
 */
function useColourWipe(
  fadeRef: RefObject<HTMLElement | null>,
  textRef: RefObject<HTMLElement | null>,
) {
  useEffect(() => {
    const fade = fadeRef.current;
    const text = textRef.current;
    if (!fade || !text) return;
    text.style.setProperty("--blend", `${WIPE_BLEND}px`);
    let frame = 0;
    const update = () => {
      frame = 0;
      const f = fade.getBoundingClientRect();
      const t = text.getBoundingClientRect();
      const edge = f.top + f.height * FADE_SWITCH_POINT;
      // Run the line past both ends of the text so the soft blend fully clears it.
      const split = Math.min(Math.max(edge - t.top, -WIPE_BLEND), t.height + WIPE_BLEND);
      text.style.setProperty("--split", `${split}px`);
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [fadeRef, textRef]);
}

export function Hero({ onExample }: Props) {
  const fadeRef = useRef<HTMLDivElement>(null);
  const brandTextRef = useRef<HTMLSpanElement>(null);
  useColourWipe(fadeRef, brandTextRef);
  return (
    <section className={styles.hero} aria-labelledby="hero-title">
      <nav className={styles.nav} aria-label="Main">
        {/* The slot keeps the name's grid cell; the name itself is pinned to the top-left corner. */}
        <div className={styles.brandSlot}>
          {/* A plain link on purpose: clicking the name reloads the whole page from the top. */}
          {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
          <a
            href="/"
            className={styles.brand}
            onClick={(e) => {
              e.preventDefault();
              window.history.scrollRestoration = "manual";
              window.scrollTo(0, 0);
              window.location.reload();
            }}
          >
            <span ref={brandTextRef} className={styles.brandText}>
              BriefReady
            </span>
          </a>
        </div>
        <button type="button" onClick={scrollToPaste}>
          Paste a request
        </button>
        <button
          type="button"
          onClick={() => {
            onExample();
            scrollToPaste();
          }}
        >
          Try an example
        </button>
      </nav>

      <div className={styles.railLeft} aria-hidden="true">
        <span>01 / 03</span>
        <span>The vague brief</span>
      </div>
      <div className={styles.railRight} aria-hidden="true">
        <span>Confirmed · Unclear · Missing</span>
        <span>Client, 23:47</span>
      </div>

      <h1 id="hero-title" className={styles.title}>
        Your client said &ldquo;make it modern&rdquo;. BriefReady finds out what they meant.
      </h1>

      <p className={styles.giant} aria-hidden="true">
        <span>MAKE IT</span>
        <span>MODERN.</span>
      </p>

      <HeroCharacter className={styles.figure} />

      <MessageStream />

      <div ref={fadeRef} className={styles.fade} aria-hidden="true" />

      <div className={styles.partnerPill} aria-label="Quadra Power Verification Engine powered by Adaption AI, Inkloom AI, and WeCode Coders">
        <span className={styles.partnerTag}>QUADRA ENGINE</span>
        <span className={styles.partnerBadge}>
          <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={70} height={24} unoptimized />
        </span>
        <span className={styles.partnerSep} aria-hidden="true">×</span>
        <span className={styles.partnerBadge}>
          <Image src="/brand/inkloom-logo.png" alt="Inkloom" width={84} height={21} unoptimized />
        </span>
        <span className={styles.partnerSep} aria-hidden="true">×</span>
        <span className={styles.partnerBadge}>
          <Image src="/brand/wecoders-logo.png" alt="WeCode Coders" width={36} height={24} unoptimized />
        </span>
      </div>

      <button type="button" className={styles.cta} onClick={scrollToPaste}>
        Untangle a request
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
          <path d="M7 1v11M2 7l5 5 5-5" />
        </svg>
      </button>
    </section>
  );
}
