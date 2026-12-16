"""Exercise the complete review and training path in disposable storage."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from backend import learning as q
from backend import review_cli as ops
from backend.pipeline import BriefReadyPipeline
from backend.dl_verifier import DLVerifierEngine


def trial():
    engine=BriefReadyPipeline()
    original=engine.dl_verifier.version
    for text,quote,label in [
        ("Build a kiln tracker. Each shelf must show a serial number.","a serial number","confirmed"),
        ("Build a reading log. A monthly digest is up for discussion.","A monthly digest","unclear"),
        ("Build a parcel tracker. Every parcel requires a parcel seal.","a parcel seal","confirmed")]:
        form=q.Correction(request=text,analysis_id=q.analysis_id(text,original),finding_id="omitted",
                          quote=quote,corrected=label,consent=True,reason="Synthetic correction for testing only")
        q.submit(engine,form,origin="synthetic_test")
        row,=q.items("pending")
        q.decide(row["id"],"rejected" if "parcel" in quote else "approved","test-runner","Synthetic workflow test")
    report=ops.train()
    assert len(report["review_ids"])==2 and len(q.items('rejected'))==1
    assert DLVerifierEngine().version==original
    if report["eligible"]:
        ops.switch(report["run"])
        assert DLVerifierEngine().version==report["checkpoint"]
    else:
        try:
            ops.switch(report["run"])
        except ValueError:
            pass
        else:
            raise AssertionError("Ineligible model promoted")
    ops.switch("baseline")
    assert DLVerifierEngine().version==original
    print(json.dumps(dict(report,source="temporary_synthetic_test",rejected=1,baseline_restored=True),indent=2))


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        q.HOME=Path(tmp)
        trial()
