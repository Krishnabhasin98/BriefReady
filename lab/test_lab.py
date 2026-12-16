import json
import socket
from collections import Counter
import numpy as np
import pytest
from backend import dl_verifier as dl
from backend import train_models as training
from backend.extractor import extract_candidates
from lab.benchmark import cases, match, run_one
from lab.simulate import simulate
from backend.pipeline import BriefReadyPipeline


def test_label_swap_does_not_change_features(monkeypatch):
    rec = dict(id="r", original_request="A simple website", confirmed=[dict(quote="simple")])
    monkeypatch.setattr(training,"records",lambda:[rec])
    x,y,_ = training.build_training_pairs()
    rec["unclear"] = rec.pop("confirmed")
    xx,yy,_ = training.build_training_pairs()
    assert np.array_equal(x,xx) and y[0] != yy[0]


def test_duplicate_group_guard(monkeypatch):
    rows = [dict(id=str(i),original_request=t,confirmed=[dict(quote="menu")])
            for i,t in enumerate(["menu.","Menu!"])]
    monkeypatch.setattr(training,"records",lambda:rows)
    with pytest.raises(ValueError):
        training.build_training_pairs()
    for r in rows:
        r["family_id"]="menus"
    assert training.build_training_pairs()[2] == ["menus","menus"]


def test_split_and_holdout():
    m = json.loads(dl.METRICS_PATH.read_text())
    assert not set(m["train_groups"]) & set(m["validation_groups"])
    assert len(training.build_training_pairs()[0]) == 192
    assert sorted(Counter(r["category"] for r in cases()).values()) == [20]*5


def test_status_override(monkeypatch):
    engine = dl.DLVerifierEngine()
    monkeypatch.setattr(engine,"probabilities",lambda *a:np.array([.97,.02,.01]))
    candidate = extract_candidates("A modern website")[0][0]
    candidate.source_origin="domain_benchmark"
    result = engine.inspect_candidate("A modern website",candidate)
    assert result == dict(raw="confirmed",final="missing",raw_score=.97,final_score=.01,blocked=True)


def test_stale_weights(monkeypatch,tmp_path):
    p = tmp_path/"bad.pt"
    p.write_bytes(b"stale")
    monkeypatch.setattr(dl,"MODEL_PATH",p)
    engine = dl.DLVerifierEngine()
    assert not engine.loaded and engine.probabilities("x","x","") is None


def test_simulation(monkeypatch):
    def fail(*args):
        raise AssertionError("Network call")
    monkeypatch.setattr(socket.socket,"connect",fail)
    scenario=dict(brief_id="demo1",family_id="demo",category="Website",source="synthetic",
        split="simulation",task="Check pottery class registration requirements",
        request="Pottery classes need a modern website with a menu.",confirmed="website",
        unclear="modern",missing_field="budget")
    tasks, checks = simulate([scenario],2,5)
    assert len(tasks)==5 and len(checks)==15 and len({r["username"] for r in tasks})==2
    assert all(1<=r["feedback_rating"]<=5 and r["feedback_reason"] for r in tasks)
    with pytest.raises(ValueError):
        simulate([{**scenario,"request":cases()[0]["request"]}],1,1)


def test_all_benchmark_quotes(monkeypatch):
    monkeypatch.setattr(socket.socket,"connect",lambda *args: pytest.fail("Unexpected network"))
    pipeline=BriefReadyPipeline()
    for r in cases():
        result,_=run_one(pipeline,r)
        for f in result.findings:
            if f.status=="confirmed":
                assert f.span and r["request"][f.span.start:f.span.end]==f.quote
            assert f.modelPrediction in dl.LABELS
