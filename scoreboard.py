"""
BriefReady scoreboard.

Runs backend.extractor.extract_candidates on every case in cases.json and counts:
  MISS            an expected Confirmed/Unclear phrase was not found with that label
  FALSE-CONFIRMED something was marked Confirmed that the client never said
                  (a phrase from must_not_confirm, or anything at all when
                  expect_no_confirmed is true)
  BROKEN QUOTE    a Confirmed/Unclear quote that stops in the middle of a word

Usage (from the repo root, the folder that contains backend/):
    python scoreboard.py
    python scoreboard.py --repo /path/to/BriefReady --cases cases.json
Run it before and after every change. Lower is better for all three numbers.
"""
import argparse
import json
import sys
from pathlib import Path


def find_phrase(cands, phrase, status):
    p = phrase.lower()
    for c in cands:
        if c.proposed_status == status and p in (c.quote or "").lower():
            return True
    return False


def broken_quote(text, quote):
    """True if the quote ends or starts inside a longer word (e.g. 'an e' from 'e-commerce')."""
    if not quote:
        return False
    i = text.lower().find(quote.lower())
    if i < 0:
        return True  # quote is not even in the request
    end = i + len(quote)
    after = text[end] if end < len(text) else " "
    before = text[i - 1] if i > 0 else " "
    cut_end = quote[-1].isalnum() and (after.isalnum() or after == "-")
    cut_start = quote[0].isalnum() and (before.isalnum() or before == "-")
    return cut_end or cut_start


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--cases", default=str(Path(__file__).with_name("cases.json")))
    args = ap.parse_args()

    sys.path.insert(0, str(Path(args.repo).resolve()))
    from backend.extractor import extract_candidates

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    total_miss = total_fc = total_bq = total_expected = 0

    for case in cases:
        text = case["text"]
        cands, _ = extract_candidates(text)
        problems = []

        for ph in case.get("must_confirm", []):
            total_expected += 1
            if not find_phrase(cands, ph, "confirmed"):
                total_miss += 1
                problems.append(f"MISS  should be Confirmed: {ph!r}")

        for ph in case.get("must_unclear", []):
            total_expected += 1
            if not find_phrase(cands, ph, "unclear"):
                total_miss += 1
                problems.append(f"MISS  should be Unclear: {ph!r}")

        for c in cands:
            if c.proposed_status != "confirmed":
                continue
            q = (c.quote or "").lower()
            bad = [ph for ph in case.get("must_not_confirm", []) if ph.lower() in q]
            if bad or case.get("expect_no_confirmed"):
                total_fc += 1
                problems.append(f"FALSE-CONFIRMED  {c.quote!r}")

        for c in cands:
            if c.proposed_status in ("confirmed", "unclear") and broken_quote(text, c.quote):
                total_bq += 1
                problems.append(f"BROKEN QUOTE  {c.quote!r}")

        status = "ok " if not problems else "BAD"
        print(f"[{status}] {case['id']}")
        for p in problems:
            print(f"        {p}")

    print()
    print(f"cases: {len(cases)}   expected items: {total_expected}")
    print(f"MISSED items:        {total_miss}")
    print(f"FALSE-CONFIRMED:     {total_fc}")
    print(f"BROKEN QUOTES:       {total_bq}")


if __name__ == "__main__":
    main()
