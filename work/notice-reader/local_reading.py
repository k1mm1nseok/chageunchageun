"""Current-document templates only. No borrowed amounts, dates or eligibility."""
import re
from functools import lru_cache
from notice_wording import load, signature, matches, SPACE
from fact_checks import check_facts
from term_matching import sense_allowed, matches_term

# Use only records with this specific reviewed grammatical role. A general
# glossary explanation cannot be inserted as a verb or a complete clause.
_NUM=r'(?:\d{1,3}(?:,\d{3})+|\d+)'
_MONEY=_NUM+r'\s*(?:만\s*)?원'
_DAY=r'(?:(?:\d{4}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일|(?:\d{4}\s*[.]\s*)?\d{1,2}\s*[.]\s*\d{1,2}\.?)'
_WHEN=_DAY+r'(?:\s*\([월화수목금토일]\))?(?:\s*(?:\d{1,2}시(?:\s*\d{1,2}분)?|\d{1,2}:\d{2}))?'
_FIELDS={
    '납부기한':('time',_WHEN,'돈은 {}까지 내야 해요.'),
    '제출기한':('time',_WHEN,'{}까지 제출해야 해요.'),
    '신청기한':('time',_WHEN,'{}까지 신청해야 해요.'),
    '신청기간':('time',_WHEN+r'\s*[~～∼〜]\s*'+_WHEN,'신청할 수 있는 기간은 {}예요.'),
    '접수기간':('time',_WHEN+r'\s*[~～∼〜]\s*'+_WHEN,'접수를 받는 기간은 {}예요.'),
    '본인부담금':('amount',_MONEY,'본인이 내는 돈은 {}이에요.'),
    '체납액':('amount',_MONEY,'낼 기한이 지났는데 아직 내지 않은 돈은 {}이에요.'),
    '모집인원':('amount',_NUM+r'\s*명','{}을 모집해요.'),
    '문의전화':('information',r'(?:0\d{1,2}-\d{3,4}|1\d{3})-\d{4}','문의 전화번호는 {}입니다.'),
}
# Additional label templates are fixed code; glosses come from the signed local pack.
_FIELD=re.compile(r'^[○●■□▪◆◇*\-]?\s*([가-힣 ]{2,14})\s*[:：]\s*(.+)$')
_TERMS=set('체납액 체납자 납세자 재산세 본인부담금 연체료 증빙서류 첨부서류 관할구역 신청자격 유효기간 발급기관 접수처 가산점 가점 분납 환급 환수 제출기한 납부기한'.split())
@lru_cache(maxsize=2)
def cards(version):
    return {c['term']:c for c in load(version)}

def prepared(unit):
    """Strictly one complete independent field. No rows, qualifiers or footnotes."""
    if unit.get('kind','text')!='text' or unit.get('parent_id') or unit.get('source_quality') or unit.get('table_cells'):return
    text=unit['text'].strip()
    # A label can wrap onto the next line; do not merge source units.
    m=_FIELD.fullmatch(text)
    if not m:
        if '\n' in text:return
        return prepared_action(text) or simple_sentence(text) or labelled_count(text)
    term=SPACE.sub('',m[1]);value=m[2]
    if term not in _FIELDS:return labelled_count(text)
    role,pattern,template=_FIELDS[term]
    if not re.fullmatch(pattern,value):return
    if term=='문의전화' and re.search(r'0000|000-',value):return
    if role=='time':
        # Render the literal date, preserving weekday, time and range ends.
        if '기간' in term:
            start,end=re.split(r'\s*[~～∼〜]\s*',value)
            claim=('신청은 ' if term=='신청기간' else '접수는 ')+start+'부터 '+end+'까지예요.'
        else:claim=template.format(value)
    else:claim=template.format(value)
    if check_facts(claim,text,text) or re.findall(r'\d+',claim)!=re.findall(r'\d+',text):return
    c=cards(signature()).get(term)
    if c and not next(matches(c,text),None):return
    return dict(claim=claim,role=role,source_term=term,origin='notice-v11/'+c['key'] if c else 'field-template')

def options(units,assigned):
    return {k:x for k in assigned if (x:=prepared(units[k]))}

def attach_notes(clause,source):
    """Definitions only beside an unresolved literal term, never replace a claim."""
    if not source or clause.get('state')=='needs_review' or len(clause['reading_notes'])>=3 or clause.get('missing_explanation') or clause.get('review_failure'):return
    text=clause['text'];notes=clause['reading_notes']
    seen={SPACE.sub('',n['term']) for n in notes}
    for t,c in cards(signature()).items():
        if t not in _TERMS or t in seen or t[0] not in text:continue
        if not matches_term(text,[t]) or not sense_allowed(t,source) or not next(matches(c,source),None):continue
        if c['text'] in text or re.search(re.escape(t)+r'\s*(?:즉|[,(:（]|이?란)',text):continue
        notes.append(dict(term=t,explanation=c['text'],origin='retrieved_glossary',
                          reference_id='notice-v11/'+c['key'],sources=clause['sources']))
        seen.add(t)
        if len(notes)>=3:break

