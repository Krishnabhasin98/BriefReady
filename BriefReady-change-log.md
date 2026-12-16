# BriefReady • Phase 2 and 3 engineering record
16 December 2026 • Experimental clone only • Start here

## Decision for the team

Prioritize extraction coverage before increasing simulated traffic. In an offline evaluation of 100 newly written synthetic briefs, the revised neural model correctly classified two more matched checks. Both systems returned the same final status for all 300 checks. The current rules decide the status, so there is no measured improvement to the final brief on this benchmark.

| Check | Original retrained | Revised |
|---|---:|---:|
| Training pairs / validation pairs | 201 / 51 | 153 / 39 |
| Validation accuracy on four briefs | 100% | 100% |
| Matched reference checks | 211/300 | 211/300 |
| Raw model correct among matched | 204/211 (96.68%) | 206/211 (97.63%) |
| Raw correct among matched quoted phrases only | 104/111 | 106/111 |
| Raw macro F1 on matched checks | 0.9592 | 0.9695 |
| Unclear phrases predicted confirmed by model | 6/61 | 1/61 |
| Confirmed phrases predicted unclear by model | 0/50 | 4/50 |
| Final correct including misses | 210/300 | 210/300 |
| Final correct on confirmed and unclear phrases only | 110/200 | 110/200 |
| Local median / p95 time per brief | 2.638 / 3.695 ms | 2.905 / 3.857 ms |

Matched means a qualifying candidate was available to score. Of the 211 matched checks, 100 were easy missing-field checks. The final result was 49 confirmed, 61 unclear and 100 missing checks correct. A one-run difference of two neural predictions is weak evidence. Local CPU measurements include an observation hook and exclude loading, web discovery, network, browser and rendering. No speed improvement is established.

### Breakdown of final checks passed

| Project type | Confirmed /20 | Unclear /20 | Missing /20 | Total /60 |
|---|---:|---:|---:|---:|
| Website | 19 | 19 | 20 | 58 |
| Mobile app | 11 | 9 | 20 | 40 |
| Design | 7 | 12 | 20 | 39 |
| Content | 4 | 12 | 20 | 36 |
| Other | 8 | 9 | 20 | 37 |

The category is evaluation metadata. The Python pipeline receives only the request text. Content and design briefs should be a priority for additional labels. In H021 the model understood “mobile app” but the final rules marked it unclear because “maybe offline maps” appeared nearby. H009 found “booking” while the expected span was “booking form”. See lab/reports/review_queue.csv for all 83 absent spans, 6 partial or invalid spans and one status error.

## Scope and provenance

Original BriefReady-main.zip SHA-256 is 94969b680bfab89784fe119befbd664dea3ccb0dfef67e4702192228ac6bd7f0. This version starts from the separate BriefReady-lab.zip with 100 original project files and three earlier audit files. The earlier AUDIT.md, audit_quotes.py and audit_results.txt are retained as a historical snapshot. Its environment limits and old scores concern the first audit only. No source ZIP, live deployment, production log, existing training data, frontend or external database was edited. No real users, accounts or web discovery calls were needed.

The original weights were absent. I retrained the original implementation inside a disposable baseline copy with seed 42. It reproduced the saved aggregate metrics. This is a code comparison and cannot identify what runs on Render. The first package download timed out. A second attempt installed CPU PyTorch and pytest into isolated temporary directories. The baseline passed all seven existing tests. The lab includes a new trained checkpoint. The inherited .gitignore excludes .pt files from Git, so use the supplied ZIP or regenerate weights.

## Implementation ledger

The exact patch in lab/changes.diff covers every text edit to the supplied project. Each added file is available in full. The inventory in lab/manifest.csv provides hashes, sizes and status for original and added files except the inventory itself.

