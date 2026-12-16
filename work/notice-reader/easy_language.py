# coding: utf-8
"""Small traceable language edits and reading aids, never eligibility inference.

No bulk glossary replacement, invented definitions or generated explanations are
silently substituted. Full sentence generation remains the LLM's responsibility.
"""
import re
import copy
import review_bridge
from expression_bank import add_notes
from grounded_phrases import reading_aids
from fact_checks import check_facts,restore_source_year_notation
from term_matching import matches_term,local_match
from local_reading import attach_notes
from reviewed_terms import parse as boundaries
from plain_language_policy import sentence_findings
VERSION='2026-12-10-source-bound-reading-v4'

def procedural_phrases(text):
    """A few auditable grammatical edits, not a general term substitution."""
    if any(mark in text for mark in ('「','」','"','“','”','http','[',']')):return text,[]
    edits=[]
    endings={'해요':'내요','하면':'내면','하는':'내는','할 수':'낼 수','해야':'내야','하지':'내지'}
    for old,new in endings.items():
        pattern=rf'(?<![가-힣])(?:(세금|돈|요금|공과금)을\s*)?납부{re.escape(old)}'
        def replace(m):
            replacement=(m[1]+'을 ' if m[1] else '돈을 ')+new
            edits.append({'from':m[0],'to':replacement,'rule':'payment_action_phrase'})
            return replacement
        text=re.sub(pattern,replace,text)
    def tax_amount(m):
        edits.append({'from':m[0],'to':'세금 금액','rule':'standalone_tax_amount'})
        return '세금 금액'
    text=re.sub(r'(?<![가-힣])세액(?=$|\s|[은는이가을를의에와과,.)])',tax_amount,text)
    return text,edits

def normalize_structure(draft):
    result=copy.deepcopy(draft)
    for item in result['items']:
        for clause in item['clauses']:
            if 'details' not in clause and 'relation' not in clause:continue
            details=clause.get('details');relation=clause.get('relation')
            if (not isinstance(details,list) or any(not isinstance(t,str) or not t.strip() for t in details)
                    or relation not in ('plain','all','any','sequence')
                    or (relation!='plain' and len(details)<2)):
                raise ValueError('Invalid reading structure')
            lead=clause.get('reading_structure',{}).get('lead',clause['text'])
            source=clause.get('unit_evidence','');edits=[]
            lead,changes=restore_source_year_notation(lead,source);edits.extend(changes)
            normalized=[]
            for text in details:
                text,changes=restore_source_year_notation(text,source);edits.extend(changes);normalized.append(text)
            details=normalized
            if edits:clause['source_notation_edits']=edits
            clause['reading_structure']={'lead':lead,'details':details,'relation':relation}
            # Every displayed fact, including list items, goes through fact checks.
            clause['text']='\n'.join([lead,*details])
    return result

# Unambiguous procedural expressions only. No legal-status names or thresholds.
PHRASES=(
 ('신청일에 주민등록 주소가','신청하는 날 주민등록에 적힌 주소가'),
 ('신청 완료 여부','신청이 끝났는지'),
 ('선정 포기를 신청할 수 있습니다','지원을 받지 않겠다고 신청할 수 있습니다'),
)

def simplify(text):
    output=text;changes=[]
    for old,new in PHRASES:
        # Don't modify literal interface labels, quotations, URL or named documents.
        if old in output and not any(mark in output for mark in ('[',']','「','」','http','"','“','”')):
            output=output.replace(old,new);changes.append({'from':old,'to':new})
    for old,new in [('할 수 있습니다.','할 수 있어요.'),('할 수 없습니다.','할 수 없어요.'),('해야 합니다.','해야 해요.'),('해야 합니다,','해야 해요,')]:
        if old in output and not any(mark in output for mark in ('「','」','"','“','”')):
            output=output.replace(old,new);changes.append({'from':old,'to':new})
    return output,changes

