import pytest
from fastapi.testclient import TestClient
from backend import learning as q
from backend import review_cli as ops
from backend.main import app
from lab.benchmark import cases

client=TestClient(app)
url="/api/feedback/corrections"


@pytest.fixture(autouse=True)
def isolate(tmp_path,monkeypatch):
    monkeypatch.setattr(q,'HOME',tmp_path/'private')


def payload(text="Please build a website for a ceramics shop. Maybe a newsletter."):
    result=client.post('/api/analyze',json={'request_text':text,'allow_adaption_web':False}).json()
    f=next(f for f in result['findings'] if f['span'] and f['quote'])
    return dict(request=text,analysis_id=result['analysisId'],finding_id=f['id'],quote=f['quote'],
                corrected='unclear' if f['status']=='confirmed' else 'confirmed',
                reason="Client wording needs review.",consent=True)


@pytest.mark.parametrize('bad',[dict(consent=False),dict(quote='invented quote'),dict(reason='  '),
                                  dict(analysis_id='0'*64),dict(corrected='missing'),dict(state='approved'),
                                  dict(reason='send to someone@example.com')])
def test_rejections(bad):
    assert client.post(url,json={**payload(),**bad}).status_code==422
    assert q.items('pending')==[]


def test_queue():
    p=payload()
    assert client.post(url,json=p).json()=={'accepted':True}
    assert client.post(url,json=p).json()=={'accepted':False}
    assert client.get(url).status_code==405
    assert q.training_records()==[]
    r,=q.items('pending')
    assert r['original']!=r['corrected'] and r['model']==client.get('/api/health').json()['model_version']
    q.decide(r['id'],'rejected','QA','Not enough evidence')
    assert q.training_records()==[]
    with pytest.raises(ValueError):
        q.decide(r['id'],'approved','QA','Second decision')


def test_omitted_and_export(tmp_path):
    p=payload('Build a website. The kiln map must show shelf numbers.')
    p.update(finding_id='omitted',quote='shelf numbers',corrected='confirmed',reason='Explicitly requested.')
    assert client.post(url,json=p).json()['accepted']
    r,=q.items('pending')
    q.decide(r['id'],'approved','QA','Required detail')
    record,=q.training_records()
    assert record['confirmed']==[{'quote':'shelf numbers'}]
    assert ops.export(tmp_path/'approved.csv')=={'exported':1}
    with pytest.raises(FileExistsError):
        ops.export(tmp_path/'approved.csv')


def test_protected_data():
    assert client.post(url,json=payload(cases()[0]['request'])).json()['accepted']
    with pytest.raises(ValueError):
        q.decide(q.items('pending')[0]['id'],'approved','QA','Already reserved')


def test_gate():
    a=dict(pairs=100,correct=90,macro_f1=.89,false_confirmations=3)
    assert not ops.improves(a,a)
    assert not ops.improves(a,dict(a,macro_f1=.91,false_confirmations=4))
    assert not ops.improves(a,dict(a,macro_f1=.91,correct=89))
    assert ops.improves(a,dict(a,macro_f1=.91,correct=91))
    with pytest.raises(ValueError):
        ops.train()
    assert ops.switch('baseline')['restart_required']


def test_switch_fixture():
    """Controlled fixture for the positive path. No real metric gain is asserted."""
    import json
    import hashlib
    import torch
    from backend.dl_verifier import DLVerifierEngine,MODEL_PATH,METRICS_PATH
    run='a'*32
    folder=q.HOME/'models'/run
    folder.mkdir(parents=True)
    model=DLVerifierEngine()
    state=model.model.state_dict()
    state[next(iter(state))].add_(0.00001)
    dest=folder/MODEL_PATH.name
    torch.save(state,dest)
    version=hashlib.sha256(dest.read_bytes()).hexdigest()
    meta=json.loads(METRICS_PATH.read_text())
    meta["weights_sha256"]=version
    metrics_path=folder/METRICS_PATH.name
    metrics_path.write_text(json.dumps(meta))
    baseline=dict(pairs=10,correct=8,macro_f1=.75,false_confirmations=1)
    record=dict(run=run,eligible=True,parent=model.version,checkpoint=version,
                before=baseline,after=dict(baseline,correct=9,macro_f1=.8))
    (folder/'comparison.json').write_text(json.dumps(record))
    ops.switch(run)
    assert DLVerifierEngine().version==version
    with pytest.raises(ValueError):
        ops.switch(run)
    metrics_path.write_text('broken')
    assert DLVerifierEngine().version==model.version
    ops.switch("baseline")
    assert DLVerifierEngine().version==model.version
