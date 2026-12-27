"""Create independent, anonymized packets. Keep the mapping file away from raters."""
import json
from pathlib import Path
import random, secrets
from study import CASES, candidates, save

if Path("key.json").exists():
    raise SystemExit("Key exists. Keep it until all ballots have been matched.")
rng=random.SystemRandom()
mapping={}
seen=set()
def code():
    while True:
        token=secrets.token_hex(4)
        if token not in seen:
            seen.add(token)
            return token
for name in ["r1","r2","r3","owner"]:
    mapping[name]={}
    order=CASES.copy()
    rng.shuffle(order)
    packet=[]
    for row in order:
        task=code()
        by_text={}
        for method,text in candidates(row).items():
            by_text.setdefault(text,[]).append(method)
        options=list(by_text)
        rng.shuffle(options)
        titles={}
        for text in options:
            oid=code()
            mapping[name][oid]=[row["id"],by_text[text],task]
            titles[oid]=text
        packet.append({"task":task,"turns":row['turns'],"titles":titles})
    Path(name).mkdir(exist_ok=True)
    with open(Path(name)/"ballot.jsonl","x",encoding="utf-8") as f:
        for case in packet: print(json.dumps(case,ensure_ascii=False),file=f)
save("key.json",mapping)
