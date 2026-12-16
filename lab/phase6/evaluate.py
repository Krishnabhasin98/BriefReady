"""Run with the desired clone as current working directory and this script's absolute path."""
import csv, hashlib, json, socket, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
from backend.pipeline import BriefReadyPipeline
from backend.dl_verifier import LABELS,MODEL_PATH
from lab.benchmark import match,run_one,cases,write_csv,normalize
from backend.train_models import records

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
DATA=ROOT/'lab/phase45/data'


def read(name):
    with (DATA/f'BriefReady-{name}.csv').open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def evaluate(name):
    engine=BriefReadyPipeline()
    assert engine.dl_verifier.loaded
    checkpoint=hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()
    expected=json.loads((OUT/'freeze.json').read_text())[name]
    for path,digest in expected.items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
    hold=read('holdout')
    dev=read('development')
    assert len(hold)==500 and all(r['split']=='evaluation_only' for r in hold)
    assert len({normalize(r['request']) for r in dev+hold+cases()} |
               {normalize(r['original_request']) for r in records()})==5620
    assert not {r['family_id'] for r in hold}&{r['family_id'] for r in dev}
    for dataset,rows in [('reserved',hold),('regression',cases())]:
        probes=[]
        for r in rows:
            result,ms=run_one(engine,r)
            for label in LABELS:
                f=match(result,r,label)
                q=r.get(label)
                raw=''
                if dataset=='reserved':
                    # Score same supplied reference evidence with both models.
                    probs=engine.dl_verifier.probabilities(r['request'],q,r['missing_question'] if q is None else '')
                    raw=LABELS[int(probs.argmax())]
                related=[]
                if q:
                    a=r['request'].index(q)
                    related=[x for x in result.findings if x.span and x.span.start<a+len(q) and x.span.end>a]
                probes.append(dict(brief_id=r['brief_id'],category=r['category'],style=r.get('style',''),
                    request=r['request'],expected=label,target=q or r['missing_field'],reference_model=raw,
                    extracted_model=f.modelPrediction if f else '',quote=f.quote if f else '',
                    final=f.status if f else 'unmatched',title=f.title if f else '',
                    confirmed_overlap=int(any(x.status=='confirmed' for x in related)),
                    pipeline_ms=ms,checkpoint=checkpoint))
        write_csv(OUT/f'{name}_{dataset}.csv',probes)
        print(name,dataset,len(probes),sum(r['final']==r['expected'] for r in probes))


if __name__=='__main__':
    with patch.object(socket.socket,'connect',side_effect=RuntimeError('Offline only')):
        evaluate(sys.argv[1])
