"""Four extractive baselines. All files here are relative to the private study directory."""
import math, re, time
from collections import Counter
from itertools import chain
from study import CASES, excerpt, save, shorten
import networkx as nx
import numpy as np
import onnxruntime as ort
import yake
from tokenizers import Tokenizer

STOP=set("""a an and are as at be been but by can could did do does doing for from had has have how i if in into is it its just me my of on or our out should so than that the their them then there these they this those to up us was we were what when where which who why will with would you your im some about all more like kinda want really now guess think know right actually pretty let lets yeah ok okay well user assistant yes sure use using got get also one two need much good see any something am no not way say make thing things go mean going first still new here already might very thats really can few even lot take only same other around youre id dont ive ill done ready trying try check thought called mostly seems maybe tell just though some again little much more got nice today too probably ah oh um hey thats please should youre would could instead time being used put already been again through getting did first back want because thats yep something thats bit really really all yeah""".split())
TOKEN=re.compile(r"[a-zA-Z][a-zA-Z0-9_]*(?:[.+-][a-zA-Z0-9_]+)*\+{0,2}|\d+[a-zA-Z0-9]+|[\u4e00-\u9fff]{2,6}")
def words(text):
    return [w for w in TOKEN.findall(text) if w.lower() not in STOP and len(w)>1]
def pack(ranked):
    output=[]
    for term in ranked:
        if not words(term) or len(term)>50: continue
        parts=set(w.lower() for w in words(term))
        if parts.intersection(w.lower() for w in words(' '.join(output))): continue
        if len(' · '.join(output+[term]))>56: continue
        output.append(term)
        if len(output)==3: break
    return ' · '.join(output) or 'Untitled'
def phrases(text):
    # Contiguous unigrams and bigrams, broken at punctuation and stopwords.
    runs=[]
    for chunk in re.split(r"[^\w.+\- \t]",text):
        run=[]
        for w in TOKEN.findall(chunk):
            if w.lower() in STOP or len(w)<2:
                if run: runs.append(run)
                run=[]
            else: run.append(w)
        if run: runs.append(run)
    return [w for run in runs for i in range(len(run)) for w in
            [' '.join(run[i:i+n]) for n in (1,2) if i+n<=len(run)]]
def corpus(r): return '\n'.join(chain.from_iterable(r["turns"]))
def tfidf(text):
    p=phrases(text)
    count=Counter(w.lower() for w in p)
    def weight(t):
        return (1+math.log(count[t.lower()]))*(1+math.log((1+len(CASES))/(1+df[t.lower()])))*(1.25 if ' ' in t else 1)
    return pack(sorted(dict.fromkeys(p),key=weight,reverse=True))
def textrank(text):
    w=words(text)
    G=nx.Graph()
    G.add_nodes_from(x.lower() for x in w)
    for i,x in enumerate(w):
        for y in w[i+1:i+4]:
            a,b=x.lower(),y.lower()
            if a!=b: G.add_edge(a,b,weight=G.get_edge_data(a,b,{}).get('weight',0)+1)
    # PageRank power iteration without a SciPy dependency.
    n=len(G)
    score={k:1/n for k in G}
    degree=dict(G.degree(weight='weight'))
    for _ in range(50):
        dangling=sum(score[k] for k in G if not degree[k])
        score={k:(.15+.85*dangling)/n+.85*sum(score[j]*edge['weight']/degree[j]
                    for j,edge in G[k].items()) for k in G}
    return pack(sorted(w,key=lambda t:score[t.lower()],reverse=True))
def yaketitle(text):
    return pack([w for w,s in extractor.extract_keywords(text)])
def vectors(texts):
    batch=tok.encode_batch(texts)
    data={key:np.asarray([getattr(x,name) for x in batch],dtype=np.int64)
          for key,name in [('input_ids','ids'),('token_type_ids','type_ids'),('attention_mask','attention_mask')]}
    hidden=session.run(None,data)[0]
    pooled=(hidden*data['attention_mask'][:,:,None]).sum(1)
    return pooled/np.maximum(1e-12,np.linalg.norm(pooled,axis=1,keepdims=True))
def minilm(text):
    p=list(dict.fromkeys(phrases(text)))
    if not p: return 'Untitled'
    v=vectors(p)
    topic=vectors([text])[0]
    return pack([p[i] for i in np.argsort(-(v@topic))])
def run(name,fn):
    results={}
    for r in CASES:
        start=time.perf_counter()
        title=fn(corpus(r))
        results[r['id']]={'title':shorten(title),'ms':round((time.perf_counter()-start)*1000,3)}
    save(name+'.json',results)

if __name__=='__main__':
    df=Counter(q for r in CASES for q in {p.lower() for p in phrases(corpus(r))})
    run('tfidf',tfidf)
    run('textrank',textrank)
    extractor=yake.KeywordExtractor(lan='en',n=2,top=30)
    run('yake',yaketitle)
    tok=Tokenizer.from_file("tokenizer.json")
    tok.enable_truncation(max_length=256,direction='left')
    tok.enable_padding()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    session=ort.InferenceSession('model_quint8_avx2.onnx',opts,providers=['CPUExecutionProvider'])
    run('minilm',minilm)
