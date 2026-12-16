"""Supplemental spot checks after freezing. No effect on training."""
from evaluate import OUT,read,normalize,run_one,match,BriefReadyPipeline,LABELS,write_csv,sys
import re
import socket
from unittest.mock import patch

def compare(name):
    model=BriefReadyPipeline()
    assert model.dl_verifier.loaded
    seen={normalize(r['request']) for r in read('development')+read('holdout')}
    probes=[]
    for i,line in enumerate((OUT/'conversation.txt').read_text(encoding="utf8").splitlines(),1):
        cat,missing,text=line.split('|')
        c,=re.findall(r'\[(.*?)\]',text)
        u,=re.findall(r'\{(.*?)\}',text)
        req=re.sub(r'[\[\]{}]','',text)
        assert normalize(req) not in seen
        seen.add(normalize(req))
        row=dict(brief_id=f'C{i:02}',request=req,category=cat,confirmed=c,unclear=u,missing_field=missing)
        result,ms=run_one(model,row)
        for label in LABELS:
            f=match(result,row,label)
            probes.append(dict(brief_id=row['brief_id'],category=cat,request=req,expected=label,
                target=row.get(label,missing),quote=f.quote if f else '',final=f.status if f else 'unmatched',
                title=f.title if f else '',extracted_model=f.modelPrediction if f else ''))
    write_csv(OUT/(name+'_conversation.csv'),probes)


if __name__=='__main__':
    with patch.object(socket.socket,'connect',side_effect=RuntimeError('Offline only')):
        compare(sys.argv[1])
