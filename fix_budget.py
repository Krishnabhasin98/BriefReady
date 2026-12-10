"""
Applies two small fixes to backend/extractor.py:

  1. Budgets: understands Rs / INR / rupees / the rupee sign, and "20k" after the word
     "budget". An exact amount is Confirmed. An approximate one ("around 20k") is Unclear
     instead of being thrown away.
  2. "around / roughly / approximately" right before a date or feature makes it Unclear.

Run it from the BriefReady folder (the one that contains backend/):
    python fix_budget.py
It saves a backup first (backend/extractor.py.bak). Running it twice is safe.
"""
from pathlib import Path

PATH = Path("backend") / "extractor.py"
src = PATH.read_text(encoding="utf-8")

if "# 6. Budgets (exact amounts are Confirmed" in src:
    print("Already patched. Nothing to do.")
    raise SystemExit(0)

# ---- Fix 2: approximate words before a match make it hedged ----
old_hedge = "    if hm:\n        return True, hm.group(0)\n"
new_hedge = (
    "    if hm:\n"
    "        return True, hm.group(0)\n"
    "    approx = re.search(r\"\\b(around|roughly|approximately|approx\\.?)\\s*$\", local_prefix, re.I)\n"
    "    if approx:\n"
    "        return True, approx.group(1)\n"
)
if src.count(old_hedge) != 1:
    raise SystemExit("Could not find the hedge spot exactly once. Nothing was changed. Send me this message.")

# ---- Fix 1: replace the whole budget block ----
start_marker = "    # 6. Explicit budgets\n"
end_marker = "    # 7. Tech stack\n"
if src.count(start_marker) != 1 or src.count(end_marker) != 1:
    raise SystemExit("Could not find the budget block markers. Nothing was changed. Send me this message.")

new_block = r'''    # 6. Budgets (exact amounts are Confirmed; approximate amounts like "around 20k" are Unclear)
    _num = r"\d+(?:,\d{2,3})*(?:\.\d+)?"
    _suf = r"(?:\s?(?:k|m|lakhs?|lacs?|crores?)\b)?"
    _cur = r"(?:[$€£₹]|\bRs\.?|\bINR\b)"
    budget_pats = [
        # a currency sign or word with an amount: Rs 5000, $20k, 5000 INR, 20,000 rupees
        re.compile(
            r"(?:(?:fixed\s+)?budget(?:\s*(?::|is|of|capped at))?\s*)?(?:" + _cur + r"\s?" + _num + _suf + r"|\b" + _num + _suf + r"\s?(?:USD|EUR|GBP|INR|rupees?|dollars)\b)",
            re.I,
        ),
        # a bare amount right after the word "budget": budget 20k, budget is around 20k
        re.compile(
            r"\bbudget\b[\s:\-]*(?:(?:is|of)\s+)?(?P<amt>(?:(?:about|around|roughly|approx\.?|approximately|nearly|under|up to|upto|max|maximum|capped at)\s+)?"
            + _num + _suf + r")(?!\w|[.,]\d)(?!\s*(?:months?|weeks?|days?|hours?|pages?|users?|people|%))",
            re.I,
        ),
    ]
    budget_ranges: list[tuple[int, int]] = []
    for bpat in budget_pats:
        for bm in bpat.finditer(original_request):
            if "amt" in bpat.groupindex:
                s, e = bm.start("amt"), bm.end("amt")
            else:
                s, e = bm.start(), bm.end()
            if overlaps_any(s, e, vague_ranges) or overlaps_any(s, e, budget_ranges):
                continue
            if "amt" in bpat.groupindex:
                _amt = bm.group("amt")
                _digits = re.search(_num, _amt)
                _val = float(_digits.group(0).replace(",", "")) if _digits else 0
                if _val < 100 and not re.search(r"\d\s?(?:k|m|lakhs?|lacs?|crores?)\b", _amt, re.I):
                    continue
            prev = original_request[max(0, s - 20) : s]
            cue = None
            am = re.search(r"\b(around|roughly|approx\.?|approximately|about|nearly)\s*$", prev, re.I)
            if am:
                s = s - (len(prev) - am.start())
                cue = am.group(1)
            q = original_request[s:e].strip()
            if cue is None:
                inner = re.search(r"\b(around|roughly|approx\.?|approximately|about|nearly)\b", q, re.I)
                if inner:
                    cue = inner.group(1)
            if cue is None:
                cl = find_clause(clauses, s, e)
                if cl:
                    h, c2 = is_hedged_in_clause(cl.text, s - cl.start)
                    if h:
                        cue = c2
            budget_ranges.append((s, e))
            if cue:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="constraints",
                    brief_field_key="budget",
                    title=f"Budget (approximate): {q}",
                    summary=f'Budget is qualified by uncertain wording ("{cue}").',
                    quote=q,
                    start=s,
                    end=e,
                    vague_terms=[cue],
                    clarification_needed=f"Is {q} a firm limit or an approximate figure?",
                    source_origin="client",
                    is_hedged=True,
                    proposed_status="unclear",
                ))
            else:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="constraints",
                    brief_field_key="budget",
                    title=f"Budget constraint: {q}",
                    summary="Explicit monetary budget stated in request.",
                    quote=q,
                    start=s,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    has_concrete_value=True,
                    proposed_status="confirmed",
                ))

'''

i = src.index(start_marker)
j = src.index(end_marker)
patched = src[:i] + new_block + src[j:]
patched = patched.replace(old_hedge, new_hedge)

PATH.with_suffix(".py.bak").write_text(src, encoding="utf-8")
PATH.write_text(patched, encoding="utf-8")
print("Done. Backup saved as backend/extractor.py.bak")
print("Now run:  python scoreboard.py")
