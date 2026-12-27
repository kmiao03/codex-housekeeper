"""Validate the private mapping before producing anonymous paired statistics."""
from itertools import combinations
from collections import Counter
import csv,sys,re
from pathlib import Path
import numpy as np
from pair import options
from study import CASES,METHODS,load,save
import json

ids=[r['id'] for r in CASES]
old,new=options(Path('..')),options(Path('.'))
case_map={c["id"]:c for c in CASES}
names=['Existing title','TF-IDF','TextRank','YAKE','MiniLM','Qwen3 0.6B','DeepSeek Flash','Codex editor']
assert len(ids)==len(set(ids))==30
assert all(set(row)==set(METHODS) for group in (old,new) for row in group.values())
key=load('key.json')
used=set()
panel=[]
unique=[]
history=load("history.json")
for who in ('j1','j2','j3','owner'):
    mapping=key[who]
    assert used.isdisjoint(mapping)
    used.update(mapping)
    table={}
    seen=set()
    packets=[]
    scores={}
    if who=='owner':
        packets=[json.loads(x) for x in Path("owner/ballot.jsonl").read_text(encoding="utf8").splitlines()]
        if len(sys.argv)>1:
            result=load(sys.argv[1])
            assert result["ballot"]=="housekeeper-full-v2-"+packets[0]['task']
            scores=result["ratings"]
            assert isinstance(scores,dict) and scores and set(scores)<=set(mapping), "Empty or mismatched ballot"
    else:
        for part in ('a','b'):
            directory=Path(who,part)
            votes=load(directory/'scores.json')
            expected=set()
            for j in range(1,16):
                packet=load(directory/f'{j:02}.json')
                packet["article"]=(directory/f'{j:02}.txt').read_text(encoding="utf8")
                expected.update(packet["titles"])
                packets.append(packet)
            assert expected==set(votes)
            scores.update(votes)
    assert len(packets)==30
    assert all(type(v)==int and 1<=v<=5 for v in scores.values())
    for packet in packets:
        task=packet['task']
        assert task not in used
        used.add(task)
        titles=packet["titles"]
        i=mapping[next(iter(titles))][0]
        turns=case_map[i]["turns"]
        if who=='owner':
            assert packet['turns']==turns
            assert packet['history']==history[i]
            assert [history[i][ix][:2] for ix in packet['shown']]==turns
        else:
            article='\n\n'.join(f'USER {n}\n{u}\n\nRESPONSE {n}\n{a}' for n,(u,a) in enumerate(turns,1))
            assert packet['article']==article.replace('\r\n','\n').replace('\r','\n')
        assert len(titles)==len(set(titles.values()))
        for oid,title in titles.items():
            assert oid not in seen
            seen.add(oid)
            cid,labels,bound=mapping[oid]
            assert i==cid and bound==task
            if who=='j1':unique.append((cid,*labels[0]))
            for version,method in labels:
                assert (old,new)[version][cid][method]==title
                assert (cid,version,method) not in table
                table[cid,version,method]=scores.get(oid)
    versions=[1] if who=='owner' else [0,1]
    assert set(table)=={(i,v,m) for i in ids for v in versions for m in METHODS}
    assert set(mapping)==seen
    if scores:
        panel.append(np.array([[[table[i,v,m] for m in METHODS] for i in ids] for v in versions]))
if len(sys.argv)>1:
    from owner_stats import compare
    compare(panel[3][0],np.stack(panel[:3])[:,1],names,len(scores))
    sys.exit()
out=Path("aggregate")
out.mkdir(exist_ok=True)
panel=np.stack(panel)
assert panel.shape==(3,2,30,8)
# Integer sums avoid spurious ties in fractional scores.
sums=panel.sum(0)
short,full=sums/3
assert np.array_equal(short[:,0],full[:,0])
distinct=np.array([panel[:,v,ids.index(i),METHODS.index(m)] for i,v,m in unique])
gaps=np.concatenate([abs(distinct[:,j]-distinct[:,k]) for j,k in combinations(range(3),2)])
agreement={'unique':len(unique),'votes':int(distinct.size),'unanimous':int((np.ptp(distinct,axis=1)==0).sum()),
           'exact_pairs':int((gaps==0).sum()),'within_one':int((gaps<=1).sum()),'mae':round(float(gaps.mean()),4)}
