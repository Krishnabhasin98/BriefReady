# BriefReady • Phase 8 analytics
16 December 2026 | Local experimental clone

## Open the dashboard

For an offline demonstration, download BriefReady-dashboard.html and open it in a desktop browser. The file includes its charts, styling and selected synthetic records. No installation, backend or external chart service is required. Inside the clone the same file is public/BriefReady-dashboard.html. The running app also links to /dashboard through Analytics on the home page.

**Suggested 90-second walkthrough**

1. On Overview, choose Phase 4–5 and then Phase 6. The reserved check pass rate changes from 35.7% to 93.3%. The ring shows that 400 of the 500 briefs passed all three checks. Select the first or third bar pair to see the two scenario groups where checks still failed.
2. Change Dataset to Conversational and compare 45/90 with 77/90. This was a 30-brief spot check and informed one development fix. Reset filters.
3. Open Model metrics. Toggle versions to compare the two confusion matrices. Point out the difference between classifying a supplied target and finding the right text in the first place.
4. Open Error explorer. Search E0001 and select Inspect to compare both outputs against the highlighted phrase. Export CSV saves all matching rows across pages.
5. In Simulation, switch from Interactions to Unique briefs to remove repeat visits. Choose Hinglish and filter by rating. These are automated ratings on the previous pipeline.
6. Model registry shows the archived Phase 7 trial. The two models tied, so the original stayed selected. For the actual local queue and model controls, follow the operator setup below.

## Data boundaries and calculations

| View | Source and calculation |
|---|---|
| Overview | Phase 6 paired comparison CSV. One confirmed, unclear and missing target per brief. A pass requires the final status to equal the reference. Missing spans count as failures. The outcome ring groups each brief by its number of passes. Timing uses one value per timed brief. Cases without timing are excluded. |
| Model metrics | The 500 reserved briefs are the only set with reference-input predictions for both models. Accuracy is correct predictions divided by 1,500, or the filtered count. Per-class precision uses predicted totals and recall uses actual totals. F1 is their harmonic mean. Macro averages give the three classes equal weight. Zero denominators produce zero. The reference text or missing question was supplied to the classifier. |
| Error explorer | The current version’s failed targets. Category, version, dataset, label and search narrow the list. The top breakdown describes the selected dataset, version and category before the list-specific target and search filters. Unmatched includes partial evidence that fails strict containment. |
| Simulation | A compact subset of the 10,000-row Phase 4–5 CSV. Usernames, sessions and ratings are simulated. The first occurrence is used for unique counts. Automated ratings run from 3 to 5 in this batch because the missing-field check always passed. The selected language is the scenario label. |
| Review queue | Local, operator-only counters, rating statistics and correction records. Server calls include tests and repeated analyses. Counts do not establish unique users. Corrections and star ratings are separate. Refresh fetches current data. |
| Model registry | The archived synthetic trial remains distinct from local candidate history. The running hash and selected hash can differ until restart. A candidate’s eligibility is determined by the Phase 7 validation policy. |

There are 1,890 checks on 630 synthetic briefs. Reserved results were 536 → 1,400 of 1,500. Regression results were 210 → 242 of 300. Conversational results were 45 → 77 of 90. The selected benchmarks share templates and have no independent human validation. Do not present the figures as real-world accuracy or user adoption. Phase 7 retained the Phase 6 weights. A future local promotion does not rewrite historical benchmark snapshots.

Category applies across public views. The dataset picker applies to Overview and Error explorer. Model metrics always uses the reserved set. The version picker changes single-version summaries while paired charts retain both series. CSV exports include both versions for paired checks and the selected rows for Simulation. The four public views export evidence rows, not screenshots or live reviewer data. The HTML embeds synthetic inputs, so distribute only a version built from material intended to be public.

## Run the complete clone

Tested on Linux with Node 24, Next 16.5.1 and Python 3.12. Use two terminals at the extracted clone root. The Linux CPU requirements are inherited. For public analytics alone, the frontend works without the API. For private tools run the backend first. Leave third-party discovery keys unset during demonstrations.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r lab/requirements.txt uvicorn==0.52.1
export BRIEFREADY_OPERATOR_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
printf '%s\n' "$BRIEFREADY_OPERATOR_KEY"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep the printed value private. Do not display it during a screen share. Start the frontend in a separate terminal.

```bash
npm ci --ignore-scripts
npm run build
npm run start -- --hostname 127.0.0.1
```

Visit http://127.0.0.1:3000/dashboard. Unlock Review queue with the key from the backend terminal. The key stays in page memory. Use Lock before presenting the public screens. Stopping the backend and removing BRIEFREADY_OPERATOR_KEY disables the private routes on the next start. Without the key the public dashboard still works.

**Operator workflow**