1. **backend/dl_verifier.py** adds a shared text-v2 feature builder. It uses the evidence phrase when present and the candidate text otherwise, strips an initial Missing marker, computes vague, hedge, negation and numeric/currency flags from text, and leaves one old dimension zero. The request and phrase hash encoder and MLP dimensions are unchanged. Candidate titles cannot inject labels into quoted inputs. Rules still reject absent quotes and domain suggestions. The raw class, its top score and the model score for the rule-selected class are separate. Arbitrary score floors and the old 0.78 fallback have been removed. Missing or mismatched weights disable neural scoring. The existing three-value verification method remains available.
2. **backend/train_models.py** removes label-supplied flags and the first-three unmentioned features per request. Those 60 automatically selected negatives used a first-word heuristic. The remaining 192 examples comprise 71 confirmed, 44 unclear, 53 missing and 24 domain suggestions. Training now uses the same text encoder as inference. Duplicate normalized briefs in different groups cause an error. Related variants should share family_id, otherwise the record ID defines the group. Grouped 80/20 split, 45 epochs, optimizer and seed remain unchanged. The data hash, checkpoint hash, encoder version, seed and split IDs are recorded. The data hash is provenance only. Loading checks encoder version and weight hash.
3. **backend/artifacts/dl_metrics.json and dl_verifier.pt** store the new split and weights. Validation briefs are br-001, br-004, br-008 and br-009. Only the 16 training briefs update weights. Original results remain in lab/reports/original_training.json.
4. **backend/schemas.py and backend/pipeline.py** add optional modelPrediction and modelTopScore. verifierConfidence is the model score assigned to the rule label. The trace shows raw and final decisions separately and identifies rules-only mode. A manual clarification clears that finding’s rule score and marks it USER-VERIFIED. The original raw model fields describe the pre-edit prediction. Existing numeric summary fields retain zero as a fallback when no model is loaded. Check the loaded flag before interpreting them. Scores have not been calibrated.
5. **backend/extractor.py** changes one end offset from the regex end to the match start plus trimmed quote length. The first lab run failed on H052 where a trailing space broke exact quote slicing. The initial failure is preserved. The correction did not change any scored statuses or matches. The underlying phrase can still be semantically incomplete.
6. **lab/briefs.txt and lab/BriefReady-benchmark.csv** store the authored references and compiled evaluation data. Square brackets mark confirmed spans including explicit exclusions. Braces mark unclear phrases. Markers are removed before inference. The compiler cycles through definitionOfDone, budget and timeline, substituting definitionOfDone for potential budget or timing conflicts. The final counts are 49 sign-off, 31 budget and 20 timeline probes. The compiler rejects normalized duplicate requests against the 20 training records and within this set.
7. **lab/benchmark.py** observes raw logits via a forward hook, records final statuses and times, produces the two probe CSVs and two JSON metric files under lab/reports. Each probe identifies the brief, category, expected status, target, extracted quote, model and final outputs, finding ID and elapsed milliseconds. Time repeats three times for each request. Matrix rows are confirmed, unclear, missing. Columns add unmatched last. Per-class precision, recall and F1 concern the selected probes only. Unmatched counts as a miss. The benchmark does not count unrelated extra findings.
8. **lab/diagnose.py** produces the review queue by checking exact span overlap for failed quoted probes. Overlap is diagnostic only. Review phrases and boundaries manually before changing rules.
9. **lab/simulate.py** prepares future offline, seeded sessions. It accepts separate synthetic inputs and refuses benchmark reuse by normalized text. It cycles through all users once then samples additional visits with replacement. Each group of three visits is one simulated session. No production writes or HTTP requests occur. The smoke test uses one fictional pottery scenario with two users and five tasks in memory. No bulk run has been made.
10. **lab/test_lab.py and lab/requirements.txt** provide seven additional tests and pinned direct CPU dependencies. Coverage includes changing the target while holding inputs constant, duplicate groups, split separation, score override, stale checkpoints, offline simulation and quote offsets on 100 briefs. Original tests remained intact. The reports folder retains original_tests.txt, first_failure.txt, tests.txt and scoreboard.txt. Final results are 14 passing tests and all 12 scoreboard cases passing with 31 expected items. FastAPI’s test client raised one httpx deprecation warning. No browser, frontend build or deployed model was tested in this phase.
11. **BriefReady-change-log.md, lab/changes.diff and lab/manifest.csv** document this work, exact modifications and file integrity. The standalone CSV and documentation are copies of their packaged counterparts.

## Benchmark limitations and next steps

This is a synthetic diagnostic set with labels authored during this experiment. The 100 briefs are separate from training and have no independent human review. All briefs have a confirmed phrase before an unclear phrase and one absent decision. This design cannot measure the full range of client writing, negation polarity, complete brief quality or customer satisfaction. Missing examples still correlate strongly with absent quotes. The rule gate checks text presence, which alone cannot prove semantic support. A full reference phrase must fit inside one exactly aligned span. The shortest qualifying span wins without using its predicted class. Missing probes require a core missing item with the requested field. Domain suggestions cannot satisfy them.

Because H052 informed an offset fix, treat these 100 briefs as a regression suite going forward. Before publishing any generalization claim, reserve a fresh human-reviewed test set with varied ordering, fully scoped briefs, explicit exclusions, corrections, Hinglish, contradictory budgets and deadlines. Keep related families together. Include unquoted and quoted unsupported claims. Inspect false positives outside target spans, disagreement between annotators and results by category. Compare each change separately since this run changed both features and negative sampling.

## Future simulation schema

Use one UTF-8 JSON object per line with brief_id, family_id, category, source set to synthetic, split set to simulation, task of exactly five whitespace-separated words, request, confirmed, unclear and missing_field. Both reference phrases must be present. Use distinct brief IDs and review the missing field before running.

| Output | Meaning |
|---|---|
| tasks.csv | task_id joins findings. username is fictional. session and visit describe simulated recurrence. brief_id and family_id track input and variants. category, task and request retain context. |
| Run metadata | source, engine, model_sha256 and seed identify provenance. latency_ms measures local analysis. clarity is the application’s clarity score. |
| Feedback | feedback_rating starts at 5 and loses one per missed or wrong check and one more for any unexpected confirmation, with a floor of 1. feedback_reason lists mismatches. feedback_source identifies automated_rubric_v1. |
| findings.csv | Three rows per task. finding_id, expected, target, quote, raw and final document each check. corrected_status is initially empty and reviewer is pending. |

Keep automated feedback separate from human responses. Never train a predictor using fields that reveal the answer, such as corrected status or the feedback reason for a rating. These task sessions represent Python pipeline calls, not website visits.

## Reproduction in a disposable copy

Use Python 3.12 on Linux and a fresh environment. Run these commands from the extracted clone root. Training overwrites the working checkpoint and metrics. Benchmarking replaces revised reports. Save the distributed snapshot before rerunning.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r lab/requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m backend.train_models
python -m pytest -q -p no:cacheprovider backend/tests lab/test_lab.py
python scoreboard.py
python -m lab.benchmark
python -m lab.diagnose
```

For the original comparison, set LAB_ROOT to the absolute clone directory. Extract the untouched original into another temporary directory, enter its project root and run the following with the same activated environment. The current directory supplies the original backend. The lab package supplies only the evaluation runner. This replaces original.json and original_probes.csv in the working lab.

```bash
python -m backend.train_models
PYTHONPATH="$LAB_ROOT" python -c 'from lab.benchmark import evaluate; evaluate(True)'
```

For a future pilot with separately reviewed inputs, the interface is `python -m lab.simulate scenarios.jsonl pilot-output --users 10 --tasks 30`. Use a new output directory. No scenario file for bulk generation is bundled. To roll back, discard this experimental directory and extract the preserved original again.
