"""Produce a private, offline scorecard. No answer key is used or embedded."""
from pathlib import Path
import json

template=Path(__file__).with_name('scorecard.html').read_text(encoding='utf-8')
data=[json.loads(s) for s in Path("owner/ballot.jsonl").read_text(encoding="utf-8").splitlines()]
text=json.dumps(data,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
Path("review.html").write_text(template.replace("__BALLOT__",text),encoding="utf-8")
