"""Offline batch. Use a fresh output directory, e.g. python -m lab.phase45.run new_results"""
import csv, sys, random, json, socket
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from backend.pipeline import BriefReadyPipeline
from backend.dl_verifier import METRICS_PATH
from lab.benchmark import run_one,match
from .scenarios import generate, SEED, BANK


def save(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def schedule(rows):
    rng=random.Random(SEED+2)
    visits=[]
    # Balanced category exposure. Give each profile one specialty, vary activity from 2 to 18.
    for ci,cat in enumerate(BANK):
        pool=[r for r in rows if r['category']==cat]
        deck=pool+rng.choices(pool,k=len(pool))
        rng.shuffle(deck)
        counts=[n for _ in range(100) for n in (rng.randint(2,10),)]
        counts += [20-n for n in counts]
        rng.shuffle(counts)
        for j,n in enumerate(counts):
            user=f"sim_{ci*200+j+1:04}"
            persona=rng.choice(["Freelancer","Agency lead","Project manager","Business owner","Student founder"])
            visit=0
            session=0
            while visit<n:
                session+=1
                for step in range(min(rng.randint(1,5),n-visit)):
                    visit+=1
                    visits.append((user,persona,f"{user}_s{session:02}",visit,step+1,deck.pop()))
        assert not deck
    return visits


def score(row,result,key):
    checks=[]
    reasons=[]
    for label in ('confirmed','unclear','missing'):
        f=match(result,row,label)
        target=row.get(label,row['missing_field'])
        actual=f.status if f else 'unmatched'
        success=actual==label
        if not success:
            reasons.append(f"Expected {label} for “{target}”, got {actual}")
        checks.append(dict(task_id=key,brief_id=row['brief_id'],expected=label,target=target,
            finding_id=f.id if f else '',actual_quote=f.quote if f and f.quote else '',
            model_prediction=f.modelPrediction if f else '',model_top_score=f.modelTopScore if f else '',
            final_status=actual,passed=int(success),corrected_status='',reviewer='pending'))
    unsafe=any(c['final_status']=='confirmed' and not c['passed'] for c in checks)
    rating=max(1,5-len(reasons)-int(unsafe))
    if unsafe:
        reasons.append("Extra point deducted for an unexpected confirmation")
    reason=". ".join(reasons) if reasons else f"Found “{row['confirmed']}”, flagged “{row['unclear']}” and identified missing {row['missing_field']}."
    return checks,rating,reason


def run(folder):
    data=list(generate())
    dev=[r for r in data if r["split"]=="development"]
    test=[r for r in data if r["split"]=="evaluation_only"]
    assert len(dev)==5000 and len(test)==500
    folder.mkdir(parents=True,exist_ok=False)
    save(folder/'BriefReady-development.csv',dev)
    save(folder/'BriefReady-holdout.csv',test)
    model=BriefReadyPipeline()
    assert model.dl_verifier.loaded
    digest=json.loads(METRICS_PATH.read_text())["weights_sha256"]
    tasks,details=[],[]
    seen=Counter()
    for index,(user,persona,session,visit,step,r) in enumerate(schedule(dev),1):
        key=f"T{index:05}"
        seen[r['brief_id']]+=1
        result,ms=run_one(model,r)
        checks,rating,reason=score(r,result,key)
        details.extend(checks)
        tasks.append(dict(task_id=key,username=user,persona=persona,session_id=session,visit=visit,
            task_in_session=step,task=r['task'],feedback_rating=rating,feedback_reason=reason,
            feedback_source='automated_rubric_v1',**{k:v for k,v in r.items() if k!='task'},
            occurrence=seen[r['brief_id']],execution='simulated_local',engine='python_offline',
            model_sha256=digest,seed=SEED+2,latency_ms=ms,clarity=result.clarityScore,
            readiness=result.readinessLabel,confirmed_count=result.counts.confirmed,
            unclear_count=result.counts.unclear,missing_count=result.counts.missing,
            checks_passed=sum(c['passed'] for c in checks),
            **{c['expected']+'_'+k:c[k] for c in checks for k in
               ('finding_id','actual_quote','model_prediction','model_top_score','final_status','passed')}))
        if index%2000==0:
            print(index,flush=True)
    save(folder/'BriefReady-complete.csv',tasks)
    save(folder/'BriefReady-checks.csv',details)
    save(folder/'BriefReady-users.csv',[dict(username=u,persona=g[0]['persona'],category=g[0]['category'],
        tasks=len(g),sessions=len({r['session_id'] for r in g}),unique_briefs=len({r['brief_id'] for r in g}),
        mean_automated_rating=round(sum(r['feedback_rating'] for r in g)/len(g),4))
        for u,g in group(tasks,'username').items()])
    save(folder/'BriefReady-sessions.csv',[dict(session_id=s,username=g[0]['username'],tasks=len(g),
        first_task=g[0]['task_id'],last_task=g[-1]['task_id'],pipeline_ms=round(sum(r['latency_ms'] for r in g),3))
        for s,g in group(tasks,'session_id').items()])


def group(rows,key):
    groups={}
    for row in rows:
        groups.setdefault(row[key],[]).append(row)
    return groups


if __name__=='__main__':
    with patch.object(socket.socket,'connect',side_effect=RuntimeError('Network disabled for batch')):
        run(Path(sys.argv[1]))