save(out/'agreement.json',agreement)
print(agreement)
def write(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def anchors(turns):
    return [re.sub('[^a-z0-9\u4e00-\u9fff]','',a.lower()) for u,a in turns]
stable=[]
for case,prior in zip(CASES,load('../cases.json'),strict=True):
    assert case['id']==prior['id']
    x,y=anchors(case['turns']),anchors(prior['turns'])
    stable.append(len(x)==len(y) and all(len(b)>=10 and b[:10] in a for a,b in zip(x,y)))
print('Anchor-matched',sum(stable))
def avg(x):return round(float(np.mean(x)),4)
rng=np.random.default_rng(314159)
indices=rng.integers(0,30,(10000,30))
def stats(diff):
    x=diff/3
    ci=np.percentile(x[indices].mean(1),[2.5,97.5])
    return dict(delta=avg(x),low=round(float(ci[0]),4),high=round(float(ci[1]),4),
                wins=int(sum(diff>0)),ties=int(sum(diff==0)),losses=int(sum(diff<0)))
rows=[]
baseline=list(csv.DictReader(open('../aggregate/methods.csv',encoding='utf8')))
pilots=[load(f+'.json') for f in ['judge','reverse']]
for j,m in enumerate(METHODS):
    assert names[j]==baseline[j]['method']
    latency=[q['ms'] for q in load(m+'.json').values()] if m not in ('existing','editor') else []
    diff=sums[1,:,j]-sums[0,:,j]
    rows.append(dict(method=names[j],original=float(baseline[j]['mean']),old_rescored=avg(short[:,j]),
        full=avg(full[:,j]),**stats(diff),matched_n=sum(stable),matched_delta=avg(diff[stable]/3),
        same_titles=sum(new[i][m]==old[i][m] for i in ids),
        score_ge4=int(sum(full[:,j]>=4)),score_le2=int(sum(full[:,j]<=2)),
        median_chars=np.median([len(new[i][m]) for i in ids]),
        median_ms=round(float(np.median(latency)),3) if latency else '',
        p95_ms=round(float(np.percentile(latency,95)),3) if latency else '',
        secondary_mean=avg([p[i]['ratings'][m] for p in pilots for i in ids]),
        **{f'panel_{k+1}':avg(panel[k,1,:,j]) for k in range(3)}))
write(out/'methods.csv',rows)
write(out/'paired.csv',[dict(method=names[j],reference=names[k],**stats(sums[1,:,j]-sums[1,:,k]))
    for j in range(8) for k in range(8) if j!=k])
usage=[]
for stage in ['deepseek','judge','reverse']:
    responses=list(load(stage+'.json').values())
    assert len(responses)==30 and all(r['end']=='stop' for r in responses)
    total=lambda k:sum(r['usage'].get(k,0) for r in responses)
    ip,hit,op=map(total,['prompt_tokens','prompt_cache_hit_tokens','completion_tokens'])
    usd=((ip-hit)*.15+hit*.003+op*.6)/1e6
    usage.append(dict(stage=stage,calls=len(responses),input=ip,hits=hit,output=op,off_peak_usd=round(usd,9),peak_usd=round(usd*2,9)))
write(out/'usage.csv',usage)
print('API costs',sum(r['off_peak_usd'] for r in usage))
print('turn distribution',Counter(len(c['turns']) for c in CASES))
write(Path('review-key.csv'),[dict(case=i,method=m,short_score=short[k,j],new_score=full[k,j]) for j,m in enumerate(METHODS) for k,i in enumerate(ids)])
