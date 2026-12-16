# BriefReady Phase 7 | Corrections and model review
16 December 2026 • Local experimental clone • Start here

## Result

The Verdict tab can collect a correction to a quoted finding or an overlooked phrase. A local reviewer decides which submissions can enter training. Ratings and free-form feedback retain their original behaviour. The active model remains the Phase 6 checkpoint. No production site, real user records or previous archives were changed.

A temporary trial submitted three fictional examples. Two approvals and one rejection produced a candidate with two additional training pairs. The two models tied at 3,034 correct out of 3,036 validation pairs, macro F1 0.999341 and one false confirmation each. The promotion command refused the tie. Only the trial report is retained. No accuracy increase is claimed. The scores measure verifier classification with supplied evidence, not complete brief extraction. The dataset is mostly templated and already near saturation.

## Run locally

Use separate terminals in the extracted project directory. Tested on Linux with Python 3.12, Node 24 and Next.js 16.5.1. The CPU dependency list is inherited from the previous phase.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r lab/requirements.txt uvicorn==0.52.1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```bash
npm ci --ignore-scripts
npm run build
npm run start -- --hostname 127.0.0.1
```

Open http://127.0.0.1:3000 and analyse a fictional request. The build uses Google Fonts and may need internet access. Leave web discovery keys unset for a local demo. The existing browser fallback cannot submit learning examples.

1. Try “Build a website for the art library. Maybe a blog. The archive should display shelf numbers.”
2. Open Verdict, then Suggest a correction. Select a finding to change between confirmed and unclear, or choose A phrase was missed and paste “shelf numbers” without quotation marks.
3. Pick the proposed status for an omitted phrase and explain why. Use only content you have permission to share. The checkbox permits storing the entire original request alongside the correction for review and potential training.
4. Submit. The acknowledgement means queued. It leaves the current brief unchanged. The separate re-check action remains available for editing the current analysis.

## Reviewer workflow

Run these commands locally in the Python environment from the project root. The CLI is for a trusted operator with access to the clone. It displays request content. Use fictional data on shared screens. Replace example IDs with values returned by the preceding commands.

```bash
python -m backend.review_cli list
python -m backend.review_cli approve REVIEW_ID --reviewer "Demo reviewer" --reason "Client explicitly requires the shelf number"
python -m backend.review_cli reject OTHER_ID --reviewer "Demo reviewer" --reason "Too ambiguous to label"
python -m backend.review_cli list --state approved
python -m backend.review_cli export .learning/approved.csv
python -m backend.review_cli train
```

Approve only after checking consent, privacy, exact quotation, meaning, near-duplicates and contradictions. Use one decision per record. Each review stores the operator-supplied name, rationale and UTC timestamp. There is no public review endpoint. Existing training and known evaluation requests are blocked at approval after punctuation and case normalization. This does not catch paraphrases. The export contains sensitive source text and refuses to overwrite an existing file. A leading apostrophe protects formula-like text in spreadsheet viewers. Training uses SQLite records directly.

Training always starts from the same base corpus plus all approved examples. The original grouped validation split stays fixed. A new folder under .learning/models contains the weights, metrics and comparison.json. The eligibility rule requires strictly higher validation macro F1, at least the same number of correct answers, and no additional false confirmations. The previous model and candidate must use the same validation pairs. No automatic replacement occurs. Before promotion examine the report and run independent regression checks, particularly on real consented language. The gate alone cannot guarantee better briefs.

```bash
python -m backend.review_cli promote RUN_ID
python -m backend.review_cli rollback
```

These are alternative actions. Promote selects an eligible candidate only when its parent matches the selected checkpoint. Rollback selects the bundled Phase 6 checkpoint. Restart the Python process after either action, then check model_version at http://127.0.0.1:8000/api/health. The active selector is replaced atomically. It is read on initialization. Use review_cli train for candidates. The earlier backend.train_models command is a separate baseline rebuild command that writes to backend/artifacts.

## Scope and limits

- Consent is required for a new correction. The full request, finding ID, quoted evidence, original status, raw model class when available, proposed status, reason, model hash and timestamps are kept locally. A deterministic request-and-checkpoint hash groups repeats. It is not an authentication token. Corrections are separate from anonymous star ratings and do not identify users.
- Submitted findings are checked again through the local pipeline with web discovery disabled. A changed model or non-reproducible quote can require a fresh analysis. The server rejects direct unchanged labels, common contact patterns, duplicate evidence at approval, and repeated decisions. Exact repeat submissions are acknowledged without another queue row. A previously rejected duplicate cannot be resubmitted with just a different reason.
- Corrections cover evidence-backed confirmed and unclear classes. An omission adds a classification example. The extractor still needs a rule that finds the phrase in the first place. Missing-field suggestions, deletion and manual user-only findings are outside this training path. Final statuses remain rule-controlled.
- This prototype assumes a trusted single-host environment. SQLite stores plaintext in .learning/reviews.sqlite. No automated deletion, user identity verification, encryption layer, public moderation dashboard or distributed storage was added. The contact filter is incomplete and can flag long numbers. Use synthetic data until access, retention, redaction and persistence are configured for your environment. Privileged operations trust the local filesystem and operator. Do not publish .learning or its exports.
- Historical CSVs, reports and checksums from earlier phases are preserved as snapshots. The older freeze scripts check the previous backend source and may reject a later clone. Use their original archives for reproduction.

