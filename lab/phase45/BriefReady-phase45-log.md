# BriefReady | Phase 4 and 5 experiment record
16 December 2026 · Clone only · Synthetic data · Offline Python analysis

## What to use

Open **BriefReady-complete.csv** for all 10,000 task executions. Each row contains the simulated username, five-word task, full request, rating, explanation and results for all three targeted checks. Use **BriefReady-development.csv** for the 5,000 distinct labelled inputs. Keep **BriefReady-holdout.csv** separate. Its 500 requests have no results or ratings because they were deliberately excluded from the run. The CSV bundle includes all eight tables. The project ZIP contains the same tables in lab/phase45/data plus code, tests and documentation.

## Findings

| Measure | Distinct briefs | All interactions |
|---|---:|---:|
| Runs | 5,000 | 10,000 |
| Confirmed target passed | 664 | 1,305 |
| Unclear target passed | 1,346 | 2,694 |
| Missing target passed | 5,000 | 10,000 |
| Target checks passed | 7,010 / 15,000 | 13,999 / 30,000 |
| All three passed | 184 | 374 |
| Mean automatic score | 3.402 | 3.3999 |

The overall first-run pass rate is 46.73%. The confirmed and unclear checks alone passed 2,010 of 10,000 times (20.10%). The 5,000 easy missing-field checks raise the combined rate. All repeated briefs had stable final labels and scores. Repetition adds activity and timing observations, while leaving 5,000 unique development texts. Never treat this metric as model accuracy or human satisfaction. No model was retrained or deployed. The earlier 100-brief benchmark differs in difficulty and composition, so its 70% figure is not a valid before-and-after comparison.

| Category | Briefs | Confirmed hits | Unclear hits | All three passed |
|---|---:|---:|---:|---:|
| Website | 1,000 | 389 | 284 | 110 |
| Mobile app | 1,000 | 153 | 257 | 40 |
| Design | 1,000 | 0 | 249 | 0 |
| Content | 1,000 | 0 | 281 | 0 |
| Other | 1,000 | 122 | 275 | 34 |

These numbers concern one specified confirmed target per request. Other valid findings can still be present. The diagnostic queue separates 5,909 failed targets with no overlapping extractor span and 2,081 with some overlap. Among confirmed design and content targets, 939 and 935 respectively had no overlap. Example S0185 contains two deadlines. The extractor marked each date confirmed and missed the conflicting phrase as a unit. S0412 found “booking” within “booking form”. These cases deserve different remedies. Review design and writing vocabulary, distinguish contradictions from separate valid dates and manually assess partial matches before tuning. A separate future evaluation should count extra unsupported claims and verify exclusion polarity.

## File and change ledger

The original archive’s SHA-256 is 94969b680bfab89784fe119befbd664dea3ccb0dfef67e4702192228ac6bd7f0. The Phase 2–3 parent archive’s SHA-256 is f01a0361f1287260f2b4fa1c1d2d3d76c21b93cc94ee6a3b4f9ac239a02e3250. The attached benchmark matched its parent copy. A new clone preserved all 124 inherited files byte for byte. All additions reside under lab/phase45. The older documentation and manifests describe earlier snapshots. No original application, weight, training record, web route, frontend, production feedback log or original archive changed. The only calls to the application in the batch were local Python analysis calls. There were no website visits, user accounts, form submissions or messages to real people.

| New path relative to lab/phase45 | Purpose and design choice |
|---|---|
| scenarios.py | Category-specific vocabulary, English and Hinglish phrasing, ten styles, polarity, exact text offsets, family IDs, reserved evaluation banks and duplicate checks. |
| run.py | Separate batch runner reusing the existing benchmark matcher and pipeline. The earlier random-only simulator could omit some inputs. This scheduling method guarantees coverage, balances categories, varies activity, expands the task explanation, preserves automated rubric v1 and records actual matched outputs and timings. |
| validate.py | Recreates labels, checks disjoint sets, recomputes scores, verifies model digest and joins, and creates or checks the summary. |
| review.py | Runs the raw extractor once per distinct development brief to diagnose unsuccessful quoted checks. Leaves scores unchanged. The 7,990-row assertion is specific to this baseline. Revisit it when comparing future model versions. |
| tests.txt and scoreboard.txt | Raw logs from 14 passing Python tests and 12 passing scoreboard cases covering 31 expected items. One existing HTTP client deprecation warning remains. |
| validation.txt and overlaps.txt | Recorded batch checks, activity distribution, timing and span diagnostics. |
| data/ | Eight UTF-8 CSVs with byte order marks, comma separators and headers. Each is described below. |
| BriefReady-phase45-log.md | This report, data dictionary, limitations and reproduction commands. |
| inventory.csv | Parent and clone SHA-256 hashes, action and byte count for every file except the inventory itself. It is generated during packaging. |

## Phase 4 • Synthetic labels

For each of five categories, the generator combines 20 development project contexts, 10 styles and 5 wording variants. Each category contributes 1,000 requests. For evaluation it uses five different contexts per category, ten styles and two new wording variants. The final four entries of each requirement, exclusion and optional feature bank are reserved for evaluation. Seeds are 4516 and 4517. The styles cover tentative features, visual vagueness, budgets, timelines, Hinglish, conflicting budgets, conflicting deadlines, open scope, priority and comparisons. There are 500 development examples per style, including 500 Hinglish examples. Exclusions account for 1,250 confirmed decisions. The scenario label is attached at generation time, independently of model predictions.

