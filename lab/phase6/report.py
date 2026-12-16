"""Combine paired probes, including failures. Never aggregate repeated timings as separate calls."""
from pathlib import Path
import csv, statistics, math
from collections import Counter
from sklearn.metrics import f1_score
root=Path(__file__).resolve().parent


def save(name,data):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


summary=[]
paired=[]
for ds,n in [('reserved',500),('regression',100),('conversation',30)]:
    a,b=[list(csv.DictReader((root/f'{phase}_{ds}.csv').open(encoding='utf8'))) for phase in ('before','after')]
    assert len(a)==len(b)==3*n
    for old,new in zip(a,b):
        shared=['brief_id','category','request','expected','target']
        assert all(old[k]==new[k] for k in shared)
        row={'dataset':ds,**{k:old[k] for k in shared}}
        for prefix,r in [('before',old),('after',new)]:
            for key in ['quote','final','title','reference_model','extracted_model','pipeline_ms']:
                row[prefix+'_'+key]=r.get(key,'')
        x,y=[v['final']==v['expected'] for v in (old,new)]
        row['change']='retained' if x and y else 'lost' if x else 'gained' if y else 'still_failed'
        paired.append(row)
    for name,rows in [('before',a),('after',b)]:
        labels=['confirmed','unclear','missing']
        counts=Counter(r['expected'] for r in rows if r['final']==r['expected'])
        times=[float(r['pipeline_ms']) for r in rows[::3] if 'pipeline_ms' in r]
        total=sum(counts.values())
        summary.append(dict(dataset=ds,version=name,briefs=n,checks=n*3,correct=total,
            pass_pct=round(total*100/(n*3),2),**{k:counts[k] for k in labels},
            quoted_pct=round((counts['confirmed']+counts['unclear'])*100/(n*2),2),
            all_three=sum(all(r['final']==r['expected'] for r in rows[i:i+3]) for i in range(0,len(rows),3)),
            median_ms=round(statistics.median(times),4) if times else '',
            p95_ms=sorted(times)[math.ceil(len(times)*.95)-1] if times else '',
            supplied_target_model_correct=sum(r['reference_model']==r['expected'] for r in rows) if ds=='reserved' else '',
            supplied_target_macro_f1=round(f1_score([r['expected'] for r in rows],[r['reference_model'] for r in rows],average='macro'),4) if ds=='reserved' else ''))
    print(ds,Counter(r['change'] for r in paired if r['dataset']==ds))
save('BriefReady-phase6-metrics.csv',summary)
save('BriefReady-phase6-comparison.csv',paired)
save('BriefReady-phase6-errors.csv',[r for r in paired if r['after_final']!=r['expected']])
