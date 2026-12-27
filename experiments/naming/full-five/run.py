"""Run in a private directory beside the old cases.json, with .. (source directory) on PYTHONPATH."""
import sys
from pathlib import Path
import study as s

def extract():
    import extract as e
    import numpy as np
    e.df=e.Counter(q for r in s.CASES for q in {p.lower() for p in e.phrases(e.corpus(r))})
    e.run('tfidf',e.tfidf)
    e.run('textrank',e.textrank)
    e.extractor=e.yake.KeywordExtractor(lan='en',n=2,top=30)
    e.run('yake',e.yaketitle)
    e.tok=e.Tokenizer.from_file('tokenizer.json')
    e.tok.enable_padding()
    opts=e.ort.SessionOptions()
    opts.intra_op_num_threads=4
    e.session=e.ort.InferenceSession('model_quint8_avx2.onnx',opts,providers=['CPUExecutionProvider'])
    def minilm(text):
        parts=list(dict.fromkeys(e.phrases(text)))
        if not parts: return 'Untitled'
        pv=np.vstack([e.vectors(parts[i:i+64]) for i in range(0,len(parts),64)])
        ids=e.tok.encode(text,add_special_tokens=False).ids
        blocks=[ids[i:i+254] for i in range(0,len(ids),254)]
        # Keep every wordpiece. Pool across blocks before normalizing.
        total=0
        for chunk in blocks:
            x=np.array([[e.tok.token_to_id('[CLS]'),*chunk,e.tok.token_to_id('[SEP]')]],dtype=np.int64)
            out=e.session.run(None,{'input_ids':x,'attention_mask':np.ones_like(x),'token_type_ids':np.zeros_like(x)})[0]
            total=total+out[0].sum(axis=0)
        v=total/max(np.linalg.norm(total),1e-12)
        return e.pack([parts[i] for i in np.argsort(-(pv@v))])
    e.run("minilm",minilm)

if __name__=='__main__':
    command=sys.argv[1]
    if command=='local':
        s.local(12288)
    elif command=='extract':
        extract()
    elif command in ['deepseek','judge','reverse']:
        s.MAX_PAYLOAD=160000
        s.RESERVATION_LIMIT=5.0-sum(map(float,Path('../reservations.txt').read_text().split()))
        s.remote(command)
    elif command=='orders':
        s.orders()
    else: raise SystemExit('Select local, extract, deepseek, orders, judge or reverse')
