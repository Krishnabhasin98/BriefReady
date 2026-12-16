"""Validate Phase 4 development rows only. Never import evaluation or task outputs."""
import csv
import re
from pathlib import Path

PATH=Path(__file__).resolve().parents[1]/"lab/phase45/data/BriefReady-development.csv"


def reviewed():
    seen=set()
    with PATH.open(encoding="utf-8-sig",newline="") as file:
        for r in csv.DictReader(file):
            text=r["request"]
            def require(ok):
                if not ok:
                    raise ValueError("Check development row "+r["brief_id"])
            require(r["split"]=="development" and r["source"]=="synthetic" and r["family_id"].startswith("S-"))
            norm=re.sub(r"\W+","",text.casefold())
            require(norm and norm not in seen)
            seen.add(norm)
            for key in ("confirmed","unclear"):
                s,e=int(r[key+"_start"]),int(r[key+"_end"])
                require(0<=s<e<=len(text) and text[s:e]==r[key] and text.count(r[key])==1)
            require(int(r["confirmed_end"])<=int(r["unclear_start"]) or int(r["unclear_end"])<=int(r["confirmed_start"]))
            require(r["polarity"] in ("required","excluded"))
            require(("No " in r["confirmed"])==(r["polarity"]=="excluded"))
            require(r["polarity"]=="excluded" or "Include "+r["confirmed"] in text)
            field=r["missing_field"]
            require(field in ("timeline","budget","definitionOfDone"))
            cues={"budget":r"₹|\b(?:USD|budget|affordable)\b","timeline":r"\b(?:deadline\w*|asap|soon|jaldi|next month|Monday|June|July|holiday rush)\b","definitionOfDone":r"\b(?:sign.off|acceptance criteria)\b"}
            require(not re.search(cues[field],text,re.I))
            yield dict(id=r["brief_id"],family_id=r["family_id"],original_request=text,
                confirmed=[{"quote":r["confirmed"]}],unclear=[{"quote":r["unclear"]}],
                missing=[{"decision_needed":r["missing_question"]}])
    if len(seen)!=5000:
        raise ValueError("Incomplete development set")
