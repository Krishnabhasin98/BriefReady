"""Fixes the last four scoreboard cases. Run from the BriefReady folder: python fix_rest.py"""
from pathlib import Path

PATH = Path("backend") / "extractor.py"
src = PATH.read_text(encoding="utf-8")
if "deliv-logo" in src:
    raise SystemExit("Already patched. Nothing to do.")
new = src


def swap(old, repl):
    global new
    if new.count(old) != 1:
        raise SystemExit(f"Could not find this exactly once, nothing changed: {old}")
    new = new.replace(old, repl)


# logo is a deliverable
swap('    ("deliv-learning", ',
     '    ("deliv-logo", "Logo", re.compile(r"\\blogo\\b", re.I)),\n    ("deliv-learning", ')
# jaldi means urgent
swap("|fast turnaround)", "|fast turnaround|jaldi)")
# audience phrase stops before and/with/but, and never inside a hyphenated word
swap(r'[a-z][a-z\s]{2,32}\b"', r'[a-z](?:(?!\s+(?:and|but|with)\b)[a-z\s]){2,32}\b(?!-)"')
# feature counts and learning topics
swap("    # Responsive constraint\n",
     '''    # Feature counts ("50 features") and learning topics ("learn climate change")
    for pat, label in [
        (r"\\b\\d+\\s+features\\b", "Feature count"),
        (r"\\b(?:learn|study)\\s+(?:about\\s+)?(?!(?:more|how|to|the|it)\\b)(?P<q>[a-z]+(?:\\s+(?!(?:and|or|with|for|in|on|by)\\b)[a-z]+){0,2})", "Learning topic"),
    ]:
        for m in re.finditer(pat, original_request, re.I):
            g = "q" if "q" in m.re.groupindex else 0
            s, e = m.start(g), m.end(g)
            cl = find_clause(clauses, s, e)
            lidx = s - cl.start if cl else 0
            if cl and (is_negated_in_clause(cl.text, lidx) or is_hedged_in_clause(cl.text, lidx)[0]):
                continue
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"), dimension="features", brief_field_key="features",
                title=f"{label}: {m.group(g)}", summary="Explicitly stated in the client message.",
                quote=m.group(g), start=s, end=e, vague_terms=[], clarification_needed=None,
                source_origin="client", has_concrete_value=True, proposed_status="confirmed",
            ))

    # Responsive constraint
''')

PATH.with_name("extractor.py.bak2").write_text(src, encoding="utf-8")
PATH.write_text(new, encoding="utf-8")
print("Done. Backup: backend/extractor.py.bak2")
