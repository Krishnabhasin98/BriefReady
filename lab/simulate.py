"""Offline simulation harness. The caller supplies reviewed scenarios separately."""
import argparse
import json
import random
from pathlib import Path
from backend.dl_verifier import METRICS_PATH
from backend.pipeline import BriefReadyPipeline
from .benchmark import cases, normalize, run_one, match, write_csv


def simulate(scenarios, users, interactions, seed=42):
    if not (0 < users <= interactions and scenarios):
        raise ValueError("Supply at least one scenario and one task per user")
    reserved = {normalize(r["request"]) for r in cases()}
    for r in scenarios:
        if r["source"] != "synthetic" or r["split"] != "simulation" or normalize(r["request"]) in reserved:
            raise ValueError("Only separate synthetic simulation inputs are allowed")
        if len(r["task"].split()) != 5 or not all(r[k] and r[k] in r["request"] for k in ("confirmed","unclear")):
            raise ValueError("Use five task words and verbatim confirmed and unclear probes")
        if not r["missing_field"] or not r["family_id"]:
            raise ValueError("Missing scenario metadata")
    engine = BriefReadyPipeline()
    if not engine.dl_verifier.loaded:
        raise RuntimeError("Train the verifier first")
    model = json.loads(METRICS_PATH.read_text())["weights_sha256"]
    rng = random.Random(seed)
    pool = list(range(1,users+1))
    assignments = pool + rng.choices(pool, k=interactions-users)
    visits = [0]*(users+1)
    tasks, details = [], []
    for i,user in enumerate(assignments,1):
        visits[user] += 1
        r = rng.choice(scenarios)
        result, ms = run_one(engine, r)
        key = f"T{i:07d}"
        failures = []
        for label in ("confirmed","unclear","missing"):
            item = match(result,r,label)
            final = item.status if item else "unmatched"
            if final != label:
                failures.append(f"{label} expected, {final} returned")
            details.append(dict(task_id=key, finding_id=item.id if item else "",
                expected=label,target=r.get(label,r["missing_field"]),quote=item.quote if item else "",
                raw=item.modelPrediction if item else "",final=final,corrected_status="",reviewer="pending"))
        unsafe = any(x.endswith(", confirmed returned") for x in failures)
        rating = max(1,5-len(failures)-int(unsafe))
        tasks.append(dict(task_id=key,username=f"sim_{user:05d}",session=f"{user}-{(visits[user]-1)//3+1}",
            visit=visits[user],brief_id=r["brief_id"],family_id=r["family_id"],category=r["category"],
            task=r["task"],request=r["request"],source="simulated_local",engine="python_offline",
            model_sha256=model,seed=seed,latency_ms=ms,clarity=result.clarityScore,
            feedback_rating=rating,feedback_reason="; ".join(failures) or "All three target checks passed",
            feedback_source="automated_rubric_v1"))
    return tasks,details


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--users",type=int,required=True)
    parser.add_argument("--tasks",type=int,required=True)
    args=parser.parse_args()
    data=[json.loads(line) for line in args.input.read_text(encoding="utf8").splitlines() if line.strip()]
    if args.output.exists():
        parser.error("Choose a new output directory")
    runs,checks=simulate(data,args.users,args.tasks)
    args.output.mkdir(parents=True)
    write_csv(args.output/"tasks.csv",runs)
    write_csv(args.output/"findings.csv",checks)