- Create a fictional case through the normal request screen and submit a correction from Verdict. Review the original request, quote, proposed label and reason. Enter a reviewer name and rationale to approve or reject. A decision changes local review state and is final under the Phase 7 rules. Do not use sensitive client material.
- In Model registry, confirm training only after checking the approved records. A single local Python process trains on the original corpus plus approved corrections. No automatic promotion occurs. To qualify, validation macro F1 must rise, correct labels cannot decrease and false confirmations cannot increase. A current eligible run can be selected with Promote. Restore Phase 6 selects the bundled checkpoint. Restart Python to apply either selection. Keep the same environment key until you lock the interface.
- The review database and model directories remain in .learning. The existing reviewer CLI remains available. This is a trusted-machine prototype. Run locally with one backend worker. Do not expose the operator service through public tunnels or a public reverse proxy. The shared key is not a multi-user account system. Local records are plaintext. The operator browser receives the full local review list when unlocked. Activity counters contain only call type, count and sum of clarity scores. They start when the key is enabled and include no retroactive history.

## Engineering ledger

All work was performed in a new clone created from the Phase 7 archive. lab/phase8/changes.diff contains the exact edits to inherited text files. lab/phase8/inventory.csv records each packaged path, size and prior and current SHA-256 digests except for the inventory itself. The previous archive SHA-256 was 832ca4fa7c0c21d8727be90f194dcdfedf143b9a04f723e390a77c90ad3b1e56. The original upload SHA-256 was 94969b680bfab89784fe119befbd664dea3ccb0dfef67e4702192228ac6bd7f0.

| Path | Edit or addition |
|---|---|
| src/components/Hero.tsx | Adds the Analytics navigation link without changing request submission. |
| src/components/hero.module.css | Adds space for the link, preserves the compact mobile navigation and adjusts small-screen spacing and type. |
| next.config.ts | Maps /dashboard to the generated HTML while preserving the API rewrite. |
| backend/main.py | Registers operator routes only for a configured key of at least 32 characters. Adds aggregate counters to completed analysis and recheck calls in that mode. |
| backend/activity.py | Adds an SQLite table with atomic count and clarity increments. A failed metrics write logs a warning and leaves analysis available. |
| backend/operator_api.py | Adds opt-in state and action endpoints. Checks the local connection, origin when present and request key. Disables caching, restricts actions, serializes operator actions and delegates review and model decisions to Phase 7 logic. |
| dashboard/build.py | Reads the paired comparison, reserved styles, simulation records, Phase 7 trial and model digest. Asserts expected totals, checks the bundled weights and embeds the curated fields with markup escaping. No .learning data is read. |
| dashboard/shell.html | Provides the standalone document, inline brand mark, navigation, filter and content regions and native detail dialog. |
| dashboard/style.css | Adds the navy, teal, cream and coral palette, responsive navigation, bar groups, outcome ring, matrix, cards, keyboard focus, scrollable tables and dialogue styling. |
| dashboard/app.js | Implements all six views, filtering, arithmetic, CSV escaping, keyboard and pointer chart interaction, error inspection, local unlock, reviewer decisions, confirmation dialogs, model controls and lock. Browser callbacks are explicitly registered to resolve the initial inline-handler lint warnings. |
| public/BriefReady-dashboard.html | Generated offline snapshot and frontend asset. Rebuild after editing the source files. No new npm or Python runtime dependencies were added. |
| lab/phase8/test_dashboard.py | Checks that routes are off by default, rejects unauthorised actions, verifies local counts and recomputes the published benchmarks. |
| lab/phase8/browser.py | Runs the downloaded file and a local Next/FastAPI pair. Exercises chart controls, search, pagination, export, empty results, desktop and mobile-width overflow, private reviews, training, baseline selection and locking in temporary storage. |
| lab/phase8/frontend.txt, tests.txt, browser.txt, scoreboard.txt | Build, type checking, lint, unit tests, browser smoke tests and historical scoreboard output. |
| BriefReady-phase8-guide.md, lab/phase8/changes.diff, lab/phase8/inventory.csv | User instructions, precise code changes and archive integrity records. |

## Verification and rebuilding

The production build, type check, lint, 37 frontend tests, 45 Python tests, 12 scoreboard cases and browser smoke test passed. Testing used Chromium with a temporary backend key, two fictional corrections, one approval, one rejection and a disposable training run. No real model was promoted. The smoke test exercised restore, not a live successful promotion. The earlier promotion test uses a controlled fixture. One existing test-client deprecation warning and npm environment notices remain.

```bash
python dashboard/build.py
npx next typegen
npm run lint
npm run typecheck
npm test
npm run build
python -m pytest -q -p no:cacheprovider backend/tests lab/test_lab.py lab/phase6/test_phase6.py lab/phase7/test_learning.py lab/phase8/test_dashboard.py
python scoreboard.py
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -m lab.phase8.browser
```

Run tests with the operator key unset and ports 8000 and 3188 free. CHROME_BIN may identify an alternative Chromium executable. The build used an isolated formatter and temporary dependencies. The distribution excludes browser binaries, local keys, .learning, caches, .next and node_modules. To undo this phase, reopen the unchanged Phase 7 archive. No live service was deployed or modified.