def reading_notes(text,source_ids,references,source_text=None):
    notes=[]
    # Illustrate numeric inclusion locally instead of a distant abstract definition.
    for match,kind,op in boundaries(text):
        if op=='이내':continue
        u=re.sub(r'\s+','',match['unit'])
        quantity=match['quantity'].strip()
        if u not in ('세','명','원','만원','개월','일','%'):continue
        n=quantity[:-len(match['unit'])].strip()
        term=f'{n}{u} {op}'
        particle='는' if u in ('세','%') else '은'
        meaning={'이상':f'이 숫자 조건에는 {n}{u}와 그보다 큰 수가 포함돼요.',
                 '이하':f'이 숫자 조건에는 {n}{u}와 그보다 작은 수가 포함돼요.',
                 '미만':f'{n}{u}보다 작은 수를 뜻해요. {n}{u}{particle} 포함하지 않아요.',
                 '초과':f'{n}{u}보다 큰 수를 뜻해요. {n}{u}{particle} 포함하지 않아요.'}[op]
        if u=='개월':
            meaning={'이상':f'{n}개월과 그보다 긴 기간을 말해요.',
                     '이하':f'{n}개월과 그보다 짧은 기간을 말해요.',
                     '미만':f'{n}개월이 되기 전까지예요. {n}개월은 포함하지 않아요.',
                     '초과':f'{n}개월을 넘어야 해요. {n}개월은 포함하지 않아요.'}[op]
        if u=='%':
            meaning={'이상':f'{n}%와 그보다 높은 비율을 말해요.',
                     '이하':f'{n}%와 그보다 낮은 비율을 말해요.',
                     '초과':f'{n}%보다 높은 비율이에요. {n}%는 포함하지 않아요.',
                     '미만':f'{n}%보다 낮은 비율이에요. {n}%는 포함하지 않아요.'}[op]
            # Don't turn an excluded group into instructions for the reader.
            if any(n['term']==term for n in notes):continue
        if u=='세':
            meaning={'이상':f'{n}세이거나 그보다 나이가 많다는 뜻이에요.',
                     '이하':f'{n}세이거나 그보다 나이가 적다는 뜻이에요.',
                     '미만':f'{n}세보다 나이가 적다는 뜻이에요. {n}세는 포함하지 않아요.',
                     '초과':f'{n}세보다 나이가 많다는 뜻이에요. {n}세는 포함하지 않아요.'}[op]
        # Explicitly a numeric explanation; does not mean the user meets all criteria.
        notes.append({'term':term,'explanation':meaning,'origin':'numeric_boundary_rule','sources':source_ids})
    for r in references:
        if r.get('term') in ('신청',):continue  # Do not explain a familiar word with harder words.
        if r.get('role') not in ('term_explanation_candidate','curated_term_help'):continue
        if not matches_term(text,r.get('aliases',[r['term']])):continue
        # Decide the sense from the cited original, not words the simplifier
        # may already have removed. Legacy callers still check output context.
        context=source_text if source_text is not None else text
        if not local_match(r,context):continue
        if source_text is not None and not matches_term(source_text,r.get('aliases',[r['term']])):continue
        if any(n['term']==r['term'] for n in notes):continue
        if r['term'] in ('이상','이하','미만','초과') and notes:continue
        if set(source_ids)&set(r.get('eligible_source_ids',[])):
            notes.append({'term':r['term'],'explanation':r['explanation'],'origin':'retrieved_glossary',
                          'reference_id':r['id'],'sources':source_ids,
                          'source_url':r.get('source_url'),'review_status':r.get('review_status')})
    return notes

def quality(text,notes,references=(),detected_terms=()):
    """Editorial warnings, not proof of comprehension or grounds to hide facts."""
    findings=sentence_findings(text)
    terms=set(('기초생활수급자','차상위계층','행정정보공동이용시스템','공동인증서','수급자','이월','부정 사용',
               '이의신청','제3자','대리인','심의','결재','소명','보완','불복','취하','각하','기각'))
    terms.update(r['term'] for r in references if r.get('role') in ('curated_term_help','term_explanation_candidate'))
    terms.update(detected_terms)
    terms.difference_update(r['term'] for r in references if r.get('role')=='keep_original_name')
    for term in sorted(terms):
        if matches_term(text,[term]) and not any(term in n['term'] for n in notes):
            findings.append({'code':'unexplained_term','term':term})
    return findings

def enrich(clause,references,source_text=None,*,allow_supplement=True):
    source_text=clause.get('unit_evidence') or source_text
    old=clause['text']
    # V3 sentences are actual model output. Do not cosmetically rewrite them.
    new,changes=(old,[]) if clause.get('reading_structure') else simplify(old)
    # Reject a language edit if it changes any checkable numeric fact.
    if check_facts(new,old,old):new,changes=old,[]
    clause['text']=new
    clause['reading_notes']=reading_notes(new,clause['sources'],references,source_text)
    if allow_supplement:
        attach_notes(clause,source_text)
        add_notes(clause,source_text,references,review_bridge.load())
        reading_aids(clause,source_text,references)
    clause['language_edits']=changes
    clause['readability_checks']=quality(new,clause['reading_notes'],references,clause.get('detected_difficult_terms',[]))