# Whole-sentence grammars. The action, object, modality and absolute deadline
# must fit. Any extra clause, relative qualifier or quoted label goes to Luna.
_ACTION=re.compile(r'^[○●■□▪◆◇*\-]?\s*(?P<what>신청서|제출서류|증빙\s*서류|첨부\s*서류|구비\s*서류|동의서|신분증\s*사본|신청\s*서류|보고서|서류|자료)를\s+'
                   r'(?:(?P<when>'+_WHEN+r'까지|기한 내에?)\s+)?제출(?:해야|하여야)\s*(?:합니다|해요|한다)\.?$')
def prepared_action(text):
    m=_ACTION.fullmatch(text)
    if not m:return
    action=cards(signature()).get('제출해야')
    normalized=text.replace('제출하여야','제출해야')
    if not action or action['text']!='내야' or not next(matches(action,normalized),None):return
    what=m['what']
    when=m['when'] or ''
    if when in ('기한 내','기한 내에'):when='기한 안에'
    claim=' '.join(s for s in (what+'를',when,action['text'],'해요.') if s)
    if check_facts(claim,text,text):return
    return dict(claim=claim,role='action',modality='required',source_term=action['term'],origin='notice-v11/'+action['key'])

# Keep every literal value and grammatical ending. A clause must be short,
# already in reader-facing language and match at least one approved phrase.
_PLAIN={'거주하는','선정된','희망하는','사전에','즉시','반드시','유관기관','향후','납부한','납부할','지급받을','제출해야'}
_COMPLEX=re.compile(r'다만|경우|제외|이외|예외|또는|거나|아니|않|아닌|없|불가|한정|한하|한해|대신|포함|각각|중\s*하나|이상|이하|미만|초과|[「」“”‘’"\[\]()/:·,~<>@]|(?:라면|하면|이면|하고|이며|하며|지만)\s')
def simple_sentence(text):
    text=re.sub(r'^[○●■□▪◆◇*]\s*','',text)
    if len(text)>58 or _COMPLEX.search(text) or '.' in text[:-1]:return
    if not re.search(r'(?:하세요|해야 합니다|해야 해요|할 수 있습니다|할 수 있어요)\.?$',text):return
    claim=text;used=[]
    for term,c in cards(signature()).items():
        if term not in _PLAIN or not next(matches(c,text),None):continue
        # Use only the complete, attested expression, never a substring or
        # the instructional glosses associated with relation words.
        if not re.fullmatch(r'[가-힣 ]{1,12}',c['text']):continue
        changed=re.sub(r'(?<!\w)'+re.escape(term)+r'(?!\w)',c['text'],claim)
        if changed!=claim:
            used.append(c);claim=changed
    if not used:return
    mode='permitted' if '할 수' in text else 'required' if '해야' in text else 'statement'
    if '반드시' in text and mode!='required':return
    claim=claim.replace('해야 합니다','해야 해요').replace('할 수 있습니다','할 수 있어요')
    if check_facts(claim,text,text):return
    return dict(claim=claim,role='action',modality=mode,source_term=[c['term'] for c in used],
                origin=['notice-v11/'+c['key'] for c in used])


def labelled_count(text):
    m=re.fullmatch(r'[-*○●▪]\s*([가-힣 ]{1,20}\([가-힣 ]{1,12}\))\s*[:：]\s*('+_NUM+r'\s*명)',text)
    if not m or re.search(r'예외|제외|이상|이하|한해|별도|우선|가점|미만|최대|최소|초과|예정|경우|한함|미정|중복|내외|각각|포함|추가',text):return
    claim=m[1]+' 인원은 '+m[2]+'이에요.'
    if not check_facts(claim,text,text):
        return dict(claim=claim,role='amount',source_term=m[1],origin='label-count')


def field_document(units,local,passages):
    """A flat list of unique, complete fields needs no model or relationship guess."""
    if not local or set(units)!=set(local) or len({p['page'] for p in passages.values()})!=1:return
    if any(p.get('incomplete_extraction') or p.get('extraction_warnings') or p.get('ocr')
           or p.get('unreadable_page') or p.get('table_context') or p.get('layout_cells')
           or p.get('coordinate_reading_lines') for p in passages.values()):return
    if any(v['role']=='action' or v['origin']=='label-count' for v in local.values()):return
    labels=[v['source_term'] for v in local.values()]
    if len(set(labels))!=len(labels):return
    if any(u.get('coordinate_reading_lines') for u in units.values()):return
    from general_reader import compile_result
    rows=[dict(ids=[key],context=[],heading=v['source_term'],scope='',body=v['claim'],
               details=[],relation='plain',kind='안내',wording=[]) for key,v in local.items()]
    result=compile_result('문서에 적힌 안내',rows,units,passages)
    if result.get('unit_issues') or not result['items']:return
    if any(c.get('missing_explanation') or c['text']!=local[c['fact_ids'][0]]['claim']
           for item in result['items'] for c in item['clauses']):return
    result.update(meaning_plan=dict(local_candidates=len(local),local_uses=len(local),
        source_accounting_complete=True,relations_rendered_by_code=True,meaning_verified=False),
        generation_plan=dict(parts=0,failed_parts=[],normal_stages=0,repair_calls=0,automatic_retries=0,whole_document_rewrite=False),
        semantic_review=dict(status='local_template',human_verified=False,method='exact_single_page_fields'))
    return result
