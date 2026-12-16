# BriefReady • Phase 6 engineering record
16 December 2026 | Local Python clone | Extraction and neural verifier

## What changed for users

On 500 reserved synthetic briefs, the Phase 4–5 backend passed 536 of 1,500 specified checks. The new backend passed 1,400, gaining 864 and losing none. It found the requested scope more reliably and separated tentative features from agreed ones. The biggest remaining problems were the boundaries of phrases describing possible features and approximate spending. The frontend, browser fallback and live website were untouched. To see the changes in a working app the clone must use the Python backend with its matching model files.

| Test | Earlier | First freeze | Final |
|---|---:|---:|---:|
| Reserved synthetic set | 536/1,500 | 1,400/1,500 | 1,400/1,500 |
| Earlier regression set | 210/300 | 242/300 | 242/300 |
| Additional conversational checks | 45/90 | 76/90 | 77/90 |
| All three targets passed on reserved briefs | 0/500 | 400/500 | 400/500 |

On the reserved set, confirmed hits rose from 36 to 500, unclear hits from zero to 400 and missing-field hits stayed at 500. Removing the easy missing checks gives 36/1,000 versus 900/1,000. Missing decisions always lacked a quote and used only three field types. Scores cover three selected probes per brief. They do not measure all extra claims, semantic correctness, exclusion polarity, usefulness of the resulting brief or user satisfaction.

Median local processing time rose from 3.6045 to 5.1525 ms in the final comparison. The 95th percentile rose from 4.859 to 7.290 ms. The first frozen run measured 4.461 and 6.083 ms respectively. These are single CPU runs with no network or rendering. Timing varies and there is no demonstrated speed improvement.

## How to interpret the evidence

The reserved examples were held out of training and loaded for scoring after the first freeze. Their authoring templates and vocabulary were known from Phase 4. The 500 rows have only 25 project families, use two recurring sentence patterns and share the generator and missing questions with development. Simple imperative verbs make explicit requests easier to find. This provides a controlled check with substantial template bias. The older 100 examples were previously examined. The extra 30 short requests were written during this phase after the first freeze. None of these sets represent independently reviewed customer traffic.

We also supplied each model with the correct reference phrase or missing question to separate classification from finding text. The earlier model scored 1,020/1,500 with macro F1 0.6079. The new one scored 1,500/1,500 with macro F1 1.0000. This simplified task supplies boundaries and clear cue words. The real pipeline must discover them. The final label remains rule-controlled. Retraining alone cannot be credited with the end-to-end gains. Both the signals and training examples changed together. No model-based veto was added.

All 100 remaining reserved misses concern 50 tentative feature and 50 approximate budget phrases. A short matched cue can fail the full-span test, such as finding “near ₹73,000” inside “could we stay near ₹73,000”. The system should eventually distinguish partial evidence from absent evidence and be evaluated on varied human-labelled requests. The error CSV also contains 58 earlier regression misses and 13 conversation misses. Future comparisons need a fresh independent test set.

## Data, labels and model

I inspected the 100 category-specific confirmed options (20 per category, including repeats across categories) and a 15-row sample, three per category, using random seed 6 separately per category. I checked all development rows programmatically for synthetic provenance, development split, family prefix, normalized uniqueness, exact non-overlapping spans, consistent inclusion or exclusion language and conflicting cues for the selected missing decision. All 5,000 passed. No source labels were rewritten. These checks cannot replace independent human review. The earlier 20 source records were retained.

Only the development CSV and the original JSONL supply training pairs. The 10,000 interaction log, ratings, holdout, 100 regression examples and 30 conversational examples are excluded. The 192 original pairs and 15,000 development pairs yield 15,192 examples. The seed-42 split assigns 16 of 20 project families in each category to training and 4 to validation. The original records are split 16/4 by ID. In total there are 96 training groups (4,016 briefs, 12,156 pairs) and 24 validation groups (1,004 briefs, 3,036 pairs). The same wording templates can cross these groups. Validation accuracy and macro F1 were 0.9993. These are internal diagnostics.

The PyTorch architecture, feature width, classification targets, class weighting, AdamW settings and seed were retained. I reduced training from 45 to 10 epochs and raised the batch size from 32 to 128 because the dataset grew from 192 to 15,192 pairs. No hyperparameter search used the holdout. The new checkpoint and metrics must travel together. The existing Git ignore list excludes .pt from ordinary Git adds. The ZIP includes the checkpoint.

## Change ledger

See changes.diff for the exact edits to inherited text and inventory.csv for SHA-256 hashes of all parent and final files except the inventory itself. All new paths below are in the clone.

