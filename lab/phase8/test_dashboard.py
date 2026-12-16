from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from backend import learning,operator_api,activity
from backend.main import app as public
from dashboard.build import rows


@pytest.fixture
def client(monkeypatch,tmp_path):
    monkeypatch.setattr(learning,'HOME',tmp_path)
    monkeypatch.setenv('BRIEFREADY_OPERATOR_KEY','a'*48)
    app=FastAPI()
    app.include_router(operator_api.router)
    return TestClient(app,client=('127.0.0.1',40100))


def test_public_default():
    assert TestClient(public).get('/api/operator/state').status_code==404


def test_access(client):
    assert client.get('/api/operator/state').status_code==403
    client.headers['X-BriefReady-Key']='a'*48
    assert client.get('/api/operator/state',headers={'Origin':'https://example.com'}).status_code==403
    assert client.get('/api/operator/state').headers['cache-control']=='no-store'
    assert client.post('/api/operator/action',json={'action':'train'}).status_code==422
    assert client.post('/api/operator/action',json={'action':'promote','id':'invalid'}).status_code==422


def test_counts(client):
    activity.record('analysis',35)
    activity.record('analysis',55)
    activity.record('recheck',72)
    assert activity.counts()==dict(analysis=dict(calls=2,clarity=45),recheck=dict(calls=1,clarity=72))


def test_snapshot():
    checks=rows('phase6/BriefReady-phase6-comparison.csv','dataset expected before_final after_final')
    for key,n,b,a in [('reserved',1500,536,1400),('conversation',90,45,77),('regression',300,210,242)]:
        selected=[r for r in checks if r[0]==key]
        assert (len(selected),sum(r[1]==r[2] for r in selected),sum(r[1]==r[3] for r in selected))==(n,b,a)
