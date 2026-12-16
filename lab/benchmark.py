"""Run as python -m lab.benchmark. Uses local pipeline only."""
import csv
import json
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
from backend.pipeline import BriefReadyPipeline
from backend.dl_verifier import LABELS
from backend.train_models import DATASET_PATH

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reports"
BENCH = ROOT / "BriefReady-benchmark.csv"


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def normalize(s):
    return re.sub(r"\W+", "", s.casefold())


def cases():
    seen = {normalize(json.loads(x)["original_request"]) for x in DATASET_PATH.read_text(encoding="utf8").splitlines()}
    rows = []
    for line in (ROOT / "briefs.txt").read_text(encoding="utf8").splitlines():
        if line.startswith("# "):
            category = line[2:]
            continue
        confirmed, = re.findall(r"\[([^\]]+)\]", line)
        unclear, = re.findall(r"\{([^}]+)\}", line)
        text = re.sub(r"[\[\]{}]", "", line)
        key = normalize(text)
        if key in seen:
            raise ValueError("Repeated brief: " + text)
        seen.add(key)
        # These probes refer to explicitly absent decisions, not every possible omission.
        gap = ("definitionOfDone", "budget", "timeline")[len(rows) % 3]
        if gap == "budget" and re.search(r"budget|[$₹]", text, re.I):
            gap = "definitionOfDone"
        if gap == "timeline" and re.search(r"week|month|asap|soon|rush|jaldi|quickly|timing|launch|dec|time|later|phase|later on", text, re.I):
            gap = "definitionOfDone"
        rows.append(dict(brief_id=f"H{len(rows)+1:03}", category=category, source="synthetic",
                         split="evaluation_only", request=text, confirmed=confirmed, unclear=unclear,
                         missing_field=gap, review="author_labelled_pending_human_review"))
    assert len(rows) == 100 and set(Counter(r["category"] for r in rows).values()) == {20}
    return rows


def run_one(pipeline, row):
    start = time.perf_counter()
    result = pipeline.analyze(request_text=row["request"], allow_adaption_web=False)
    ms = round((time.perf_counter()-start)*1000, 3)
    return result, ms


def match(result, row, label):
    # Find a candidate without consulting its prediction. Prefer shortest containing span.
    if label == "missing":
        return next((f for f in result.findings if f.briefFieldKey == row["missing_field"]
                     and not f.quote and f.title.startswith("Missing:")), None)
    text = row["request"]
    start = text.index(row[label])
    end = start + len(row[label])
    return min((f for f in result.findings if f.span and f.span.start <= start
                and f.span.end >= end and f.span.quote == text[f.span.start:f.span.end]),
               key=lambda f: len(f.span.quote), default=None)


def metrics(y, pred):
    classes = list(LABELS)
    report = classification_report(y, pred, labels=classes, output_dict=True, zero_division=0)
    return {"n": len(y), "accuracy": round(sum(a == b for a,b in zip(y,pred))/max(1,len(y)),4),
            "macro_f1": round(report["macro avg"]["f1-score"],4),
            "matrix": confusion_matrix(y,pred, labels=classes+["unmatched"]).tolist()[:3],
            "classes": {k:{m:round(v,4) for m,v in report[k].items()} for k in classes}}


def evaluate(legacy=False):
    rows = cases()
    if not legacy:
        write_csv(BENCH, rows)
    pipe = BriefReadyPipeline()
    assert pipe.dl_verifier.loaded
    # Observe the raw neural output without changing decisions or feature construction.
    raw = []
    hook = pipe.dl_verifier.model.register_forward_hook(
        lambda module, args, output: raw.append(LABELS[int(output.detach().argmax())]))
    probes, times = [], []
    for r in rows:
        raw.clear()
        result, ms = run_one(pipe, r)
        times.append(ms)
        assert len(raw) == len(result.findings)
        preds = dict(zip((f.id for f in result.findings), raw))
        for label in LABELS:
            f = match(result, r, label)
            probes.append(dict(brief_id=r["brief_id"], category=r["category"], expected=label,
                 target=r.get(label, r["missing_field"]), actual_quote=f.quote if f else "",
                 model=preds[f.id] if f else "unmatched", final=f.status if f else "unmatched",
                 finding_id=f.id if f else "", pipeline_ms=ms))
    hook.remove()
    matched = [p for p in probes if p["final"] != "unmatched"]
    report = {"matched":len(matched), "total":len(probes),
              "median_ms":round(float(np.median(times)),3), "p95_ms":round(float(np.percentile(times,95)),3),
              "order":list(LABELS)+["unmatched"], "by_category":{}}
    for mode in ("model","final"):
        for subset, sample in (("all", probes), ("matched",matched)):
            report[mode+"_"+subset] = metrics([p["expected"] for p in sample], [p[mode] for p in sample])
        report[mode+"_unclear_as_confirmed"] = sum(p["expected"]=="unclear" and p[mode]=="confirmed" for p in probes)
    for category in sorted({r["category"] for r in rows}):
        by_cat = [p for p in probes if p["category"] == category]
        report["by_category"][category] = {l:sum(p["expected"]==l and p["final"]==l for p in by_cat) for l in LABELS}
    name = "original" if legacy else "revised"
    write_csv(OUT/(name+"_probes.csv"),probes)
    (OUT/(name+".json")).write_text(json.dumps(report,indent=2))
    print(name, report["matched"],report["model_matched"]["accuracy"],report["final_all"]["accuracy"])


if __name__ == "__main__":
    evaluate()
