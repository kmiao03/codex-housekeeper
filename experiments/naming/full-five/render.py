from pathlib import Path
import json

src=Path(__file__).parent
page=(src.parent/'scorecard.html').read_text(encoding="utf-8")
def replace(old,new):
    global page
    assert old in page,old
    page=page.replace(old,new)
replace('Blind title review','Full context · blind review')
replace('Title study','Full context')
replace('housekeeper-v1-', 'housekeeper-full-v2-')
replace('housekeeper-ratings.json','housekeeper-full-ratings.json')
replace('Private · Excerpts are clipped and screened.', 'Private · Screened text only. Files and tools are omitted.')
replace('</style>', """
main{max-width:1610px}.grid{grid-template-columns:1fr 1.02fr}
#context{max-height:clamp(450px,62vh,800px);position:relative}
#context,#history{overscroll-behavior:contain;scrollbar-gutter:stable}
#context .turn p,#history .turn p{line-height:1.6}
#context .turn{border-bottom:5px solid #e9eeea}
.reply{color:#697872;margin-top:15px}
#fullChat{border:0;border-radius:16px;padding:0;width:min(980px,96vw);height:91vh;max-height:94vh;color:#132f36}
#fullChat[open]{display:flex;flex-direction:column}
#fullChat::backdrop{background:rgba(7,33,32,.58)}
#fullChat .head{padding:18px 24px}
#history{overflow-y:auto;position:relative;flex:1}
#history .turn{max-width:830px;margin:auto;padding:24px}
#history .turn p{font-size:16px;white-space:pre-wrap}
#history .answer{color:#31443e}
#jumpTurn{min-width:0;max-width:100%;width:320px}
#fullChat .tools{padding:12px 24px;border-bottom:1px solid #dee7e4;justify-content:flex-start}
#fullChat h2{margin:0;font-size:20px}
.strip{padding:10px 16px;border-bottom:1px solid #e4e9e7}
.row{min-height:62px;padding:11px 13px}
#recent{font-size:12px;padding:6px 10px}
@media(max-width:1120px){.grid{grid-template-columns:1fr}#context{max-height:52vh}}
@media(max-width:530px){#fullChat .tools,#fullChat .head{padding:10px}#history .turn{padding:14px}.tools button{padding:8px}.strip{padding:10px}}
</style>""")
replace('<div id="context"></div>',"""<div class="between strip"><small id="scope"></small><button id="recent">Latest ↓</button><button id="expand" class="primary">Expand full chat</button></div><div id="context" tabindex="0"></div>""")
replace('</main>',"""</main>
<dialog id="fullChat" aria-labelledby="dialogName"><div class="head between">
<div><h2 id="dialogName"></h2><small>Full chat · Private text view · Esc to close</small></div>
<button id="dismiss" class="primary">Back to ratings</button></div>
<div class="tools"><button id="start">First</button><button id="window">Scored turns</button>
<button id="last">Latest</button><select id="jumpTurn" aria-label="Jump to an exchange"></select></div>
<div id="history" tabindex="0"></div></dialog>""")
replace(page[page.index(" r.turns.forEach"):page.index(" for(const [id,title]")]," showContext(r)\n")
replace("function render(index){",(src/'history.js').read_text(encoding="utf-8")+"\nfunction render(index){")
rows=[json.loads(line) for line in Path("owner/ballot.jsonl").read_text(encoding="utf-8").splitlines()]
for r in rows:
    assert [r['history'][n][:2] for n in r['shown']]==r.pop('turns')
blob=json.dumps(rows,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
replace('__BALLOT__',blob)
Path("review.html").write_text(page,encoding="utf-8")
