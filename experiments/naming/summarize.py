"""Build anonymous aggregate CSVs and figures in ./aggregate, private files beside it."""
from study import *
import csv
import numpy as np
from html import escape

def csvwrite(path,rows):
    with open(path,"w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

out=Path("aggregate")
out.mkdir(exist_ok=True)
names=dict(zip(METHODS,["Existing title","TF-IDF","TextRank","YAKE","MiniLM","Qwen3 0.6B","DeepSeek Flash","Codex editor"]))
ids=[r["id"] for r in CASES]
n=len(ids)
orders=load("orders.json")
a,b=[np.array([[load(f+".json")[i]["ratings"][m] for m in METHODS] for i in ids]) for f in ["judge","reverse"]]
c=None
if Path("audit.txt").is_file():
    lines=Path("audit.txt").read_text().splitlines()
    assert len(lines)==n and all(re.fullmatch("[1-5]{8}",s) for s in lines)
    c=np.array([[int(s[orders[i]["audit"].index(m)]) for m in METHODS] for s,i in zip(lines,ids)])
from ballots import unpack
panel,agreement=unpack()
primary=panel.mean(0)
ts=[candidates(r) for r in CASES]
long=np.array([len(r["turns"])==5 for r in CASES])
assert a.shape==b.shape==(n,len(METHODS))
assert np.isin(a,[1,2,3,4,5]).all() and np.isin(b,[1,2,3,4,5]).all()
rng=np.random.default_rng(314159)
boot=rng.integers(0,n,(10000,n))
def interval(values):
    lo,hi=np.percentile(values[boot].mean(1),[2.5,97.5])
    return round(float(lo),3),round(float(hi),3)
def avg(v): return round(float(np.mean(v)),3)
metrics=[]
private=[]
for j,m in enumerate(METHODS):
    scores=primary[:,j]
    lo,hi=interval(scores)
    recorded=load(m+".json") if m not in ("editor","existing") else None
    durations=[recorded[i]["ms"] for i in ids] if recorded else []
    def pct(q): return round(float(np.percentile(durations,q)),3) if durations else ""
    metrics.append(dict(method=names[m],n=n,mean=avg(scores),ci_low=lo,ci_high=hi,
        judge1=avg(panel[0,:,j]),judge2=avg(panel[1,:,j]),judge3=avg(panel[2,:,j]),
        deepseek_check=avg((a[:,j]+b[:,j])/2),
        codex_audit=avg(c[:,j]) if c is not None else "",
        at_least_4=int(sum(scores>=4)),at_most_2=int(sum(scores<=2)),
        tied_or_best=int(sum(scores==primary.max(axis=1))),
        first_order=avg(a[:,j]),reverse_order=avg(b[:,j]),
        changed=int(sum(a[:,j]!=b[:,j])),median_chars=float(np.median([len(t[m]) for t in ts])),
        median_ms=pct(50),p95_ms=pct(95),
        short_mean=avg(scores[~long]) if (~long).any() else "",
        five_turn_mean=avg(scores[long]) if long.any() else ""))
for k,r in enumerate(CASES):
    key=r["id"]
    for j,m in enumerate(METHODS):
        private.append(dict(id=key,method=names[m],title=ts[k][m],
            r1=int(panel[0,k,j]),r2=int(panel[1,k,j]),r3=int(panel[2,k,j]),
            first=int(a[k,j]),reverse=int(b[k,j]),mean=float(primary[k,j]),
            codex=int(c[k,j]) if c is not None else ""))
paired=[]
for j,m in enumerate(METHODS):
    for ref in ["existing","qwen","minilm","editor"]:
        if m==ref:continue
        d=primary[:,j]-primary[:,METHODS.index(ref)]
        lo,hi=interval(d)
        paired.append(dict(method=names[m],reference=names[ref],wins=int(sum(d>0)),ties=int(sum(d==0)),
            losses=int(sum(d<0)),mean_delta=avg(d),ci_low=lo,ci_high=hi))
costs=[]
for file in ["deepseek","judge","reverse"]:
    values=list(load(file+".json").values())
    assert len(values)==n
    def tokens(k):return sum(x["usage"].get(k,0) for x in values)
    inp=tokens("prompt_tokens")
    hits=tokens("prompt_cache_hit_tokens")
    completion=tokens("completion_tokens")
    price=((inp-hits)*.15+hits*.003+completion*.6)/1e6
    costs.append(dict(stage=file,calls=n,input=inp,cache_hits=hits,output=completion,
        off_peak_usd=round(price,9),peak_usd=round(price*2,9)))
csvwrite(out/"methods.csv",metrics)
csvwrite(out/"paired.csv",paired)
csvwrite(out/"usage.csv",costs)
csvwrite("answer-key.csv",private)
save(out/"agreement.json",agreement)
save("diagnostics.json",dict(sessions=n,five_turn=int(sum(long)),unique_displays=agreement['unique'],
    identical_ratings=int(sum((a==b).ravel())),average_absolute_change=avg(abs(a-b)),
    differences_over_one=int(sum((abs(a-b)>1).ravel())),qwen_start=load("startup.json")["qwen_ms"]))
print(load("diagnostics.json"))

def fig(filename,title,subtitle,rows,maximum,scale,format_value,axis):
    width=910
    height=155+len(rows)*46
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img"><title>{escape(title)}</title><rect width="100%" height="100%" rx="14" fill="#f5f8f7"/>',
         '<g font-family="Segoe UI,Arial,sans-serif" fill="#132f36">']
    def label(x,y,t,size=15,bold=False,anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}">{escape(str(t))}</text>')
    label(26,37,title,23,True)
    label(26,63,subtitle)
    def pos(v):return round(195+scale(v)/scale(maximum)*587,2)
    for x,v in axis:
        svg.append(f'<path d="M{pos(x)} 85 V{height-48}" stroke="#cedbd9" stroke-dasharray="3 4"/>')
        label(pos(x),height-21,v,13,anchor="middle")
    for j,(name,value,low,high) in enumerate(rows):
        y=104+j*46
        label(26,y+5,name,16,True)
        color="#12685f" if name!="Existing title" else "#74868c"
        svg.append(f'<rect x="195" y="{y-10}" width="{max(pos(value)-195,1)}" height="20" rx="3" fill="{color}"/>')
        if low is not None:
            svg.append(f'<path d="M{pos(low)} {y} H{pos(high)} M{pos(low)} {y-6} v12 M{pos(high)} {y-6} v12" stroke="#e88d42" stroke-width="3"/>')
        label(880,y+5,format_value(value),16,True,"end")
    (out/filename).write_text('\n'.join(svg+["</g></svg>"]),encoding="utf-8")
ranked=sorted([m for m in metrics if m["method"]!="Codex editor"],key=lambda m:-m["mean"])
fig("scores.svg","Predicted usefulness of a sidebar title",
    "Mean of three blinded ratings per chat. Orange lines show 95% bootstrap intervals across chats.",
    [(x["method"],x["mean"],x["ci_low"],x["ci_high"]) for x in ranked],5,lambda v:v,lambda v:f"{v:.2f}",[(v,str(v)) for v in range(6)])
timed=sorted([x for x in metrics if x["median_ms"]!=""],key=lambda m:m["median_ms"])
fig("latency.svg","Median time to generate one title",
    "Milliseconds per request on this machine. Nonlinear axis. Model loading and corpus setup excluded.",
    [(x["method"],x["median_ms"],None,None) for x in timed],max(1000,timed[-1]["median_ms"]),
    np.log1p,lambda x:f"{x:.2f}",[(v,str(v)) for v in [0,1,10,100,1000]])
