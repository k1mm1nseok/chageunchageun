"""Local candidate retrieval. Does not generate explanations or decide eligibility."""
import collections
import importlib.util
import json
import math
import re
import time
import unicodedata
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/rag-retrieval'

def tokens(text):
    words=re.findall(r'[가-힣]+|[a-z]+|[0-9]+',unicodedata.normalize('NFC',text).lower())
    return [t for w in words for t in ([w] + [w[i:i+2] for i in range(len(w)-1)] if len(w)>2 else [w])]

def style_card(c):
    return c.get('retrieval_role') in ('writing_example_not_eligibility_fact', 'writing_example_only_do_not_import_document_conditions')

def passage(c):
    fields=[c.get('term'),c.get('original') or c.get('source_excerpt'), c.get('easy_explanation') or c.get('text')]
    return '\n'.join(dict.fromkeys(x for x in fields if x))

class Retriever:
    def __init__(self, semantic=False):
        self.cards=[json.loads(l) for l in (OUT/'corpus.jsonl').read_text().splitlines()]
        self.by_id={c['id']:c for c in self.cards}
        self.style=[c for c in self.cards if style_card(c)]
        self.texts=[passage(c) for c in self.style]
        self.freq=[collections.Counter(tokens(t)) for t in self.texts]
        self.lengths=[sum(f.values()) for f in self.freq]
        self.avg=sum(self.lengths)/len(self.lengths)
        self.df=collections.Counter(t for f in self.freq for t in f)
        spec=importlib.util.spec_from_file_location('audited_search',ROOT/'work/rag-api-audit/search.py')
        self.old=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.old)
        self.model=None
        if semantic:
            import numpy as np
            import torch
            from transformers import AutoModel, AutoTokenizer
            torch.set_num_threads(4)
            self.torch=torch
            path=str(OUT/'model')
            self.tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
            self.model=AutoModel.from_pretrained(path,local_files_only=True).eval()
            self.vectors=np.load(OUT/'style-vectors.npy') if (OUT/'style-vectors.npy').exists() else None

    def encode(self,texts,prefix):
        import numpy as np
        batches=[]
        with self.torch.inference_mode():
            for start in range(0,len(texts),16):
                b=self.tokenizer([prefix+t for t in texts[start:start+16]],max_length=512,padding=True,truncation=True,return_tensors='pt')
                h=self.model(**b).last_hidden_state
                mask=b['attention_mask'][...,None]
                emb=(h*mask).sum(1)/mask.sum(1)
                batches.append(self.torch.nn.functional.normalize(emb,p=2,dim=1).numpy())
        return np.concatenate(batches)

    def lexical(self,query):
        scores=[]
        for i,f in enumerate(self.freq):
            s=0.
            for t in set(tokens(query)):
                tf=f[t]
                if not tf:continue
                idf=math.log(1+(len(self.freq)-self.df[t]+.5)/(self.df[t]+.5))
                s+=idf*tf*2.5/(tf+1.5*(.25+.75*self.lengths[i]/self.avg))
            scores.append(s)
        return scores

    def search(self,query,route='style',method='hybrid',context='',limit=3):
        t=time.perf_counter()
        if method=='baseline' or route=='term':
            hits=self.old.search(query,limit=1032,context=context)
            if route=='style':hits=[h for h in hits if style_card(h['card'])]
            else:hits=[h for h in hits if h['card']['kind'] in ('contextual_glossary','preserve_familiar_term','official_definition')]
            out=[dict(id=h['card']['id'],score=h['score'],state=h['state'],
                      eligible=h['can_use_contextual_explanation'] or h['state'].startswith('keep_original'),
                      automatic_replacement_allowed=False) for h in hits[:limit]]
        else:
            lex=self.lexical(query)
            order=sorted(range(len(lex)),key=lambda i:(-lex[i],self.style[i]['id']))
            if method=='lexical':
                selected=[i for i in order if lex[i]>0][:limit]
                scores=lex
            else:
                q=self.encode([query],'query: ')[0]
                cos=self.vectors@q
                dense=sorted(range(len(cos)),key=lambda i:(-float(cos[i]),self.style[i]['id']))
                if method=='semantic':scores=cos;selected=dense[:limit]
                else:
                    scores=[0.]*len(lex)
                    for ranking in ([i for i in order if lex[i]>0][:30],dense[:30]):
                        for rank,i in enumerate(ranking,1):scores[i]+=1/(60+rank)
                    selected=sorted(range(len(scores)),key=lambda i:(-scores[i],self.style[i]['id']))[:limit]
            out=[dict(id=self.style[i]['id'],score=float(scores[i]),lexical_score=float(lex[i]),
                      **({'cosine':float(cos[i])} if method!='lexical' else {}),
                      state='unverified_style_candidate',eligible=False,
                      automatic_replacement_allowed=False) for i in selected]
        return dict(results=out,elapsed_ms=(time.perf_counter()-t)*1000,
                    usage='writing_reference_only; never import dates, amounts or eligibility',
                    semantic_abstention_calibrated=False)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('query');p.add_argument('--route',choices=['term','style'],default='style')
    p.add_argument('--method',choices=['baseline','lexical','semantic','hybrid'],default='hybrid');p.add_argument('--context',default='')
    a=p.parse_args();r=Retriever(semantic=a.route=='style' and a.method in ('semantic','hybrid'))
    result=r.search(a.query,route=a.route,method=a.method,context=a.context)
    for hit in result['results']:
        c=r.by_id[hit['id']];hit['reference']={k:c.get(k) for k in ('term','original','source_excerpt','easy_explanation','source_url','retrieval_role','explanation_origin')}
    print(json.dumps(result,ensure_ascii=False,indent=2))
