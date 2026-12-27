"""Verify the full key/ballot bijection before scoring. No released IDs."""
from itertools import combinations
import json
from pathlib import Path
import numpy as np
from study import CASES, METHODS, candidates, load

def unpack(human=None):
    key=load("key.json")
    ids=[r['id'] for r in CASES]
    names=["r1","r2","r3","owner"]
    expected={(i,m) for i in ids for m in METHODS}
    original={r["id"]:r for r in CASES}
    used=set()
    matrices=[]
    unique=[]
    for name in names:
        mapping=key[name]
        assert used.isdisjoint(mapping)
        used.update(mapping)
        packet=[json.loads(s) for s in Path(name,"ballot.jsonl").read_text(encoding="utf-8").splitlines()]
        assert len(packet)==len(CASES)
        if name=="owner":
            scores=None
            if human:
                exported=load(human)
                assert exported["ballot"]=="housekeeper-v1-"+packet[0]["task"]
                scores=exported["ratings"]
        else:
            scores=load(Path(name,"scores.json"))
        if scores is not None:
            assert set(scores)==set(mapping), "Incomplete or mismatched ballot"
            assert all(type(s)==int and 1<=s<=5 for s in scores.values())
        seen=set()
        tab={}
        for case in packet:
            assert case['task'] not in used
            used.add(case['task'])
            source={mapping[oid][0] for oid in case["titles"]}
            assert len(source)==1
            i=source.pop()
            assert original[i]["turns"]==case["turns"]
            titles=candidates(original[i])
            assert len(case["titles"])==len(set(titles.values()))
            for index,(oid,t) in enumerate(case["titles"].items()):
                assert oid not in seen
                seen.add(oid)
                row,methods,task=mapping[oid]
                assert task==case["task"] and row==i
                if name=='r1': unique.append((i,methods[0]))
                for m in methods:
                    assert titles[m]==t and (i,m) not in tab
                    tab[i,m]=scores[oid] if scores else None
        assert seen==set(mapping) and set(tab)==expected
        if scores:
            matrices.append(np.array([[tab[i,m] for m in METHODS] for i in ids]))
    batch=np.array(matrices)
    distinct=np.stack([batch[:,ids.index(i),METHODS.index(m)] for i,m in unique],axis=1)
    diffs=np.concatenate([abs(x-y) for x,y in combinations(distinct[:3],2)])
    diagnostics=dict(unique=len(unique),all_agree=int((np.ptp(distinct[:3],axis=0)==0).sum()),
        pairwise_exact=float((diffs==0).mean()),pairwise_within_one=float((diffs<=1).mean()),
        pairwise_mae=float(diffs.mean()))
    return batch,diagnostics

if __name__=="__main__":
    import sys
    data,stats=unpack(*sys.argv[1:])
    print(stats)
    for m,row in zip(METHODS,data.mean(1).T):
        print(m,'panel',round(row[:3].mean(),3),'owner' if len(row)>3 else 'raters',row[3:] if len(row)>3 else row)
