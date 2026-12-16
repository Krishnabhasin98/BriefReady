"""Local reviewer queue. Public callers can submit but cannot decide or read rows."""
import csv
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from uuid import uuid4
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from typing import Literal

ROOT=Path(__file__).resolve().parents[1]
HOME=ROOT/".learning"


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def normal(text):
    return re.sub(r"\W+","",text.casefold())


def analysis_id(text,model):
    return digest(json.dumps([text,model],ensure_ascii=False))


class Correction(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=False)
    request: str=Field(min_length=1,max_length=15000)
    analysis_id: str=Field(pattern=r"^[0-9a-f]{64}$")
    finding_id: str=Field(pattern=r"^(f-[0-9]+|omitted)$")
    quote: str=Field(min_length=1,max_length=500)
    corrected: Literal["confirmed","unclear"]
    reason: str=Field(min_length=3,max_length=500)
    consent: StrictBool


@contextmanager
def db():
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    con=sqlite3.connect(HOME/"reviews.sqlite",timeout=10)
    con.row_factory=sqlite3.Row
    try:
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS reviews(
                id TEXT PRIMARY KEY, created TEXT, analysis_id TEXT, model TEXT, finding_id TEXT,
                request TEXT, quote TEXT, start INTEGER, original TEXT, raw TEXT, corrected TEXT,
                reason TEXT, consent INTEGER, state TEXT DEFAULT 'pending', reviewer TEXT,
                rationale TEXT, decided TEXT, fingerprint TEXT UNIQUE, origin TEXT)""")
            yield con
    finally:
        con.close()


def submit(engine,form,origin="user_submission"):
    text=form.request
    model=engine.dl_verifier.version
    if not form.consent or len(form.reason.strip())<3 or not normal(form.quote):
        raise ValueError("Consent, evidence and a reason are required.")
    if not engine.dl_verifier.loaded or form.analysis_id!=analysis_id(text,model):
        raise ValueError("Re-analyse the request with the current server model.")
    if re.search(r"[\w.+-]+@[\w.-]+\.\w+|(?:\d[ -]?){10,}",text+" "+form.reason):
        raise ValueError("Remove contact details and long identifiers before sharing.")
    result=engine.analyze(request_text=text,allow_adaption_web=False)
    if form.finding_id=="omitted":
        if text.count(form.quote)!=1 or any(f.quote==form.quote for f in result.findings):
            raise ValueError("Choose a unique, previously unlisted phrase from the request.")
        old,raw,start="omitted",None,text.index(form.quote)
    else:
        f=next((i for i in result.findings if i.id==form.finding_id),None)
        if not f or not f.span or f.quote!=form.quote or text[f.span.start:f.span.end]!=form.quote:
            raise ValueError("The selected evidence does not match the server analysis.")
        if f.status==form.corrected:
            raise ValueError("The proposed label must differ from the current label.")
        old,raw,start=f.status,f.modelPrediction,f.span.start
    fingerprint=digest(json.dumps([normal(text),start,normal(form.quote),form.corrected]))
    rid=uuid4().hex
    with db() as c:
        cur=c.execute("""INSERT INTO reviews(id,created,analysis_id,model,finding_id,request,quote,start,
          original,raw,corrected,reason,consent,fingerprint,origin)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(fingerprint) DO NOTHING""",
          (rid,now(),form.analysis_id,model,form.finding_id,text,form.quote,start,old,raw,
           form.corrected,form.reason,1,fingerprint,origin))
        return {"accepted":bool(cur.rowcount)}


@lru_cache(maxsize=1)
def reserved():
    from .train_models import records
    protected={normal(r["original_request"]) for r in records()}
    for name in ("phase45/data/BriefReady-development.csv","phase45/data/BriefReady-holdout.csv",
                 "BriefReady-benchmark.csv","phase6/after_conversation.csv"):
        with (ROOT/"lab"/name).open(encoding="utf-8-sig",newline="") as f:
            protected.update(normal(r["request"]) for r in csv.DictReader(f))
    return protected


def items(state):
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM reviews WHERE state=? ORDER BY created,id",(state,))]


def decide(rid,decision,reviewer,note):
    if decision not in ("approved","rejected") or not reviewer.strip() or not note.strip():
        raise ValueError("Supply a decision, reviewer and reason.")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        r=c.execute("SELECT * FROM reviews WHERE id=? AND state='pending'",(rid,)).fetchone()
        if not r:
            raise ValueError("No pending correction with this ID.")
        if decision=="approved":
            if normal(r["request"]) in reserved():
                raise ValueError("Existing training or evaluation request. Reject this duplicate.")
            if any(normal(x[0])==normal(r['request']) and normal(x[1])==normal(r['quote'])
                   for x in c.execute("SELECT request,quote FROM reviews WHERE state='approved'")):
                raise ValueError("Evidence already approved. Resolve competing annotations separately.")
        c.execute("UPDATE reviews SET state=?,reviewer=?,rationale=?,decided=? WHERE id=?",
                  (decision,reviewer,note,now(),rid))


def training_records():
    groups={}
    for r in items("approved"):
        text=r["request"]
        if not r["consent"] or normal(text) in reserved() or text[r["start"]:r["start"]+len(r["quote"])]!=r["quote"]:
            raise ValueError("Invalid or overlapping training evidence.")
        gid="feedback-"+digest(normal(text))
        rec=groups.setdefault(text,dict(id="review-"+r["id"],family_id=gid,original_request=text,review_ids=[]))
        rec["review_ids"].append(r["id"])
        rec.setdefault(r["corrected"],[]).append({"quote":r["quote"]})
    return list(groups.values())