* backend/development.py reads and validates the development table, converts two exact spans and one missing question per request to the existing pair format and fails on broken assumptions. It expects this 5,000-row snapshot.
* backend/train_models.py accepts explicit data for the expanded run while preserving the original helper default used by prior tests. It groups the split by source or project category, counts actual requests, records the extra input digest and changes epochs and batch size.
* backend/scope_signals.py defines reusable uncertainty, visual, currency and date patterns. A conflict requires multiple distinct amounts or dates with contrast cues. Milestone, installment and range cues suppress some false alarms. These heuristics do not implement general temporal reasoning.
* backend/dl_verifier.py updates the text encoder version to text-v3. Vague and hedge features use more text cues, and a previously zero slot now indicates potential conflict. No expected status is supplied as an input. Old weights will not load under this encoder.
* backend/extractor.py stops a following optional clause from changing a preceding firm feature, narrows exclusion spans to the nearest negation and matched item, and calls the new refinement pass before returning candidates.
* backend/scope_review.py splits local scope around punctuation and qualification cues, checks questions and contradictions, removes disputed confirmations, preserves explicit negative decisions, broadens direct deliverable extraction, extends short legacy quotes where compatible and removes orphaned vague-hit links. Long or complex clauses may still be missed. The post-freeze adjustment separates clauses at “but” unless a possible date or amount conflict needs both sides.
* backend/artifacts/dl_verifier.pt and dl_metrics.json are the new local checkpoint and metrics. The previous pair remains in the Phase 4–5 archive.
* lab/phase6/test_phase6.py adds 15 checks including parameterized tests for deliverables, negation, tentative questions, mixed-language phrases, date and price contradictions, separate milestones, split isolation and a contrast boundary. Existing tests were left intact. The first expanded run found an exclusion title overwritten for “No blog needed” and a Hindi translation reduced to “translation”. Preserving the earlier title and expanding compatible feature quotes fixed those errors. The first failure trace is initial_failures.txt. The final tests.txt records 29 passes and one FastAPI test client deprecation warning. scoreboard.txt records 12 passed cases with 31 expected items.
* lab/phase6/freeze.py records backend source and artifact hashes for each clone. freeze-initial.json and freeze.json identify the two snapshots. evaluate.py checks these hashes, enforces dataset separation and scores the two main sets offline. conversation.txt uses square brackets for confirmed phrases and braces for unclear text. conversation.py removes the markers before execution. report.py joins by dataset, brief, expected label and target, then creates the three user-facing CSVs.
* The six before/after raw CSVs store stage outputs. training.json is the training printout. The frozen directory preserves the first revised source file affected by the later correction, tests, hashes and reports. To reproduce that snapshot, use a disposable copy, restore frozen/scope_review.py to backend/scope_review.py and use the initial freeze manifest. The final extra contrast test was added after this snapshot.
* Conversation C04 initially lost Stripe checkout because “customer profiles would be nice to have” affected the whole sentence. That result triggered the contrast fix. The corrected conversational result is a regression measurement after tuning. The reserved and earlier aggregate check scores remained unchanged on rerun. No second training run was done.

## Reading the CSVs

BriefReady-phase6-metrics.csv contains one row per dataset and version. The confirmed, unclear and missing columns count passed checks. quoted_pct excludes missing probes. all_three counts briefs that passed all three. Only reserved rows have supplied-target model metrics.

BriefReady-phase6-comparison.csv pairs 1,890 checks. Each row has input text, expected class, target and the earlier and revised quote, status, title, supplied-target prediction, extracted-candidate prediction and elapsed time where measured. Duration repeats for three checks per request. Unmatched means no single exact-offset finding contained the full phrase, or no qualifying core missing field was returned. The shortest containing span wins. A blank prediction means no matched candidate or a test without supplied-target scoring. Change is retained, gained, lost or still_failed. BriefReady-phase6-errors.csv filters all 171 remaining failures.

## Reproduction in disposable copies

Use Python 3.12 on Linux, the pinned CPU dependencies in lab/requirements.txt and two sibling directories named BriefReady-phase45 and BriefReady-phase6. Run from the Phase 6 root. The following uses the packaged weights. Reports are regenerated in the working clone. For retraining run python -m backend.train_models in another copy first. It overwrites the checkpoint. Preserve the historical manifests and create a new manifest with freeze.py before evaluating regenerated weights if hashes differ.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider backend/tests lab/test_lab.py lab/phase6/test_phase6.py
python scoreboard.py
scripts="$PWD/lab/phase6"
(cd ../BriefReady-phase45 && python "$scripts/evaluate.py" before && python "$scripts/conversation.py" before)
python "$scripts/evaluate.py" after
python "$scripts/conversation.py" after
python "$scripts/report.py"
```

The earlier Phase 4–5 tables and reports are historical snapshots. Reuse the prior clone for their exact checkpoint checks. The Phase 6 comparison did not rerun those 10,000 tasks. Rollback consists of reopening the unchanged parent ZIP. No migration is required.
