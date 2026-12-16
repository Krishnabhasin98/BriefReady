"""Build an offline dashboard from the public synthetic snapshots only."""
import csv, json, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent


def rows(rel,fields):
    with (ROOT/'lab'/rel).open(encoding='utf-8-sig',newline='') as f:
        return [[row[k] for k in fields.split()] for row in csv.DictReader(f)]


def build():
    probes=rows('phase6/BriefReady-phase6-comparison.csv','dataset brief_id category request expected target before_final after_final before_reference_model after_reference_model before_pipeline_ms after_pipeline_ms before_quote after_quote')
    tasks=rows('phase45/data/BriefReady-complete.csv','task_id username session_id brief_id category language style feedback_rating clarity latency_ms checks_passed occurrence persona')
    assert len(probes)==1890 and len(tasks)==10000
    assert len(set(r[1] for r in probes))==630
    assert sum(r[7]==r[4] for r in probes if r[0]=='reserved')==1400
    assert sum(int(r[10]) for r in tasks)==13999
    trial=json.loads((ROOT/'lab/phase7/trial.json').read_text())
    meta=json.loads((ROOT/'backend/artifacts/dl_metrics.json').read_text())
    lookup=rows('phase45/data/BriefReady-holdout.csv','brief_id style')
    styles="tentative visual budget deadline hinglish conflicting_budget conflicting_deadline open_scope priority comparison".split()
    data=dict(styles={k:styles.index(v) for k,v in lookup},probes=probes,tasks=tasks,trial=trial,baseline=meta['weights_sha256'])
    assert hashlib.sha256((ROOT/'backend/artifacts/dl_verifier.pt').read_bytes()).hexdigest()==data['baseline']
    html=(HERE/'shell.html').read_text().replace('/*STYLES*/',(HERE/'style.css').read_text())
    html=html.replace('/*LOGIC*/',(HERE/'app.js').read_text()).replace('/*DATA*/',json.dumps(data,separators=(',',':')).replace('<','\\u003c'))
    (ROOT/'public/BriefReady-dashboard.html').write_text(html,encoding='utf-8')


if __name__=='__main__':
    build()
