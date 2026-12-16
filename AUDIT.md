# BriefReady lab | Baseline review
16 December 2026

The original archive is unchanged. The project files in this copy match the upload. The three additions are AUDIT.md, audit_quotes.py and audit_results.txt. No new user data was collected. The public review covered the landing page and request form only.

## What the existing tests show

Run both commands from this directory with Python and the extractor dependencies installed.

- `python -B scoreboard.py` passed 12 cases with 31 expected items, zero misses, zero false confirmations under the specified checks and zero broken quotes.
- `python -B audit_quotes.py` checks the 20 labelled requests against backend/extractor.py. See audit_results.txt for each mismatch.

| Expected | Same status | Different status only | No containing quote |
|---|---:|---:|---:|
| Confirmed | 36 | 1 | 34 |
| Unclear | 36 | 1 | 7 |

The check requires one candidate quote to contain the full labelled phrase, ignoring case. It can miss correct answers split across quotes and accept overlong quotes. It does not assess extra predictions, missing decisions, the final report or unseen requests. Review the 43 mismatches before changing labels or code.

## Priorities for the next experiment

1. Review br-007 and br-010 first. Stripe checkout is requested explicitly while accounts are tentative. The summit date is stated while the website deadline remains open. Keep the event date and delivery deadline as separate fields. Test each change with paired requests where one word changes the intended outcome.
2. Fix label leakage in backend/train_models.py. The trainer supplies has_concrete_value for confirmed examples and has_vague for unclear examples, leaving both false for missing examples. These two features encode all three answers. Compute features using the same extractor at training and inference. Keep related paraphrases together when splitting. The saved 100% validation accuracy and macro F1 of 1.0 cover 51 candidate examples from four briefs, with 16 briefs used for training.
3. Compare rules alone with model predictions and the combined result. In backend/dl_verifier.py the final status follows quote presence, source and vague or hedged wording. Model predictions affect confidence and diagnostics. Log predicted and final status separately. Avoid presenting the winning model probability as confidence in a different rule-selected status. backend/artifacts contains metrics but no dl_verifier.pt. The live model status is unverified. PyTorch and pytest were unavailable locally, so the full backend suite and retraining were not run.
4. Link feedback to analysis ID and finding ID. backend/feedback_store.py stores ratings, notes and counts separately from training. Record the original prediction, corrected status, supporting quote and reviewer source. In src/lib/api.ts the initial server analysis omits the selected project type. Test whether forwarding it improves ambiguous requests. Record browser versus server mode.
5. After approval, build a reviewed benchmark before scaling. Start with 100 independent briefs across the five form categories, including negation, hedges, Hinglish, deadlines and ambiguous budgets. Keep this set out of training and tune on separate validation examples. Compare false confirmations, per-class precision and recall, macro F1, evidence coverage and median and 95th-percentile latency on the same inputs. Track simulated ratings separately from human feedback. For the larger local simulation preserve pseudonymous username, five-word task summary, full synthetic request, session, engine version, 1–5 score and reason. Report unique briefs separately from repeat interactions.
