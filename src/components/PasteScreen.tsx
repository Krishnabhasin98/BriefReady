"use client";

import Image from "next/image";
import { useId } from "react";
import { MAX_INPUT_CHARS, MIN_INPUT_CHARS, PROJECT_TYPES, type ProjectType } from "@/lib/contract";
import { COPY, PROJECT_TYPE_NAMES } from "@/lib/strings";
import { Hero } from "./Hero";
import styles from "./paste.module.css";

interface Props {
  text: string;
  projectType: ProjectType;
  onTextChange: (text: string) => void;
  onProjectTypeChange: (type: ProjectType) => void;
  /** Optional builder notes and reference site, sent along with the request. */
  specs: string;
  referenceUrl: string;
  onSpecsChange: (text: string) => void;
  onReferenceUrlChange: (url: string) => void;
  onAnalyse: () => void;
  onExample: () => void;
  /** Shown when the browser holds a review from earlier. */
  restorable: boolean;
  onRestore: () => void;
  onDiscard: () => void;
}

const MAX_SPECS_CHARS = 4000;

const PLACEHOLDER =
  "Hi! Need a site for my yoga studio, something clean and simple, with class times and a way to book. Hoping to launch next month.";

export function PasteScreen(props: Props) {
  const { text, projectType } = props;
  const ids = { box: useId(), count: useId(), note: useId(), privacy: useId(), specs: useId(), url: useId(), urlNote: useId() };
  const url = props.referenceUrl.trim();
  const badUrl = url.length > 0 && !/^https?:\/\/[^\s.]+\.[^\s]+$/i.test(url);
  const length = text.length;
  const trimmed = text.trim().length;
  const tooLong = length > MAX_INPUT_CHARS;
  const tooShort = trimmed > 0 && trimmed < MIN_INPUT_CHARS;
  const canAnalyse = trimmed >= MIN_INPUT_CHARS && !tooLong && !badUrl;

  return (
    <main className={styles.page}>
      <Hero onExample={props.onExample} />

      <div className={styles.column} id="paste">
        {props.restorable && (
          <div className={styles.restore} role="status">
            <span>You have an unfinished review from earlier.</span>
            <span className={styles.restoreActions}>
              <button type="button" className="link-btn" onClick={props.onRestore}>
                Open it
              </button>
              <button type="button" className="link-btn" onClick={props.onDiscard}>
                Start fresh
              </button>
            </span>
          </div>
        )}

        <div className={styles.brandStrip} aria-label="Powered by Adaption AI, Inkloom AI and WeCode Coders">
          <span className={styles.brandChip}>QUADRA POWER ENGINE</span>
          <div className={styles.brandLogos}>
            <span className={styles.brandBox}>
              <span className={styles.brandLabel}>Powered by</span>
              <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={78} height={26} unoptimized />
            </span>
            <span className={styles.brandBox}>
              <Image src="/brand/inkloom-logo.png" alt="Inkloom" width={84} height={21} unoptimized />
            </span>
            <span className={styles.brandBox}>
              <Image src="/brand/wecoders-logo.png" alt="WeCode Coders" width={38} height={26} unoptimized />
              <span className={styles.brandLabel}>CodeEncoders</span>
            </span>
          </div>
        </div>

        <h2 className={styles.promise}>{COPY.promise}</h2>
        <p className={styles.lede}>
          Paste the client&rsquo;s message. You&rsquo;ll see what they actually confirmed, what&rsquo;s still vague,
          and what&rsquo;s missing, with their own words as proof.
        </p>

        <form
          className={styles.form}
          onSubmit={(e) => {
            e.preventDefault();
            if (canAnalyse) props.onAnalyse();
          }}
        >
          <div className={styles.presetBand} aria-label="One-click test briefs to see Quadra Engine live">
            <span className={styles.presetKicker}>INSTANT TEST PROMPTS:</span>
            {[
              {
                label: "⚠️ Impossible Friday Trap ($500)",
                projectType: "website" as ProjectType,
                text: "Build an e-commerce store with Stripe subscriptions, real-time analytics dashboard, AI chatbot, custom CMS, and mobile app by Friday for $500 using React, FastAPI, Figma and PostgreSQL.",
              },
              {
                label: "🗣️ Hinglish + Vague Hedging",
                projectType: "website" as ProjectType,
                text: "Hume ek modern bakery website chahiye jaldi launch ke liye around ₹20k budget mein. Maybe online ordering aur loyalty points later add kar lenge, clean design rakhna.",
              },
              {
                label: "🎨 Yoga Studio (Missing Copy)",
                projectType: "website" as ProjectType,
                text: "Hi! Need a site for my yoga studio, something clean and simple, with class times and a way to book. Hoping to launch next month.",
              },
              {
                label: "✅ Clear Scoped MVP Brief",
                projectType: "website" as ProjectType,
                text: "We need a 4-page Next.js SaaS marketing site (Home, Pricing, Docs, Contact form) launching 15 Jan 2027. Copy and Figma kit are ready from our team; budget is ₹85,000 fixed, responsive QA complete.",
              },
            ].map((sc) => (
              <button
                key={sc.label}
                type="button"
                className={styles.presetChip}
                data-active={text.trim() === sc.text || undefined}
                onClick={() => {
                  props.onTextChange(sc.text);
                  props.onProjectTypeChange(sc.projectType);
                }}
              >
                {sc.label}
              </button>
            ))}
          </div>

          <label htmlFor={ids.box} className={styles.boxLabel}>
            Client&rsquo;s request
          </label>
          <textarea
            id={ids.box}
            className={styles.box}
            value={text}
            placeholder={PLACEHOLDER}
            onChange={(e) => props.onTextChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && canAnalyse) props.onAnalyse();
            }}
            rows={8}
            spellCheck={false}
            aria-describedby={`${ids.count} ${ids.note} ${ids.privacy}`}
            aria-invalid={tooLong || undefined}
          />
          <div className={styles.boxFoot}>
            <span id={ids.note} className={tooLong ? styles.warn : styles.note} aria-live="polite">
              {tooLong
                ? `That's over the ${MAX_INPUT_CHARS.toLocaleString("en")} character limit. Trim the parts that aren't about the project.`
                : tooShort
                  ? COPY.tooShort
                  : ""}
            </span>
            <span id={ids.count} className={`${styles.count} num ${tooLong ? styles.countOver : ""}`}>
              {length.toLocaleString("en")} / {MAX_INPUT_CHARS.toLocaleString("en")}
            </span>
          </div>

          <fieldset className={styles.types}>
            <legend className={styles.typesLegend}>What kind of project?</legend>
            <div className={styles.typeRow}>
              {PROJECT_TYPES.map((type) => (
                <label key={type} className={styles.type} data-checked={type === projectType || undefined}>
                  <input
                    type="radio"
                    name="projectType"
                    value={type}
                    checked={type === projectType}
                    onChange={() => props.onProjectTypeChange(type)}
                    className="visually-hidden"
                  />
                  <span className={styles.typeName}>{PROJECT_TYPE_NAMES[type]}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <details className={styles.extra} open={props.specs.length > 0 || url.length > 0 || undefined}>
            <summary className={styles.extraSummary}>Add your own notes or a reference site (optional)</summary>
            <label htmlFor={ids.specs} className={styles.boxLabel}>
              Anything else you want to specify?
            </label>
            <textarea
              id={ids.specs}
              className={styles.field}
              rows={3}
              maxLength={MAX_SPECS_CHARS}
              value={props.specs}
              placeholder="For example: I build in Webflow, and they mentioned on a call that they want Hindi too."
              onChange={(e) => props.onSpecsChange(e.target.value)}
            />
            <p className={styles.fieldNote}>Your notes are kept apart from the client&rsquo;s words, so they never count as something the client confirmed.</p>
            <label htmlFor={ids.url} className={styles.boxLabel}>
              Reference site
            </label>
            <input
              id={ids.url}
              type="url"
              inputMode="url"
              className={styles.field}
              maxLength={500}
              value={props.referenceUrl}
              placeholder="https://example.com"
              onChange={(e) => props.onReferenceUrlChange(e.target.value)}
              aria-invalid={badUrl || undefined}
              aria-describedby={ids.urlNote}
            />
            <p id={ids.urlNote} className={badUrl ? styles.warn : styles.fieldNote}>
              {badUrl ? "That doesn't look like a web address. Start it with https://" : "A site the client pointed to. Used by the server's web discovery when it runs."}
            </p>
          </details>

          <div className={styles.actions}>
            <button type="submit" className="btn btn-primary" disabled={!canAnalyse}>
              Analyse request
            </button>
            <button type="button" className="link-btn" onClick={props.onExample}>
              Try an example
            </button>
            <span className={styles.shortcut} aria-hidden="true">
              Ctrl + Enter
            </span>
          </div>

          <section className={styles.featureShowcase} aria-label="Included one-click outputs after analysis">
            <div className={styles.showcaseHead}>
              <span className={styles.showcaseKicker}>INSTANT OUTPUTS ON CLICK</span>
              <span className={styles.showcaseSub}>Every deliverable below opens right on the first screen — zero tab hunting:</span>
            </div>
            <div className={styles.showcaseGrid}>
              <div className={styles.showcasePill}>
                <strong>WhatsApp &amp; Email Composer</strong>
                <span>Warm / Formal follow-up with 1-click wa.me &amp; mailto links</span>
              </div>
              <div className={styles.showcasePill}>
                <strong>Live Readiness % + HTML Receipt</strong>
                <span>Real-time completeness bar &amp; printable client sign-off sheet</span>
              </div>
              <div className={styles.showcasePill}>
                <strong>What-If Simulator &amp; Quote PDF</strong>
                <span>Deadline/budget recalculation, path recommender &amp; spec PDF</span>
              </div>
              <div className={styles.showcasePill}>
                <strong>1–5★ CSV Feedback + ML Retrain</strong>
                <span>Appends structured reviews to CSV &amp; mines error lifts live</span>
              </div>
            </div>
          </section>

          <section className={styles.tripleBand} aria-label="Quadra Power Verification Engine">
            <div className={styles.tripleHead}>
              <span className={styles.tripleKicker}>QUADRA POWER VERIFICATION ENGINE</span>
              <p className={styles.tripleTitle}>Four verified AI engines + 10k feedback data mining so zero unquoted traps enter your brief.</p>
            </div>
            <div className={styles.tripleGrid}>
              <article className={styles.engineCard}>
                <span className={styles.engineNum}>01 · ENGINE A+</span>
                <h3>10k-Mined DB + Dependency Graph</h3>
                <p>Matches vetted domain briefs and uncovers unstated prerequisite features (+hidden hours).</p>
              </article>
              <article className={styles.engineCard}>
                <div className={styles.engineTopRow}>
                  <span className={styles.engineNum}>02 · ENGINE B</span>
                  <span className={styles.adaptionInline}>
                    <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={64} height={21} unoptimized />
                  </span>
                </div>
                <h3>Adaption AI Web Discovery</h3>
                <p>Pulls live market &amp; reference site structures into optional suggestion clusters only.</p>
              </article>
              <article className={styles.engineCard}>
                <span className={styles.engineNum}>03 · ENGINE C</span>
                <h3>PyTorch BriefQuadNet Verifier</h3>
                <p>Zero-Assumption Truth Gate verifies verbatim quote offsets &amp; blocks Hinglish/scope traps.</p>
              </article>
              <article className={styles.engineCard}>
                <span className={styles.engineNum}>04 · ENGINE D</span>
                <h3>Feasibility, ML Effort &amp; CSV Feedback</h3>
                <p>Flags budget/Friday contradictions upfront, predicts hours &amp; logs 1–5★ CSV feedback.</p>
              </article>
            </div>
          </section>

          <p id={ids.privacy} className={styles.privacy}>
            {COPY.privacyNote}
          </p>

          <footer className={styles.makerFooter} aria-label="Made by CodeArceus">
            <div className={styles.makerCard}>
              <span className={styles.makerLogoWrap}>
                <Image src="/brand/codearceus-logo.png" alt="CodeArceus" width={46} height={48} unoptimized />
              </span>
              <div>
                <span className={styles.makerKicker}>MADE BY</span>
                <div className={styles.makerName}>CodeArceus</div>
              </div>
            </div>
            <p className={styles.makerSub}>
              BriefReady Quadra Power Engine (Adaption AI) · Hackathon Partners: Inkloom &amp; WeCode Coders · CodeEncoders
            </p>
          </footer>
        </form>
      </div>
    </main>
  );
}