## Implementation ledger

The exact changes to the nine inherited files are in lab/phase7/changes.diff. The inventory there lists SHA-256 hashes and byte counts for every packaged file except itself. New files appear in full in the ZIP.

| File | Change |
|---|---|
| .gitignore | Excludes .learning, including private database files, local exports, selectors and candidate runs. |
| backend/learning.py | New typed correction schema, request fingerprints, evidence replay, consent and contact checks, SQLite transactions, duplicate constraints, review decisions, protected-corpus checks and conversion to training pairs. |
| backend/main.py | Returns analysisId for loaded server analyses and reanalyses, adds the model hash to health, and adds POST /api/feedback/corrections with validation errors. Existing rating endpoints are unchanged. |
| backend/schemas.py and src/engine/types.ts | Add the same optional analysisId to the Python and TypeScript response types for compatibility with older results. |
| backend/train_models.py | Adds optional corrections and output directory. Splits the base corpus before adding approved training groups. Corrects validation-group counting for the expanded set and writes candidate weights and metrics into the supplied directory. |
| backend/dl_verifier.py | Loads a selected version when present, exposes the weight digest, verifies compatible weights and falls back to the bundled pair for absent or invalid selection metadata. |
| backend/review_cli.py | New local list, approve, reject, export, train, promote and rollback commands. Compares both checkpoints on identical validation pairs and blocks stale or ineligible candidates. |
| src/lib/server.ts | New request helper with timeout, receipt handling, duplicate messaging and retryable error reporting. |
| src/components/workspace/CorrectionForm.tsx | New opt-in form with exact evidence, label selection, reason, permission, submission progress and accessible status messages. |
| src/components/workspace/VerdictActions.tsx | Mounts the form for online server analyses with an ID. Resets form state on a new analysis. |
| src/components/workspace/verdict.module.css | Adds spacing, responsive field widths, checkbox alignment and wrapping for long evidence. |
| lab/phase7/test_learning.py | Tests rejection cases, consent, duplicate submission, review state, export, protected data, comparison thresholds and model selection. The positive promotion test uses deliberately constructed fixture metrics and disposable weights. |
| lab/phase7/trial.py and trial.json | Actual isolated retraining, rejection of an ineligible candidate, rollback check and measured comparison. Run IDs and times are specific to that temporary test. |
| lab/phase7/browser.py and browser.txt | Local Chromium test using temporary storage, API port 8000 and UI port 3177. Desktop omitted-phrase and 390-pixel selected-finding submissions produced two pending rows. |
| lab/phase7/tests.txt, scoreboard.txt and frontend.txt | Final results for 41 Python tests, 12 scoreboard cases with 31 expected items, 37 frontend tests, lint, type checking and production build. One inherited FastAPI test-client deprecation warning and npm environment notices remain. |
| lab/phase7/initial-typecheck.txt and initial-lint.txt | The first check lacked generated LayoutProps. Running Next typegen resolved it. Lint caught an imported but unmounted form. I added the missing render block and repeated the checks. |
| BriefReady-phase7-guide.md, lab/phase7/changes.diff and lab/phase7/inventory.csv | Runbook, precise parent edits and file integrity ledger. |

## Reproduce the checks

Start from a clean clone without a selected model. Keep ports 8000 and 3177 free during the browser test. The test itself starts and stops both processes. The isolated test runs leave the application database empty.

```bash
python -m pytest -q -p no:cacheprovider backend/tests lab/test_lab.py lab/phase6/test_phase6.py lab/phase7/test_learning.py
python scoreboard.py
python -m lab.phase7.trial
npx next typegen
npm run lint
npm run typecheck
npm test
npm run build
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -m lab.phase7.browser
```

The system Chromium launcher and default Playwright browser were missing locally. I used an isolated @sparticuz/chromium 158.0.1 executable via CHROME_BIN for the final test. No package manifests or lockfiles changed. The archive excludes node_modules, .next, generated type files, runtime storage, test databases and temporary models. Both the original and the Phase 6 archive were verified by checksum.
