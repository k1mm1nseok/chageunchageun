"""Audited references for wording only. No network, training, or fact authority."""
import hashlib
import importlib.util
import json
import re
import threading
from pathlib import Path
from term_matching import matches_term,context_allowed,sense_allowed

ROOT=Path(__file__).resolve().parents[2]
CORPUS=ROOT/'outputs/rag-api-audit/retrieval/cards.jsonl'
INDEX=ROOT/'outputs/rag-retrieval'
LOCK=threading.Lock()
ENGINE=None
CARDS=None
MAX_STYLE=12
MAX_QUERIES=24
HELP_FILE=Path(__file__).with_name("reading_glossary.json")

def engine():
    global ENGINE
    with LOCK:
        if ENGINE is None:
            spec=importlib.util.spec_from_file_location('reader_retriever',ROOT/'work/rag-retrieval/retriever.py')
            mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            candidate=mod.Retriever(semantic=True)
            meta=json.loads((INDEX/'index-metadata.json').read_text())
            manifest=json.loads((INDEX/'manifest.json').read_text())
            if hashlib.sha256(CORPUS.read_bytes()).hexdigest()!=manifest['source_sha256']:
                raise ValueError('Stale corpus')
            if meta['ids']!=[c['id'] for c in candidate.style] or candidate.vectors is None:
                raise ValueError('Stale vector index')
            if hashlib.sha256('\n'.join(candidate.texts).encode()).hexdigest()!=meta['input_sha256']:
                raise ValueError('Stale index text')
            ENGINE=candidate
    return ENGINE

