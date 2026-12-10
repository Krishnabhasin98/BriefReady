# BriefReady

Paste a vague client request. BriefReady splits it into points, labels each one **Confirmed**, **Unclear** or **Missing**, quotes the client's exact words as evidence, flags vague words, and drafts a brief and a short list of questions to send back. It never fills a gap with a guess: anything not confirmed reads "To be confirmed" and becomes a question.

> **Status (10 Dec 2026, Round 2 build window):** the site runs end to end. Analysis goes to the team's Python server (`backend/`) when it is running, and otherwise to the team's rule engine in the browser (`src/engine/`). The page says which one answered; with the browser engine, the trained verifier and web discovery do not run and the UI says so.

## Run it

```bash
npm install
npm run dev        # http://localhost:3000
npm test           # unit tests (Vitest)
npm run typecheck
npm run lint
```

Click **Try an example**, then **Analyse request**. Results open in five tabs: Review, Brief, Questions, Verdict (clarity score, what's still open, advisories, delivery checklist, suggestions, roadmap, PDF/Markdown export, re-check, and feedback), and **Recommend & Cost** (three execution paths powered by Adaption AI live/cached web benchmarks, step-by-step next-action playbook, and interactive `INR` / `USD` Cost & Effort Estimate Calculator). Every tab includes a persistent **Export PDF** button in the top bar (using the ReportLab engine with embedded Adaption AI, WeCode Coders · CodeEncoders, and CodeArceus marks when online, or an offline binary PDF fallback).

### The Python server (optional)

```bash
pip install fastapi uvicorn torch scikit-learn python-dotenv reportlab pytest
cp .env.example .env          # API keys are optional; leave blank to run offline
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Next.js forwards `/api/*` to `BRIEFREADY_API_URL` (default `http://127.0.0.1:8000`, see `next.config.ts`). With the server running you also get the branded PDF, re-check with a note, and feedback. Without it, everything else still works and the report downloads as Markdown.

### Seeing each UI state

Add `?mock=<scenario>` to the URL to replay the old fixed sample: `sample`, `error`, `ratelimit`, `invalid`, `slow` (over 15 s, shows Cancel) or `notarequest`.

## How it fits together

| Path | What it does |
| --- | --- |
| `src/lib/contract.ts` | The API contract as Zod schemas, from the 8 Dec backend design. Every response is schema-checked, and every quote must sit exactly at its `start`/`end` offsets, or the result is not shown. |
| `src/lib/api.ts` | Server first, browser engine as fallback; schema and quote-offset check on every result. |
| `src/lib/adapter.ts` | Converts the team engine's result into the contract; drops any finding whose quote isn't at its offsets. |
| `src/lib/server.ts`, `src/lib/clientPdf.ts` | Calls to the Python server (`health`, `analyze`, `reanalyze`, `recommend`, `pdf`, `feedback`), plus pure-TS offline PDF fallback builder. |
| `src/lib/planner.ts` | Offline Recommender Engine fallback and interactive INR/USD Project Cost & Effort Calculator. |
| `src/lib/localVerdict.ts`, `src/lib/report.ts` | Verdict when the server is offline; Markdown report. |
| `src/engine/` | **Team code:** the in-browser rule engine (from the team share). |
| `backend/`, `datasets/`, `scripts/expand_dataset.py` | **Team code:** FastAPI + PyTorch Triple Verification Engine, `/api/recommend`, ReportLab PDF generator, trained verifier scripts, datasets. |
| `src/lib/mock.ts` | **Mock data,** only for `?mock=` states. |
| `src/lib/workspace.ts` | Edit rules: nothing becomes Confirmed without a quote unless the user marks it "Confirmed by me"; human edits are marked; new points start as Missing. |
| `src/lib/brief.ts` | Builds the brief and checklist from Confirmed points only, on the client, so edits reflow instantly. |
| `src/lib/highlight.ts` | Splits the request into text segments from server offsets. No HTML is injected. |
| `src/lib/checklists.ts` | Draft must-know lists per project type (owned by the research member). |
| `src/components/` | Landing hero, paste screen, Workspace (`Review`, `Brief`, `Questions`, `Verdict`, `Recommend & Cost` tabs), and partner branding (**Adaption AI**, **WeCode Coders · CodeEncoders**, **Made by CodeArceus**). |
| `public/brand/`, `scripts/`, `art/`, `public/hero/` | Official brand logos (`adaption`, `wecoders`, `codearceus`) and hero character layers. |

## Push to GitHub Safely

`.gitignore` automatically excludes `.env*` (keeping your local API keys private while tracking `.env.example`), `node_modules/`, `.next/`, `__pycache__/`, `*.pyc`, `datasets/*cache.json`, `datasets/feedback_log.jsonl`, `*.pt`, and `*.zip`:

```bash
git init
git status        # confirm .env is NOT listed
git add .
git commit -m "BriefReady Triple Verification Engine — CodeArceus"
```

Drafts are saved in this browser only (`localStorage`), never sent anywhere.

## Disclosure

- **Boilerplate:** the first commit is the unmodified output of `create-next-app@16.5.1` (TypeScript, App Router, ESLint, no Tailwind).
- **Libraries:** Next.js 16, React 19, Zod 4, Vitest 5. Fonts from Google Fonts via `next/font`: Anton, Inter, Inter Tight, IBM Plex Mono, Newsreader, Sniglet.
- **AI-generated code:** the frontend code in this repo was written with Claude (Anthropic) through Claude Code, working from the team's own design docs and mockups, and reviewed by the team. Commits made this way carry a `Co-Authored-By: Claude` trailer.
- **Team code imported on 10 Dec:** `backend/`, `datasets/`, `scripts/expand_dataset.py` and `src/engine/` were written by the team in a separate Vite app and shared as a zip on 10 Dec; they were copied in unchanged (commit "import the team's backend…"). About 15 files in that share are dated **8 Dec, before the Round 2 build window**, including parts of the rule engine (`segments.ts`, `exporter.ts`). **TODO before submission:** the team should confirm which parts predate the window and how they were made. The Python dependencies are FastAPI, PyTorch, scikit-learn, ReportLab and python-dotenv.
- **Model weights:** `backend/artifacts/dl_verifier.pt` is a PyTorch file trained by the team with `backend/train_models.py`. It is not committed (`*.pt` is in `.gitignore`): run `python -m backend.train_models` to rebuild it, or get a copy from the team. It loads with Python's pickle format, so only load copies from the team. Without it the backend still runs, with the DL verifier off.
- **No templates or UI kits** were used for the interface.
- **Design inspiration:** the landing hero's layout (giant type behind a flat figure, framed edges, vertical side labels) was inspired by a third-party Framer site screenshot the team shared. No artwork, text or code from that site was copied.
- **Hero character:** the illustration comes from `art/hero-reference.png`, a full landing-page image the team supplied on 10 Dec (its filename suggests an AI image generator). `npm run art:character` (`scripts/extract-hero-character.mjs`, using sharp) cuts the figure out and splits it into transparent layers in `public/hero/`, rebuilding the areas behind the hands and sweat drop. Only those two layers are animated, with CSS. **TODO before submission:** state who or what tool made the image.
