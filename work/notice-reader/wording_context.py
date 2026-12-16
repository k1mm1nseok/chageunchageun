"""Bounded local wording examples; no embeddings or API needed per upload."""
import json
from functools import lru_cache
from rag import CORPUS
from hybrid_rank import extra_terms
from notice_wording import select_more
from verified_examples import select_units,structure_examples,wording_spans
from reviewed_terms import allowed_for_unit,number_examples
from term_matching import local_match,sense_allowed


@lru_cache(maxsize=4)
def pairs(stamp):
    cards=[json.loads(s) for s in CORPUS.read_text().splitlines()]
    return [c for c in cards if c.get('audit',{}).get('status')=='사용' and
            c.get('kind') in ('authored_simplification_pair','published_editing_pair')]


def select(rag,units,ids,limit=None, *, short_hints=False):
    sources={units[k]['source'] for k in ids if k in units}
    text='\n'.join(units[k]['text'] for k in ids if k in units)
    eligible=[r for r in rag.get('references',[]) if sources&set(r.get('eligible_source_ids',[]))
              and any(units[k]['source'] in r.get('eligible_source_ids',[]) and
                      allowed_for_unit(r,units[k]['text']) and local_match(r,units[k]['text']) for k in ids if k in units)]
    # Context restrictions and provenance travel with the prompt, not only logs.
    fields=('id','role','term','aliases','explanation','original_example','scope','eligible_source_ids',
            'required_context_patterns','excluded_context_patterns','source_url')
    refs=[{k:r[k] for k in fields if k in r} for r in eligible[:limit]]
    if rag.get("metadata",{}).get("api_example_database"):
        # Long notices use only source-bound short glosses. Never encode
        # hundreds of whole sentences just to discard long style examples.
        if not short_hints:refs.extend(select_units(units,ids))
        refs.extend(number_examples(units,ids))
        refs.extend(structure_examples(units,ids))
        refs.extend(wording_spans(units,ids))
        refs.extend(extra_terms(rag["metadata"]["api_example_database"],units,ids,refs))
    refs.extend(select_more(units,ids,refs))
    return scoped(refs,units,ids)


def scoped(refs,units,ids):
    """Bind each shortcut to its own sentence; keep full audit metadata locally."""
    out=[]
    for r in refs:
        term=r.get('term') or r.get('original_example','')
        if r.get('role')=='keep_original_name':
            out.append(r);continue
        if term=='신청' and ('지원' in r.get('explanation','') or '급여' in r.get('explanation','')):continue
        sources=r.get('eligible_source_ids',[])
        if not sources:
            # Pure lexical neighbours with no evidence mapping used to import
            # unrelated notices, including their eligibility rules.
            continue
        matched=[]
        for k in ids:
            if k not in units or units[k]['source'] not in sources:continue
            text=units[k]['text']
            if r.get('term') and not local_match(r,text):continue
            if not sense_allowed(term,text,r.get('explanation')or ''):continue
            if r['id'].startswith('notice-v11/'):
                from local_reading import cards,signature,matches
                c=cards(signature()).get(term)
                if not c or not next(matches(c,text),None):continue
            elif r.get('reference_kind')=='wording' and term and ''.join(term.split()) not in ''.join(text.split()):continue
            matched.append(k)
        if matched:
            out.append({**r,'eligible_units':matched,'eligible_source_ids':list(dict.fromkeys(units[k]['source'] for k in matched))})
    return out


def prompt_refs(refs):
    """Omit historical prose and provenance from the model input, never source facts."""
    result=[];seen=set()
    for r in refs:
        style=r.get('role','').startswith('style')
        paired=(r.get('reference_kind')=='sentence' and r['id'].startswith('reviewed-api-')
                and r.get('score',0)>=15 and '〈수치 ' in r.get('original_example','')
                and '〈수치 ' in r.get('explanation',''))
        if style and not (paired or r.get('reference_kind')=='wording' or r['id'].startswith(('reviewed-range-example/','reviewed-structure/'))):
            continue
        term=r.get('term') or r.get('original_example','')
        if not term:continue
        key=(''.join(term.split()),tuple(r.get('eligible_units',())),r.get('role'))
        if key in seen:continue
        seen.add(key)
        fields=('id','role','term','explanation','eligible_units','scope')
        row={k:r[k] for k in fields if r.get(k)}
        if not r.get('term'):row['original_example']=term
        result.append(row)
    return result
