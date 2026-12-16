"""Reviewer-only local controls. Never register these commands as public HTTP routes."""
import argparse
import csv
import json
import re
from pathlib import Path
from uuid import uuid4

import torch
from sklearn.metrics import f1_score
from . import learning as q
from .dl_verifier import DLVerifierEngine, METRICS_PATH, MODEL_PATH, LABELS
from .train_models import train_dl_verifier, records, reviewed, group, build_training_pairs


def evaluate(model,x,y):
    with torch.no_grad():
        pred=model.model(torch.from_numpy(x)).argmax(1).numpy()
    return dict(pairs=len(y),correct=int((pred==y).sum()),
                macro_f1=float(f1_score(y,pred,labels=list(range(len(LABELS))),average="macro",zero_division=0)),
                false_confirmations=int(((pred==0)&(y!=0)).sum()))


def improves(base,new):
    return (new["pairs"]==base["pairs"] and new["macro_f1"]>base["macro_f1"]
            and new["correct"]>=base["correct"] and new["false_confirmations"]<=base["false_confirmations"])


def train():
    additions=q.training_records()
    if not additions:
        raise ValueError("No approved corrections.")
    champion=DLVerifierEngine()
    if not champion.loaded:
        raise ValueError("Active model unavailable.")
    baseline=json.loads(METRICS_PATH.read_text())
    run=uuid4().hex
    folder=q.HOME/"models"/run
    folder.mkdir(parents=True,exist_ok=False)
    metrics=train_dl_verifier(corrections=additions,output=folder)
    for k in ("development_sha256","dataset_sha256","validation_groups","feature_version"):
        if metrics[k]!=baseline[k]:
            raise ValueError("Base data or validation split changed. Re-baseline before promotion.")
    candidate=DLVerifierEngine(folder)
    if candidate.version!=metrics["weights_sha256"]:
        raise ValueError("Candidate integrity check failed.")
    val=set(baseline["validation_groups"])
    x,y,_=build_training_pairs([r for r in records()+list(reviewed()) if group(r) in val])
    before=evaluate(champion,x,y)
    after=evaluate(candidate,x,y)
    result=dict(run=run,created=q.now(),parent=champion.version,checkpoint=candidate.version,
                review_ids=[i for r in additions for i in r["review_ids"]],before=before,after=after,
                eligible=improves(before,after))
    (folder/"comparison.json").write_text(json.dumps(result,indent=2))
    return result


def switch(run):
    q.HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    # Operator actions are serialized by SQLite. Only a new process reads the pointer.
    with q.db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        active=DLVerifierEngine()
        if run!="baseline":
            if not re.fullmatch("[0-9a-f]{32}",run):
                raise ValueError("Invalid run ID.")
            folder=q.HOME/"models"/run
            report=json.loads((folder/"comparison.json").read_text())
            if (report['run']!=run or not report["eligible"] or not improves(report["before"],report["after"])
                    or report['parent']!=active.version or report['checkpoint']==active.version
                    or DLVerifierEngine(folder).version!=report["checkpoint"]):
                raise ValueError("Ineligible, stale or invalid candidate. Active model retained.")
        pointer=q.HOME/"active"
        temp=q.HOME/uuid4().hex
        temp.write_text(run)
        temp.replace(pointer)
    return {"selected":run,"restart_required":True}


def export(path):
    rows=q.items("approved")
    if not rows:
        raise ValueError("No approved corrections.")
    def cell(x):
        return "'"+x if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@")) else x
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(rows[0].keys())
        w.writerows([cell(x) for x in r.values()] for r in rows)
    return {"exported":len(rows)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    commands.add_parser("list").add_argument("--state",choices=["pending","approved","rejected"],default="pending")
    for action in ["approve","reject"]:
        p=commands.add_parser(action)
        p.add_argument("id")
        p.add_argument("--reviewer",required=True)
        p.add_argument("--reason",required=True)
    commands.add_parser("export").add_argument("path",type=Path)
    commands.add_parser("train")
    commands.add_parser("promote").add_argument("run")
    commands.add_parser("rollback")
    args=parser.parse_args()
    try:
        if args.action=="list":
            out=q.items(args.state)
        elif args.action in ("approve","reject"):
            decision="approved" if args.action=="approve" else "rejected"
            q.decide(args.id,decision,args.reviewer,args.reason)
            out={"decision":decision,"id":args.id}
        elif args.action=="export":
            out=export(args.path)
        elif args.action=="train":
            out=train()
        else:
            out=switch("baseline" if args.action=="rollback" else args.run)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()
