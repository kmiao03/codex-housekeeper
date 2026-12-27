"""Summarize complete owner-rated chats. Never export task IDs, titles or individual votes."""
import csv
from html import escape
from pathlib import Path
import numpy as np


def compare(owner, judges, names, n_votes, folder=Path("owner-aggregate")):
    owner = np.asarray(owner, dtype=float)
    mask = np.isfinite(owner).all(axis=1)
    if not mask.any():
        raise ValueError("The export has no completely rated chats")
    x = owner[mask]
    sums = judges[:, mask].sum(axis=0)
    y = sums / len(judges)
    best = x == x.max(axis=1, keepdims=True)
    judge_best = sums == sums.max(axis=1, keepdims=True)
    n = len(x)
    print("Complete chats", n, "of", len(mask), "distinct votes in export", n_votes)
    print("Partially rated chats excluded", int((~mask & np.isfinite(owner).any(axis=1)).sum()))
    print("Top sets overlap", int((best & judge_best).any(axis=1).sum()))
    print("Mean absolute error", round(float(np.abs(x-y).mean()), 4))
    folder.mkdir(exist_ok=True)
    def write(filename, rows):
        with (folder / filename).open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    rows = []
    for j, name in enumerate(names):
        scores = x[:, j]
        rows.append(dict(method=name, chats=n, owner=round(scores.mean(), 4),
                         judges=round(y[:, j].mean(), 4), top_including_ties=int(best[:, j].sum()),
                         **{f"rated_{q}": int((scores == q).sum()) for q in range(1, 6)}))
    rows.sort(key=lambda row: -row["owner"])
    write("ratings.csv", rows)
    indices = np.random.default_rng(314159).integers(n, size=(10000, n))
    pairs = []
    for j, method in enumerate(names):
        for k, other in enumerate(names):
            if j==k:
                continue
            d = x[:, j] - x[:, k]
            lo, hi = np.percentile(d[indices].mean(axis=1), [2.5, 97.5])
            pairs.append(dict(method=method, reference=other, wins=int((d>0).sum()),
                              ties=int((d==0).sum()), losses=int((d<0).sum()),
                              delta=round(d.mean(),4), low=round(lo,4), high=round(hi,4)))
    write("comparisons.csv", pairs)
    for rated in (False, True):
        d = (x[:,6] - x[:,0])[(x[:,0]>=4)==rated]
        print("Existing title rated >=4",rated, "DeepSeek W/T/L",sum(d>0),sum(d==0),sum(d<0))
    figure(folder, rows, n)


def figure(folder, rows, n):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="480" viewBox="0 0 900 480" role="img">',
           '<title>Owner and blinded reviewers on the same chats</title>',
           '<rect width="900" height="480" fill="#f5f8f7" rx="12"/><g fill="#173d3b" font-family="Segoe UI,Arial,sans-serif">']
    def label(x, y, t, size=15, weight=400, color="#173d3b"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(t))}</text>')
    def px(v):return 185 + (v-1)*122
    label(24,38,f"How useful were the titles?  ·  {n} chats",23,700)
    label(24,66,"Average rating out of 5. Each chat has one owner score and the mean of three blinded model scores.")
    colors=["#126659","#924b21"]
    label(740,103,"Owner",14,700,colors[0])
    label(813,103,"Panel",14,700,colors[1])
    for v in range(1,6):
        label(px(v)-4,103,v,14)
        svg.append(f'<path d="M{px(v)} 115 V462" stroke="#cfdbd8" stroke-dasharray="3 4"/>')
    for i,r in enumerate(rows):
        y=138+43*i
        label(24,y+5,r["method"],16,600)
        svg.append(f'<path d="M{px(r["owner"])} {y-3} L{px(r["judges"])} {y+3}" stroke="#aabdb7" stroke-width="3"/>')
        for j,key in enumerate(("owner","judges")):
            v=r[key]
            svg.append(f'<circle cx="{px(v)}" cy="{y+6*j-3}" r="5.5" fill="{colors[j]}"/>')
            label(746+71*j,y+5,f"{v:.2f}",16,600,colors[j])
    (folder/"ratings.svg").write_text("\n".join(svg+["</g></svg>"]),encoding="utf8")
