"""Run from the lab root with python -B audit_quotes.py. Reads existing labels only."""
import json
from collections import Counter
from pathlib import Path
from backend.extractor import extract_candidates

counts = Counter()
path = Path(__file__).parent / "datasets/briefready_client_requests_dataset.jsonl"
for row in map(json.loads, path.read_text(encoding="utf8").splitlines()):
    candidates, _ = extract_candidates(row["original_request"])
    for status in ("confirmed", "unclear"):
        for item in row[status]:
            quote = item["quote"].lower()
            matches = [(c.proposed_status, c.quote) for c in candidates if quote in (c.quote or "").lower()]
            result = "matched" if any(s == status for s, _ in matches) else "different status" if matches else "no containing quote"
            counts[status, result] += 1
            if result != "matched":
                print(row["id"], status, repr(quote), result, matches)
print(counts)
