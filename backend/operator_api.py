"""Local opt-in dashboard bridge. Privileged operations reuse Phase 7 validation."""
import hmac
import json
import os
from threading import Lock
from urllib.parse import urlsplit
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, ConfigDict
from . import learning, review_cli
from .activity import counts
from .dl_verifier import DLVerifierEngine


def operator(request: Request, response: Response):
    response.headers["Cache-Control"]="no-store"
    secret=os.environ.get("BRIEFREADY_OPERATOR_KEY","")
    origin=request.headers.get("origin")
    local={"127.0.0.1","localhost","::1"}
    if (len(secret)<32 or not request.client or request.client.host not in local
            or (origin and urlsplit(origin).hostname not in local)
            or not hmac.compare_digest(request.headers.get("x-briefready-key","").encode(),secret.encode())):
        raise HTTPException(403,"Local operator access required.")


router=APIRouter(prefix="/api/operator",dependencies=[Depends(operator)],include_in_schema=False)
mutex=Lock()


class Action(BaseModel):
    model_config=ConfigDict(extra="forbid")
    action: Literal["approve","reject","train","promote","rollback"]
    id: str=Field(default="",max_length=32)
    reviewer: str=Field(default="",max_length=90)
    reason: str=Field(default="",max_length=500)


@router.get("/state")
def state():
    from .main import get_pipeline
    pipeline=get_pipeline()
    with learning.db() as db:
        rows=[dict(r) for r in db.execute("SELECT id,created,request,quote,original,corrected,reason,model,finding_id,state,reviewer,rationale FROM reviews ORDER BY created DESC")]
    runs=[]
    for file in (learning.HOME/"models").glob("*/comparison.json"):
        try:
            report=json.loads(file.read_text())
            runs.append({k:report[k] for k in ("run","created","before","after","eligible","checkpoint","parent")})
        except (OSError,ValueError,KeyError,TypeError):
            continue
    return dict(activity=counts(),reviews=rows,runs=sorted(runs,key=lambda r:r["created"],reverse=True),
                running=pipeline.dl_verifier.version,selected=DLVerifierEngine().version,
                stats=pipeline.feedback_store.get_stats())


@router.post("/action")
def action(body: Action):
    if not mutex.acquire(blocking=False):
        raise HTTPException(422,"Another local operation is running. Refresh and retry.")
    try:
        if body.action in ("approve","reject"):
            learning.decide(body.id,"approved" if body.action=="approve" else "rejected",
                            body.reviewer.strip(),body.reason.strip())
        elif body.action=="train":
            review_cli.train()
        else:
            review_cli.switch("baseline" if body.action=="rollback" else body.id)
        return {"ok":True}
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    except OSError as exc:
        raise HTTPException(422,"Model or storage unavailable. Check local files.") from exc
    finally:
        mutex.release()
