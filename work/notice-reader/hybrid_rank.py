"""Shared CPU scoring for the archive and reviewed examples. No LLM or network."""
from pathlib import Path
from functools import lru_cache
import re, json, hashlib, os, threading
from collections import namedtuple, OrderedDict
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'outputs/rag-integration/v1'
MODEL=ROOT/'outputs/rag-retrieval/model'
LOCK=threading.RLock()
Item=namedtuple('Item','words grams areas')
def terms(text):
    words=set(re.findall('[가-힣a-z]{2,}',text.lower()))
    roots={re.sub(r'(?<=..)(으로|에서|까지|에게|을|를|은|는|의|이|가|에|와|과)$','',w) for w in words}
    return roots,{w[i:i+2] for w in roots for i in range(len(w)-1)}
def item(text,areas):
    return Item(*terms(text),frozenset(a for a,r in areas if r.search(text)))
def features(q,d,cos):
    a=len(q.words&d.words)
    b=len(q.grams&d.grams)
    return (float(cos),a/max(1,len(q.words)),b/max(1,len(q.grams)),
            b/max(1,len(q.grams)+len(d.grams)-b),float(bool(q.areas&d.areas)))
def score(features,weights):
    return sum(a*b for a,b in zip(features,weights))
def areas(model):
    return [(a,re.compile(p)) for a,p in model['domains'].items()]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
@lru_cache(maxsize=1)
def version():
    if os.getenv('NOTICE_HYBRID','1')=='0':return ''
    try:return digest(DIR/'rank.json')
    except OSError:return ''

# Lazy loading keeps the lexical route available on installations without torch.
@lru_cache(maxsize=1)
def encoder():
    import torch
    from transformers import AutoTokenizer,AutoModel
    torch.set_num_threads(min(torch.get_num_threads(),4))
    return (torch,AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True),
            AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval())
def encode(texts):
    with LOCK:
        import numpy as np
        torch,tok,model=encoder()
        vectors=[]
        with torch.inference_mode():
            for pos in range(0,len(texts),24):
                batch=tok(['query: '+t[:800] for t in texts[pos:pos+24]],max_length=128,
                          padding=True,truncation=True,return_tensors='pt')
                h=model(**batch).last_hidden_state
                mask=batch.attention_mask[...,None]
                vectors.append(torch.nn.functional.normalize((h*mask).sum(1)/mask.sum(1),dim=1).numpy())
        return np.concatenate(vectors)

def in_clause(text,term,pattern):
    from term_matching import matches_term
    for s in re.split(r'[\n!?;]|(?<=[다요])\.',text):
        if not matches_term(s,[term]):continue
        if term=='사유' and re.search('재산|토지|개인 소유|사유지|철학',s):continue
        if term=='관할' and not re.search(r'관할\s*(?:기관|관청|경찰서|행정|세무서|주민센터|시청|구청|사무소|지사|지원센터)',s):continue
        if term=='배우자' and re.search(r'함께 배우자|배우자[!]|공부|배워',s):continue
        if term=='기한' and re.search('근거|의한|에 기한',s):continue
        if re.search(pattern,s):return True
    return False

# Reuse embeddings between extract, write and repair. Bounded process memory only.
_vectors=OrderedDict()
@lru_cache(maxsize=2)
def index(stamp):
    if not version():return None
    import numpy as np
    config=json.loads((DIR/'rank.json').read_text())
    if config['base']!=stamp:return None
    for name in ('examples.json','examples.npy','glosses.json','profile.json'):
        if digest(DIR/name)!=config['hashes'][name]:raise ValueError('RAG snapshot mismatch')
    ids=np.array(json.loads((DIR/'examples.json').read_text())['ids'])
    vectors=np.load(DIR/'examples.npy',allow_pickle=False,mmap_mode='r')
    if len(ids)!=len(vectors):raise ValueError('Vector ID mismatch')
    config["profile"]=json.loads((DIR/"profile.json").read_text())
    return config,areas(config),ids,{int(k):i for i,k in enumerate(ids)},vectors,json.loads((DIR/'glosses.json').read_text())

def soft_error(exc):
    import logging
    logging.getLogger(__name__).warning('Hybrid retrieval unavailable (%s), using lexical retrieval',type(exc).__name__)

def batch_vectors(stamp,texts):
    try:
        inputs=list(dict.fromkeys(t for t in texts if len(t.strip())>=6))
        if not inputs or not index(stamp):return {}
        keys={t:hashlib.sha256(t.encode()).digest() for t in inputs}
        with LOCK:
            hits={t:_vectors[key] for t,key in keys.items() if key in _vectors}
            missing=[t for t in inputs if t not in hits]
            if missing:hits.update(zip(missing,encode(missing)))
            for t,v in hits.items():
                _vectors[keys[t]]=v
                _vectors.move_to_end(keys[t])
            while len(_vectors)>512:_vectors.popitem(last=False)
            return hits
    except (RuntimeError,OSError,ImportError,ValueError,KeyError,TypeError) as exc:
        soft_error(exc)
        return {}

def nearest(stamp,text,vector):
    if vector is None:return [],None
    import numpy as np
    config,domains,keys,positions,mat,_=index(stamp)
    sims=mat@vector
    query=item(text,domains)
    def rerank(key,src):
        if key not in positions:return 0.0
        return score(features(query,item(src,domains),sims[positions[key]]),config['weights'])
    return keys[np.argsort(-sims,kind='stable')[:24]].tolist(),rerank

def extra_terms(stamp,units,ids,existing):
    try:
        active=index(stamp)
    except (RuntimeError,OSError,ImportError,ValueError,KeyError,TypeError) as exc:
        soft_error(exc)
        return []
    if not active:return []
    used={t for r in existing for t in (r.get('term'),r.get('original_example')) if t}
    found=[]
    priorities={}
    for card in active[-1]:
        term=card['term']
        if term in used:continue
        refs=list(dict.fromkeys(units[k]['source'] for k in ids if k in units and term in re.sub(r'\s+','',units[k]['text'])
                   and in_clause(units[k]['text'],term,card['pattern'])))
        if refs:
            # Frequency is only a tie breaker among terms already grounded in this input.
            contextual=active[0]['profile'].get(term,{})
            nearby={w for k in ids if k in units and units[k]['source'] in refs and term in re.sub(r'\s+','',units[k]['text'])
                    for w in terms(units[k]['text'])[0]}
            priorities[term]=sum(contextual.get(w,0.) for w in nearby)
            found.append(dict(id='archive-gloss/'+term,role='term_explanation_candidate',term=term,
                              explanation=card['easy'],eligible_source_ids=refs,automatic_substitution=False,
                              scope='이 표현의 뜻을 풀어 쓸 때만 참고. 대상과 의무는 현재 원문에서 확인.'))
    return sorted(found,key=lambda r:-priorities[r['term']])[:3]
