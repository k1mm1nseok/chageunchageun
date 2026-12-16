"""Wording supplement from locally reviewed API data. Values only come from the uploaded passage."""
import hashlib
import json
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path
from term_matching import matches_term, local_match, sense_allowed
from verified_examples import signature

REVIEW = Path(__file__).resolve().parents[2]/'outputs/publicdoc-data/supervision-v4/offline-review-v2'

def norm(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC',text))

RULES={
 'API-b39ed9ec253327b18d':('인공지능|디지털|학습 모델|데이터|알고리즘|딥러닝|머신러닝|생성형|챗봇|로봇|AI\\s*기술','조류인플루엔자|가금류|살처분|철새|고병원성'),
 'API-e8ca4ad750bc1c48a8':('지식\\s*재산|지적\\s*재산|저작권|특허|콘텐츠','주소|인터넷 프로토콜|서버|아이피 추적'),
 'API-085e9ebcef56f91ae6':('전선|통신선|전주|지지물|가공선','휴가|복무|주택|입주|빈집'),
 'API-06c630947cb66c8e80':('공사|시공|공기 단축|공기 연장','공기질|공기 오염|공기 청정|미세먼지|환기|호흡'),
 'API-769bd905b527277c5a':('우편|우체국|등기|발송','어린이|대인|아동|입장료'),
 'API-67b24405ce4ddf0bdd':('부상(?:하|했|했습|하는|한다|한|하고|할)|강자로|중심지로','수상|시상|부상을 입|사고|상해|다친|상금|공모'),
}
CUES=re.compile(r'AI|에이아이|IP|아이피|공가|공기|소인|부상',re.I)
def filter_existing(refs,text):
    keep=[];held=[]
    for r in refs:
        rule=RULES.get(r['id'])
        tech_use=r['id']=='API-b39ed9ec253327b18d' and re.search(r'AI\s*기술(?:로|을|이|은|의|에)',text) and not re.search('고병원성|살처분|조류인플루엔자',text)
        if rule and not tech_use and (not re.search(rule[0],text,re.I) or re.search(rule[1],text,re.I)):held.append(r)
        else: keep.append(r)
    return keep,held

NUMBER=r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
UNIT=r'개월|시간|억\s*원|만\s*원|원|일|년|세|명|회|%'
BOUND=re.compile(r'(?<![\d,.+~～∼–−\-])(?P<quantity>(?:만\s*)?'+NUMBER+r'\s*(?P<unit>'+UNIT+r'))\s*(?P<op>이상|이하|미만|초과|이내)')
CLASS={'세':'age','개월':'time','시간':'time','일':'time','년':'time','명':'people','회':'count','%':'percent','원':'money','억원':'money','만원':'money'}
def parse(text):
    for m in BOUND.finditer(text):
        before=text[:m.start()]
        # No partial signed values, compound amounts, ranges or alternate units.
        if re.search(r'(?:\d\s*(?:억|만|천|백|조|[~～∼–-])|[+−-]|[\d,]\s*,)\s*$',before):continue
        if re.match(r'(?:한?\s*(?:징후|현상|상태)|\s*(?:유무|여부를\s*진단))',text[m.end():]):continue
        # '세 이상' is a bound even when it is followed by an exclusion.
        unit=norm(m['unit']); op=m['op']
        yield m,CLASS[unit],op

def term_help(text,support):
    items=[]
    for m,kind,op in parse(text):
        if (kind,op) not in support:continue
        q=m['quantity'].strip()
        if op=='이상': s='적어도 '+q
        elif op=='이하':s='최대 '+q
        elif op=='이내':s=q+'을 넘지 않음' if kind=='time' and norm(m['unit']) in ('일','개월','년','시간') else '최대 '+q
        elif op=='미만':s=q+'보다 적음 ('+q+' 제외)'
        else:s=q+'보다 많음 ('+q+' 제외)'
        if kind=='age' and op=='미만':s=q+'가 되기 전'
        items.append(dict(original=m.group(),easy=s,operator=op,quantity=q,unit=m['unit'],span=m.span(),
                          scope='표시된 수치 표현만 풀이',example_id=support[(kind,op)][0]['id']))
    return items

PART=re.compile(r'[\n。!?]|(?<=[다요])\.')
BLOCKS={
 '공제':'공제회|공제조합',
 '공기':'환기|미세먼지|공기질|공기 오염|대기질',
 '수기':'손으로|손글씨|수기로|자필|수기 작성|직접 기입|수기 입력',
 '서면':'부산|서면역|서면동',
 '수주':'수 주|수주 전|수주 후|수주 동안',
}
def additions(cards,text):
    found=[]
    for part in PART.split(text):
        compact=norm(part)
        for c in cards:
            w=c['term']
            if norm(w) not in compact or not matches_term(part,[w]):continue
            if not re.search(c['context_regex'],part):continue
            if w=='AI' and not re.search(r'조류\s*인플루엔자|고병원성\s*AI|AI(?:가|의|에 대한)?\s*(?:발생|바이러스|확진|종식|방역|검사)|AI\s*감염',part):
                continue
            if any(re.search(p,part) for p in (c.get('exclude_regex'),BLOCKS.get(w)) if p):continue
            if c not in found:found.append(c)
    counts=Counter(c['term'] for c in found)
    return [c for c in found if counts[c['term']]==1]


@lru_cache(maxsize=1)
def library():
    files=[REVIEW/'rag-supplement.jsonl',REVIEW/'numeric-wording.jsonl']
    if not all(p.is_file() for p in files):
        return [],{},''
    cards,patterns=([json.loads(l) for l in p.read_text().splitlines()] for p in files)
    support={(r['kind'],r['operator']):r['sources'] for r in patterns}
    digest=hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()
    return cards,support,digest


@lru_cache(maxsize=512)
def candidate_ids(text):
    return frozenset(card['id'] for card in additions(library()[0],text))

def allowed_for_unit(ref,text):
    if ref.get('reviewed_context_required'):
        return ref['id'] in candidate_ids(text)
    return bool(filter_existing([ref],text)[0])

def supplement(passages,rag):
    cards,support,digest=library()
    refs={}; kept_ids={}
    for r in rag['references']:
        valid=[ref for ref in r.get('eligible_source_ids',[]) if filter_existing([r],passages[ref]['text'])[0] and local_match(r,passages[ref]['text'])]
        if valid:
            refs[r['id']]={**r,'eligible_source_ids':valid}
            for ref in valid:
                kept_ids.setdefault(ref,set()).update(norm(t) for t in r.get('aliases',[r['term']]))
    for ref,block in passages.items():
        text=block['text']
        new=[(c['id'],c['term'],c['meaning']) for c in additions(cards,text)]
        for item in term_help(text,support):
            phrase=item['original']
            key=hashlib.sha256(phrase.encode()).hexdigest()[:20]
            new.append(('api-range/'+key,phrase,item['easy']))
        for key,term,meaning in new:
            if norm(term) in kept_ids.get(ref,set()) or not sense_allowed(term,text):continue
            record=refs.setdefault(key,dict(id=key,role='term_explanation_candidate',term=term,
                aliases=[term],explanation=meaning,eligible_source_ids=[],
                scope='현재 원문에서 이 표현의 뜻만 설명',reviewed_context_required=not key.startswith('api-range/'),automatic_substitution=False))
            if ref not in record['eligible_source_ids']:record['eligible_source_ids'].append(ref)
    return {**rag,'references':list(refs.values()),'metadata':{**rag.get('metadata',{}),
            'api_example_database':signature(),'api_wording_supplement':digest}}

def number_examples(units,ids):
    """Use an actual API wording pair with the same unit and boundary. Preserve age convention."""
    support=library()[1]
    out={}
    for k in ids:
        if k not in units:continue
        for m,kind,op in parse(units[k]['text']):
            for r in support.get((kind,op),[]):
                original=list(parse(r['term']))
                if len(original)!=1:continue
                old=original[0][0]
                if norm(old['unit'])!=norm(m['unit']):continue
                if old['quantity'].startswith('만')!=m['quantity'].startswith('만'):continue
                value=re.compile(r'\s*'.join(re.escape(x) for x in norm(old['quantity'])))
                slot='〈원문의 수치와 단위〉'
                src=value.sub(slot,r['term'])
                easy=value.sub(slot,r['api_meaning'])
                if slot not in easy or re.search(r'\d',easy):continue
                key='reviewed-range-example/'+r['id']+'/'+kind+'/'+op
                item=out.setdefault(key,dict(id=key,role='style_only_not_document_facts',
                    original_example=src,explanation=easy,source_record=r['id'],
                    scope='표시된 수치 표현만 설명한 실제 예문. 기준일, 다른 조건, 예외는 현재 원문에 따른다.',
                    do_not_copy_dates_amounts_or_eligibility=True,eligible_source_ids=[]))
                ref=units[k]['source']
                if ref not in item['eligible_source_ids']:item['eligible_source_ids'].append(ref)
                break
    return list(out.values())[:2]