Each row marks a confirmed requirement or exclusion, one unclear phrase and one unmentioned field. A generated missing question is a reference prompt. Budget and timeline candidates are restricted when the style mentions those topics. These probes are partial annotations. They do not exhaust the request. Zero-based end-exclusive character offsets locate exact evidence within the original string. Keep punctuation and Unicode intact. All 5,500 texts are distinct after case folding and punctuation normalization and disjoint from the original 20 and previous 100 texts. Development and holdout sets have disjoint project names, families, reference phrases and template IDs. They share the same generator, style taxonomy and missing questions. The synthetic wording is repetitive and sometimes explicitly signals uncertainty. The labels are provisional and have not received independent human review.

## Phase 5 • Execution and scoring

Seed 4518 assigns 200 fictional users per category, each with a single specialty. Each category runs its 1,000 briefs once plus 1,000 random choices with replacement in shuffled order. One hundred random task counts between 2 and 10 per category are paired with complementary counts summing to 20. Users perform 2 to 18 tasks across 3,741 simulated sessions of one to five tasks. The five persona names are metadata only. They do not change the model or simulate real expertise. Visits are ordered counters. Session times are sums of processing time, excluding human reading or thinking time. No timestamps, demographics, satisfaction surveys, browser clicks or abandonment events were fabricated.

The existing local pipeline receives only request text. Web discovery is disabled, socket connections are blocked during the batch, and no write to the feedback endpoint occurs. Median processing time was 3.142 ms and nearest-rank p95 was 4.387 ms in this environment. Model initialization, generator time, networking, CSV writing and display time are excluded. These figures do not measure production latency.

The matcher chooses the shortest aligned finding whose quote contains the whole reference phrase. For missing fields it looks for an unquoted core missing finding for the expected field. Absence of a qualifying finding is recorded as unmatched. The rubric starts at 5, deducts one per failed check, and deducts one extra point if any wrong check is marked confirmed, with a floor of 1. The formula and reason are stored per task. Ratings were 3 for 6,375 tasks, 4 for 3,251, and 5 for 374. There were no 1 or 2 ratings. Every chosen missing field was found and every failed target was unmatched. Even a task missing both text probes scored 3. The score therefore has limited sensitivity. An absent field hit does not rule out other erroneous missing suggestions. Do not rebalance ratings to imitate people.

## CSV dictionary and joins

* **BriefReady-development.csv** (5,000) and **BriefReady-holdout.csv** (500) use brief_id as primary key. family_id identifies a common project context. split, source and review track provenance. category, project, style, template_id and language describe the scenario. task is exactly five whitespace-delimited words and request is the full input. confirmed, polarity, unclear, missing_field, missing_question and the four start/end columns define the expected checks.
* **BriefReady-complete.csv** (10,000) joins the development fields with task_id, username, persona, session_id, visit, task_in_session and occurrence. Visit counts tasks per user. Occurrence counts runs per brief. feedback_rating, feedback_reason and feedback_source capture the simulated rubric. execution, engine, model_sha256, seed and latency_ms identify the run. clarity, readiness and three count columns are pipeline outputs. checks_passed counts successful probes. The confirmed_, unclear_ and missing_ prefixes each expand into finding_id, actual_quote, model_prediction, model_top_score, final_status and passed. Blank neural fields indicate no matched finding. A missing-field finding legitimately has no quote. Model scores are uncalibrated.
* **BriefReady-checks.csv** (30,000) has one row per task_id and expected label. target is the reference phrase or field name. finding_id is local to the task. actual_quote, model_prediction, model_top_score, final_status and passed describe the observed result. corrected_status is intentionally empty and reviewer is pending. This table contains selected probes only.
* **BriefReady-users.csv** (1,000) aggregates session, task and distinct brief counts and mean automated rating per username. **BriefReady-sessions.csv** (3,741) links session_id to username, task count, first_task, last_task and pipeline_ms.
* **BriefReady-summary.csv** (40) groups unique briefs or all interactions by category, style, language and polarity, with overall totals. Choose one basis and dimension before aggregating to prevent double-counting.
* **BriefReady-review.csv** (7,990) identifies one failed phrase per brief_id and expected label using the first occurrence. Raw overlapping spans show proposed extractor statuses before verification. No overlap means the extractor returned no candidate intersecting the target span.

For future training, use reviewed development rows and group related variants by family_id. Check template overlap separately. Keep holdout prompts and results out of training. Never use the expected labels, reasons, matched outputs or ratings as predictor inputs for those same targets. The current trainer reads the original JSONL. These CSVs are experimental data and have not been imported into it.

## Reproduction

Use a disposable copy of the clone with Python 3.12 and the inherited CPU dependencies in lab/requirements.txt. Keep the included model and run from the project root. Choose an unused destination. The runner and review stage refuse to overwrite their output files. Do not run Python with assertions disabled.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider backend/tests lab/test_lab.py
python scoreboard.py
python -m lab.phase45.run lab/phase45/replay
python -m lab.phase45.validate lab/phase45/replay
python -m lab.phase45.review lab/phase45/replay
```

Use the same dependencies and seeds for comparison. Latency varies by host. To restore the previous version, reopen the untouched Phase 2–3 ZIP. The experimental files are isolated in one new folder.
