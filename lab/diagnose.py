"""Separate partial spans from complete misses without changing benchmark scores."""
from collections import Counter
from backend.pipeline import BriefReadyPipeline
from .benchmark import OUT, cases, match, run_one, write_csv


def diagnose():
    engine = BriefReadyPipeline()
    data = []
    for row in cases():
        result,_ = run_one(engine,row)
        for label in ("confirmed","unclear"):
            target = row[label]
            start = row["request"].index(target)
            end = start+len(target)
            overlaps = [f for f in result.findings if f.span and f.span.start < end and f.span.end > start]
            found = match(result,row,label)
            if found and found.status == label:
                continue
            kind = "wrong status" if found else "partial or invalid span" if overlaps else "no overlapping span"
            data.append(dict(brief_id=row["brief_id"],category=row["category"],expected=label,
                             target=target,reason=kind,overlap=" | ".join(f"{f.status} [{f.quote}]" for f in overlaps),
                             request=row["request"]))
    if data:
        write_csv(OUT/"review_queue.csv",data)
    print(Counter(r["reason"] for r in data))


if __name__ == "__main__":
    diagnose()
