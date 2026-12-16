"""Local review retrieval. No automatic substitution and no fallback to old dictionaries."""
import argparse
import json
import re
import sqlite3
import unicodedata
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]/'outputs/rag-api-audit'
def norm(t):return unicodedata.normalize('NFC',t).lower()
def compact(t):return re.sub(r'\s+','',norm(t))

def matches(query,alias):
    if compact(query)==compact(alias):return True
    stem=r'\s*'.join(re.escape(x) for x in alias.split())
    return bool(re.search(r'(?<![가-힣a-z0-9])'+stem+r'(?:은|는|이|가|을|를|의|에|에서|으로|와|과|란|이란)?(?=$|[\s.,?!()])',norm(query)))

def search(query,limit=5,kind=None,context=''):
    con=sqlite3.connect('file:'+str(ROOT/'retrieval/knowledge.sqlite3')+'?mode=ro',uri=True)
    rows=con.execute('SELECT payload FROM cards'+(' WHERE kind=?' if kind else ''),(kind,) if kind else ())
    results=[]
    for (payload,) in rows:
        c=json.loads(payload)
        if c.get('audit',{}).get('status')!='사용':continue
        aliases=c.get('aliases',[c['term']])
        found=[a for a in aliases if matches(query,a)]
        if not found:continue
        if c.get('action')=='keep_original':
            eligible=False;state='keep_original';mode='keep_original'
            if context and all(re.search(p,compact(context)) for p in c.get('required_context_patterns',[])) and not any(re.search(p,compact(context)) for p in c.get('excluded_context_patterns',[])):
                state='keep_original_optional_explanation_available'
            # The name stays intact even when a context-matched explanation is available.
        elif c['kind']=='contextual_glossary':
            eligible=bool(context) and all(re.search(p,compact(context)) for p in c['required_context_patterns'])
            excluded=bool(context) and any(re.search(p,compact(context)) for p in c['excluded_context_patterns'])
            eligible=eligible and not excluded
            state='context_matched' if eligible else 'blocked_other_sense' if excluded else 'needs_document_context'
            mode='explain_with_original_term' if eligible else 'keep_original_until_context_confirmed'
        else:
            # Official definitions and style examples are references, not substitution instructions.
            eligible=False;state='source_or_style_reference_only';mode='reference_only'
        score=(1000 if any(compact(query)==compact(a) for a in found) else 200)+max(map(len,found))
        if c['kind'] in ['contextual_glossary','preserve_familiar_term']:score+=100
        results.append(dict(score=score,state=state,action=mode,can_use_contextual_explanation=bool(eligible),
                            automatic_replacement_allowed=False,card=c))
    con.close()
    return sorted(results,key=lambda x:(-x['score'],x['card']['id']))[:limit]

if __name__=='__main__':
    p=argparse.ArgumentParser(description='문맥 검수 자료 검색. API와 자동 치환 없음.')
    p.add_argument('query');p.add_argument('--context',default='');p.add_argument('--kind',default=None)
    p.add_argument('--limit',type=int,default=5);args=p.parse_args()
    print(json.dumps(dict(query=args.query,context=args.context,results=search(args.query,args.limit,args.kind,args.context),
        api_calls=0,note='문맥 확인용 검색. 쉬운 설명을 사용자 문서 전체에 자동 적용하지 않음.'),ensure_ascii=False,indent=2))
