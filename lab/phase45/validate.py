"""Cross-check published CSV files and summarize first runs separately from activity."""
from pathlib import Path
import sys,csv,json,hashlib,statistics
from collections import Counter
from lab.benchmark import normalize,cases
from backend.train_models import records
from backend.dl_verifier import MODEL_PATH
from .run import group,save
from .scenarios import generate


def check(folder):
    def read(name):
        with (folder/f"BriefReady-{name}.csv").open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        assert all(None not in row and None not in row.values() for row in rows)
        return rows
    dev,test,tasks,users,sessions,checks=map(read,('development','holdout','complete','users','sessions','checks'))
    assert list(map(len,(dev,test,tasks,users,checks)))==[5000,500,10000,1000,30000]
    assert [{k:str(v) for k,v in r.items()} for r in generate()]==dev+test
    reserved={normalize(r['request']) for r in cases()}|{normalize(r['original_request']) for r in records()}
    texts={normalize(r['request']) for r in dev+test}
    assert len(texts)==5500 and not texts&reserved
    for field in ('brief_id','project','family_id','template_id','confirmed','unclear'):
        assert not {r[field] for r in dev}&{r[field] for r in test},field
    for r in dev+test:
        assert len(r['task'].split())==5
        for label in ('confirmed','unclear'):
            assert r['request'][int(r[label+'_start']):int(r[label+'_end'])]==r[label]
    lookup={r['brief_id']:r for r in dev}
    assert len(lookup)==5000 and set(lookup)=={t['brief_id'] for t in tasks}
    assert len({r['task_id'] for r in tasks})==10000
    by_task=group(checks,'task_id')
    seen=Counter()
    model=hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()
    for t in tasks:
        bid=t['brief_id']
        seen[bid]+=1
        assert int(t['occurrence'])==seen[bid] and all(t[k]==v for k,v in lookup[bid].items())
        assert t['model_sha256']==model and float(t['latency_ms'])>0
        detail=by_task[t['task_id']]
        assert len(detail)==3 and {r['expected'] for r in detail}=={'confirmed','unclear','missing'}
        for c in detail:
            label=c['expected']
            assert c['brief_id']==bid and c['target']==t.get(label,t['missing_field'])
            assert int(c['passed'])==(c['final_status']==label)
            for k in ('finding_id','actual_quote','model_prediction','model_top_score','final_status','passed'):
                assert t[label+'_'+k]==c[k]
        passes=sum(int(c['passed']) for c in detail)
        penalty=any(c['expected']!='confirmed' and c['final_status']=='confirmed' for c in detail)
        assert passes==int(t['checks_passed']) and int(t['feedback_rating'])==max(1,2+passes-int(penalty))
        assert t['feedback_reason'] and t['feedback_source']=='automated_rubric_v1'
    for key,rows in [('username',users),('session_id',sessions)]:
        groups=group(tasks,key)
        assert len(groups)==len(rows)==len({r[key] for r in rows})
        for r in rows:
            g=groups[r[key]]
            assert int(r['tasks'])==len(g)
            col='visit' if key=='username' else 'task_in_session'
            assert [int(t[col]) for t in g]==list(range(1,len(g)+1))
            assert all(t['username']==r['username'] for t in g)
    first=[t for t in tasks if t['occurrence']=='1']
    summary=[]
    for mode,rows in [('unique',first),('interactions',tasks)]:
        for field in ('all','category','style','language','polarity'):
            for label,g in ({'all':rows} if field=='all' else group(rows,field)).items():
                n=len(g)
                summary.append(dict(basis=mode,dimension=field,segment=label,brief_runs=n,
                    total_checks=3*n,passed=sum(int(t['checks_passed']) for t in g),
                    all_three_passed=sum(t['checks_passed']=='3' for t in g),
                    **{l+'_passed':sum(int(t[l+'_passed']) for t in g) for l in ('confirmed','unclear','missing')},
                    mean_rating=round(statistics.mean(int(t['feedback_rating']) for t in g),4),
                    **{f'stars_{i}':sum(t['feedback_rating']==str(i) for t in g) for i in range(1,6)}))
    dest=folder/'BriefReady-summary.csv'
    if not dest.exists(): save(dest,summary)
    assert read('summary')==[{k:str(v) for k,v in r.items()} for r in summary]
    print('PASS: counts, generated labels, disjoint banks, text and span integrity, IDs, model hash, task joins, scoring, sessions, summary')
    print('Users, sessions, tasks, checks:',len(users),len(sessions),len(tasks),len(checks))
    print('User activity range:',min(int(r['tasks']) for r in users),max(int(r['tasks']) for r in users))
    print('Scenarios by frequency:',sorted(Counter(seen.values()).items()))
    print('Stable status and rating across repeats:',sum(len({(t['feedback_rating'],t['confirmed_final_status'],t['unclear_final_status'],t['missing_final_status']) for t in g})==1 for g in group(tasks,'brief_id').values()))
    print('Unmatched targets:', Counter(c['expected'] for c in checks if c['final_status']=='unmatched'))
    print('Median and p95 in ms:',statistics.median(float(t['latency_ms']) for t in tasks),sorted(float(t['latency_ms']) for t in tasks)[9499])
    print('Exclusions:',Counter(t['polarity'] for t in dev))
    for r in summary:
        if r['dimension']=='all':print(r)


if __name__=='__main__':
    check(Path(sys.argv[1]))