def collect(passages, *, include_style=True):
    global CARDS
    if CARDS is None:
        CARDS=[json.loads(l) for l in CORPUS.read_text().splitlines()]
    references={};warnings=[]
    def put(card,role,ref,score=None):
        if card.get('audit',{}).get('status')!='사용':return
        rid=card['id']
        if rid not in references:
            references[rid]=dict(id=rid,role=role,term=card['term'],
                explanation=card.get('easy_explanation') or card.get('text') or card['term'],
                original_example=card.get('original') or card.get('source_excerpt') or '',
                scope=card.get('api_review',{}).get('scope') or card.get('scope',''),
                aliases=card.get('aliases',[card['term']]),
                required_context_patterns=card.get('required_context_patterns',[]),
                excluded_context_patterns=card.get('excluded_context_patterns',[]),
                source_url=card.get('source_url'),explanation_origin=card.get('explanation_origin'),
                eligible_source_ids=[],automatic_substitution=False)
        if ref not in references[rid]['eligible_source_ids']:references[rid]['eligible_source_ids'].append(ref)
        if score is not None:references[rid]['similarity']=max(score,references[rid].get('similarity',0))

    # Match original terms; never replace text at retrieval time.
    for c in CARDS:
        if c['kind'] not in ('contextual_glossary','preserve_familiar_term','official_definition'):continue
        if c.get('term')=='납부':
            c={**c,'required_context_patterns':['돈|비용|요금|기한|통지|[0-9,]+원']}
        for ref,block in passages.items():
            text=block['text'];compact=re.sub(r'\s+','',text.lower())
            matched=matches_term(text,c.get('aliases',[c['term']]))
            if not matched:continue
            if c['kind']=='preserve_familiar_term':put(c,'keep_original_name',ref);continue
            allowed=all(re.search(p,compact) for p in c.get('required_context_patterns',[]))
            excluded=any(re.search(p,compact) for p in c.get('excluded_context_patterns',[]))
            if allowed and not excluded and sense_allowed(c['term'],text,c.get('easy_explanation')or ''):put(c,'term_explanation_candidate',ref)

    # Audited published mappings were previously excluded solely because their
    # kind changed during review. Retrieve as candidates, not UI definitions.
    # No vector model load; the exact source term must occur in this document.
    familiar={r['term'] for r in references.values() if r['role']=='keep_original_name'}
    candidates=[]
    for c in CARDS:
        if c.get('kind')!='api_reviewed_reference' or c.get('source_evidence_type')!='published_term_mapping_not_complete_definition':continue
        if c.get('audit',{}).get('status')!='사용' or c.get('term') in familiar:continue
        # The audited sense is not permission to use it in every document.
        # Especially do not interpret money/credit points as an emphasis point.
        if c.get('term')=='포인트':
            c={**c,'required_context_patterns':['강조|핵심|중점'],
                'excluded_context_patterns':['충전|적립|카드|결제|지원금|금액']}
        if c.get('term')=='소요':
            c={**c,'required_context_patterns':['시간|기간|비용|예산|[0-9]+(?:일|시간|분|원)'],
                'excluded_context_patterns':['소요사태|폭동']}
        aliases=list(c.get('aliases',[c['term']]))
        if c['term'].endswith('하다') and len(c['term'])>=4:aliases.append(c['term'][:-2])
        if any(len(a.strip())<2 for a in aliases):continue
        matches=[ref for ref,p in passages.items() if matches_term(p['text'],aliases) and context_allowed(p['text'],c) and sense_allowed(c['term'],p['text'],c.get('easy_explanation')or '')]
        if matches:candidates.append((len(matches),c,matches,aliases))
    for _,c,matches,aliases in sorted(candidates,key=lambda x:(-x[0],x[1]['id'])):
        for ref in matches:put(c,'wording_candidate_not_definition',ref)
        references[c['id']]['aliases']=aliases

    # Exact source-term help is kept separate from semantic writing examples.
    # The glossary defines words, never applicant eligibility or notice facts.
    help_cards=json.loads(HELP_FILE.read_text())
    for c in help_cards:
        for ref,block in passages.items():
            compact=re.sub(r'\s+','',block['text'])
            if not matches_term(block['text'],c['aliases']):continue
            if not all(re.search(pattern,compact) for pattern in c.get('required_context_patterns',[])):continue
            if any(re.search(pattern,compact) for pattern in c.get('excluded_context_patterns',[])):continue
            rid=c['id']
            if rid not in references:
                references[rid]={k:v for k,v in c.items() if k!='kind'}
                references[rid]['eligible_source_ids']=[]
            references[rid]['eligible_source_ids'].append(ref)

    # Bound supplementary retrieval, not the source document. Full source goes to the LLM.
    eligible=[(ref,b['text']) for ref,b in passages.items() if include_style and len(b['text'].strip())>=35]
    if len(eligible)>MAX_QUERIES:
        # Even coverage across the document, no notice-specific keywords.
        eligible=[eligible[round(i*(len(eligible)-1)/(MAX_QUERIES-1))] for i in range(MAX_QUERIES)]
    try:
        if eligible:
            e=engine()
            vectors=e.encode([text[:800] for _,text in eligible],'query: ')
            scored=[]
            for (ref,_),vec in zip(eligible,vectors):
                sims=e.vectors@vec
                for idx in sims.argsort()[-2:][::-1]:scored.append((float(sims[idx]),e.style[int(idx)],ref))
            # These remain unverified candidates: the model must reject wrong subjects/senses.
            chosen=set()
            for score,c,ref in sorted(scored,key=lambda x:-x[0]):
                if c['id'] not in chosen and len(chosen)>=MAX_STYLE:continue
                chosen.add(c['id']);put(c,'style_candidate_not_document_facts',ref,score)
    except (ImportError,OSError,ValueError,RuntimeError):
        warnings.append('문장 표현 참고 자료를 찾지 못해 원문과 용어 풀이만 사용했습니다.')
    ordered=sorted(references.values(),key=lambda x:({'keep_original_name':0,'curated_term_help':1,'term_explanation_candidate':2,'wording_candidate_not_definition':3,'style_candidate_not_document_facts':4}[x['role']],-x.get('similarity',0)))
    # Keep all source-matched terms locally. The writer selects only references
    # occurring in its own units; document-wide caps lost later-page vocabulary.
    return dict(references=ordered,warnings=warnings,
        metadata=dict(reading_help_sha256=hashlib.sha256(HELP_FILE.read_bytes()).hexdigest(),corpus_sha256=hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
          style_query_passages=len(eligible),style_search_enabled=include_style,source_passages=len(passages),
          omitted_reference_candidates=0,
          retrieval_only=True,semantic_match_is_not_permission=True,
          uploaded_document_is_only_eligibility_date_amount_authority=True))
