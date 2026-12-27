"""Build fork-specific blind ballots. Current working directory is private."""
import json, random, secrets, sys
from pathlib import Path
from study import CASES, METHODS, shorten, load, save

def options(folder):
    cases=load(folder/'cases.json')
    out={}
    files={m:load(folder/(m+'.json')) for m in METHODS if m not in ['existing','editor'] and (folder/(m+'.json')).exists()}
    for c in cases:
        k=c["id"]
        out[k]={m:shorten(c[m] if m in c else files[m][k]['title']) for m in METHODS if m in c or m in files}
    return out

def expand():
    if Path('key.json').exists():raise SystemExit('Existing ballots. Keep your key.')
    rng=random.SystemRandom()
    sources=[options(Path('..')),options(Path('.'))]
    assert list(sources[0])==list(sources[1]) and len(CASES)==30
    assert len(next(iter(sources[1].values())))>=7
    history=load('history.json')
    seen=set()
    def code():
        while True:
            v=secrets.token_hex(4)
            if v not in seen:seen.add(v);return v
    key={}
    # Balance workload between halves independently of the title methods.
    groups=[[],[]]
    for pos,c in enumerate(sorted(CASES,key=lambda c:-len(json.dumps(c['turns'],ensure_ascii=False)))):
        groups[pos%2].append(c)
    for prefix in ['j1','j2','j3','owner']:
        key[prefix]={}
        target=Path(prefix)
        target.mkdir(exist_ok=True)
        blocks=groups if prefix!='owner' else [CASES]
        for z,items in enumerate(blocks):
            rows=items.copy()
            rng.shuffle(rows)
            for k,c in enumerate(rows):
                cid=c['id']
                task=code()
                bytext={}
                for version,source in enumerate(sources):
                    if version==0 and prefix=='owner': continue
                    for method,text in source[cid].items():
                        bytext.setdefault(text,[]).append([version,method])
                titles={}
                texts=list(bytext)
                rng.shuffle(texts)
                for text in texts:
                    tid=code()
                    titles[tid]=text
                    key[prefix][tid]=[cid,bytext[text],task]
                packet=dict(task=task,turns=c['turns'],titles=titles)
                if prefix=='owner':
                    packet["history"]=history[cid]
                    eligible=[ix for ix,(_,a,status) in enumerate(history[cid]) if a and status=='completed'][-5:]
                    assert [history[cid][ix][:2] for ix in eligible]==c['turns']
                    packet["shown"]=eligible
                    with (target/'ballot.jsonl').open('a',encoding='utf8') as f:print(json.dumps(packet,ensure_ascii=False),file=f)
                else:
                    path=target/('a' if z==0 else 'b')
                    path.mkdir(exist_ok=True)
                    # Split into plain text files to avoid UI truncation on long messages.
                    article='\n\n'.join(f'USER {n}\n{u}\n\nRESPONSE {n}\n{a}' for n,(u,a) in enumerate(c['turns'],1))
                    file=f"{k+1:02}"
                    (path/(file+'.txt')).write_text(article,encoding='utf8')
                    save(path/(file+'.json'),dict(task=task,titles=titles))
    save("key.json",key)
    print('Option counts', {k:len(v) for k,v in key.items()})
    for z in 'ab':
        print(z,sum(p.stat().st_size for p in (Path("j1")/z).glob("*.txt")))
if __name__=='__main__':expand()
