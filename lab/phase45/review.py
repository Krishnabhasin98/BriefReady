"""Inspect raw extractor spans once per development request. Does not alter scores."""
import csv,sys
from collections import Counter
from pathlib import Path
from backend.extractor import extract_candidates
from .run import save


def review(folder):
    data=[]
    with (folder/'BriefReady-complete.csv').open(encoding='utf-8-sig',newline='') as f:
        for t in csv.DictReader(f):
            if t['occurrence']!='1':
                continue
            candidates,_=extract_candidates(t['request'])
            for label in ('confirmed','unclear'):
                if t[label+'_passed']=='1':
                    continue
                a,b=int(t[label+'_start']),int(t[label+'_end'])
                overlap=[c for c in candidates if c.start is not None and c.end is not None and c.start<b and c.end>a]
                reason='overlap_only' if overlap else 'no_overlap'
                data.append(dict(brief_id=t['brief_id'],category=t['category'],style=t['style'],expected=label,
                    target=t[label],diagnostic=reason,raw_extractor_spans=' | '.join(f'{c.proposed_status}: {c.quote}' for c in overlap),
                    request=t['request'],review='pending'))
    assert len(data)==7990 and len({(r['brief_id'],r['expected']) for r in data})==len(data)
    print(Counter((r['expected'],r['diagnostic']) for r in data))
    print(Counter((r['category'],r['diagnostic']) for r in data if r['expected']=='confirmed'))
    save(folder/'BriefReady-review.csv',data)


if __name__=='__main__':
    review(Path(sys.argv[1]))
