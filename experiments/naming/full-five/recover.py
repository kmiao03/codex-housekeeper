"""Extract private message text from known local IDs. Run only outside the repo."""
import io
import json
import pathlib as pl
import re
import zstandard as z
if pl.Path.cwd().is_relative_to(pl.Path(__file__).resolve().parents[3]):
    raise SystemExit("Run in a private study directory outside the repository.")
if pl.Path("history-local.json").exists():
    raise SystemExit("Private scratch file already exists.")
p=pl.Path.home()/'.codex'
files=[f for d in ['archived_sessions','sessions'] for f in (p/d).rglob('*.jsonl*')]
rows=json.load(open('../source-index.json'))
def events(f):
 with f.open('rb') as fp:
  stream=io.BufferedReader(z.ZstdDecompressor().stream_reader(fp)) if f.suffix=='.zst' else fp
  for line in stream:
   if b'"event_msg"' in line[:170] or b'"session_meta"' in line[:180]:
    x=json.loads(line)
    if x['type']=='event_msg' or x['type']=='session_meta':
     yield x['payload'],x['timestamp']

# Match only the explicitly selected thread IDs. A split rollout uses a suffix.
history={}
for r in rows:
    i=r['case']
    selected=sorted(f for f in files if re.fullmatch(
        r'rollout-.{19}-'+re.escape(r['thread'])+r'(?:_[\da-f-]+)?\.jsonl(?:\.zst)?',f.name))
    assert selected,i
    turns={}
    for f in selected:
        for q,d in events(f):
            kind=q.get('type')
            if kind not in ('item_completed','task_complete','turn_aborted','task_started'):continue
            tid=q.get('turn_id')
            t=turns.setdefault(tid,{'u':[],'a':'','status':'unfinished','ids':[]})
            if kind=='item_completed':
                it=q['item']
                if it['type']=='UserMessage' and it['id'] not in t['ids']:
                    t['ids'].append(it['id'])
                    for x in it['content']:
                        v=x.get('text','').strip()
                        if v and not v.startswith(('<environment_context>','# AGENTS.md instructions','<app-context>','<turn_aborted>')):
                            t['u'].append(v)
                        if x['type'].lower() in ['image','local_image','localimage']:t['u'].append('[attachment]')
                if it['type']=='AgentMessage' and it.get('phase')=='final_answer':
                    t['a']='\n'.join(x['text'] for x in it['content'] if 'text' in x)
            if kind=='task_complete':
                t['status']='completed'
                t['a']=q.get('last_agent_message') or t['a']
            if kind=='turn_aborted': t['status']='interrupted'
    out=[['\n\n'.join(t['u']),t['a'],t['status']] for t in turns.values() if t['u']]
    history[i]=out
    good=[(u,a) for u,a,s in out if a and s=='completed'][-5:]
    print(i, len(out), len(good), sum(len(u)+len(a) for u,a in good))
assert len(history)==30
pl.Path('history-local.json').write_text(json.dumps(history,ensure_ascii=False),encoding='utf8')
