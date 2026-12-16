"""Retrieve reviewed writing examples only when query and evidence share a distinctive phrase."""
from term_matching import matches_term
import hybrid_rank
from example_coverage import missing_action
import json
import re
import sqlite3
from functools import lru_cache
from pathlib import Path

DATA=Path(__file__).resolve().parents[2]/'outputs/notice-training/api-source-pairs'
DB=DATA/'quality-review'/'recheck-v3'/'serving.sqlite'
STOP=set('대한 대해 따라 따른 위한 하는 있는 경우 경우에는 정한 다음 관련 이를 또는 그리고 통해 대상 자료 사업 계획 이번 정부 법률 규정 조제 사항 내용 해당 하는지 실시 등을 있으며 밝혔다 예정이다 있다 한다 수 있는 따라야 정하는 해당하는 대해서 관한 위한 하나 이상 이하 미만 이내'.split())

def keywords(text):
    out=[]
    text=re.sub(r'(?:https?://|www\.)\S+',' ',text)
    for token in re.findall(r'[가-힣]{2,}|[A-Za-z]{2,}',text.lower()):
        word=re.sub(r'(.{2,}?)(?:으로부터|에서는|에서|으로|에게|까지|부터|에는|에도|의|은|는|을|를|이|가|과|와)$',r'\1',token)
        if len(word)>1 and word not in STOP:out.append(word)
    return out

@lru_cache(maxsize=2)
def _release(stamp, base):
    with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as db:
        row=db.execute('SELECT base_hash,review_hash FROM quality_release').fetchone()
    return row[1] if row and row[0]==base else ''

def signature():
    manifest=DATA/'manifest.json'
    if not DB.is_file() or not manifest.is_file():
        return ''
    try:
        base=json.loads(manifest.read_text())['database_sha256']
        return _release(DB.stat().st_mtime_ns,base)
    except (OSError,KeyError,ValueError,sqlite3.DatabaseError):
        return ''

# These expressions have ordinary meanings that conflict with the reviewed sense.
# Match the clause where the user actually uses the word, including nearby modifiers.
SENSES={
    '산재':(r'산업재해|산업안전|근로|노동|산재보험|사망|재해|예방',r'곳곳|곳에|전국에|전역에|지역에|흩어'),
    '안장':(r'고인|묘지|유족|장례|묘역|안치|현충원',r'자전거|승마|말안장'),
    '소요되는':(r'비용|경비|예산|수수료|대금',r'소요되는\s*(?:시간|기간|일수)'),
    '사전에':(r'준비|방지|예방|알리|확인|동의|검토|신청|제출|차단|등록|허가|점검|교육|승인|예약|통보|파악|협의|막|안내|규명|자문|설정|진단|개선|확보|걸러|제거|마련|합의|인출|발견|예측|평가|신고|제공|지급|알려',r'국어사전|영어사전|백과사전|사전에.{0,12}(?:실[린려]|나오|등재|나온|수록|표제어|풀이|뜻을|적힌|찾아)'),
    '동복':(r'겨울|교복|피복|지급|입는|의류',r'동복면|동복천|동복호|형제|자매'),
    '수주':(r'계약|발주|주문|사업비|공사|입찰|실적|업체|중소기업|프로젝트',r'수\s*주\s*(?:전|후|동안|가량|내에|이내|일간|간)'),
    '수령':(r'지급|급여|대금|서류|물건|우편|수당|지원금|택배|현금|증서|환급|카드|통장|연금',r'나무|수목|고목|수령\s*\d+\s*년'),
    '정관':(r'단체|법인|재단|조합|회사|협회|회원|임원|이사|변경|총회|신탁|신협|사업|조직|규정|규칙|개정|위원|회계|조항|학교',r'정관읍|정관면|정관\s*(?:수술|복원|절제)'),
    '감면':(r'금|세|이자|납부|비용|요금|부담|병원|진료|급여|보험|사용료|기술료|통행료|수수료|위약|채무|과태료|등록비|장학',r'형벌|형량|징역|처벌|형사책임|징계'),
}
def eligible_word(text,old):
    if re.fullmatch(r'\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?',old):
        date = re.escape(old.replace(' ', '')).replace(r'\.',r'\.\s*').removesuffix(r'\s*')
        return bool(re.search(r'(?<!\d)'+date+r'(?!\d)',text))
    if old not in SENSES:
        return matches_term(text,[old])
    yes,no=SENSES[old]
    return any(matches_term(s,[old]) and re.search(yes,s) and not re.search(no,s)
               for s in re.split(r'[;!?\n]|(?<=[다요])\.',text))

# Reusable glosses need evidence in the current clause, not the same building
# or agency name as a historical notice. Never transfer the address itself.
SUBMISSION_CONTEXT=r'서류|신청|원서|접수기간|우편|담당|민원|방문|행정복지센터|주민센터|시청|구청|사무소'
TRANSFER_CONTEXT={
    '접수처':SUBMISSION_CONTEXT,'제출처':SUBMISSION_CONTEXT,
    '서면접수처':SUBMISSION_CONTEXT,'자료 접수처':SUBMISSION_CONTEXT,
    '우편 접수':SUBMISSION_CONTEXT,'제출하는 곳':SUBMISSION_CONTEXT,
    '양돈농가':r'돼지|축산|축사|사육|농장|방역',
    '가명':r'이름|인물|성명|실명',
    '기재부':r'예산|장관|정부|재정|부처',
    '자치법규':r'시청|구청|지방자치|조례|지자체|규칙',
}
def clause_support(text,term):
    pattern=TRANSFER_CONTEXT.get(term)
    return bool(pattern and any(matches_term(c,[term]) and re.search(pattern,c)
        for c in re.split(r'[;!?\n]|(?<=[다요])\.',text)))

def compatible_phase(src,easy,text):
    # An explanation of the former rule can impose an obsolete qualification.
    prior=r'개정\s*전|변경\s*전|종전|기존에는|과거에는|했었습니다'
    revised=r'개정\s*(?:후|내용)|변경\s*후|앞으로는'
    if re.search(r'(?:개정|변경) 전 기준',easy):
        return bool(re.search(prior,text))
    if re.search(revised,src) and re.search(prior,text) and not re.search(revised,text):
        return False
    return True

@lru_cache(maxsize=512)
def _search(stamp,text,raw_vector=None):
    vector=None
    if raw_vector is not None:
        import numpy as np
        vector=np.frombuffer(raw_vector,dtype=np.float32)
    more,rerank=hybrid_rank.nearest(stamp,text,vector)
    words=keywords(text)
    if not words:return ()
    wordset=set(words)
    bigrams=set(zip(words,words[1:]))
    query=' OR '.join('"'+w+'"' for w in sorted(wordset)[:128])
    db=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)
    edits={}
    try:
        results=db.execute("""SELECT p.id,p.record_id,p.original,p.easy,p.indices,p.anchors,p.basis,q.spans FROM search
            JOIN pairs p ON p.id=search.rowid JOIN quality_offsets q ON q.pair_id=p.id WHERE search MATCH ? AND p.status='usable' ORDER BY rank LIMIT 18""",(query,)).fetchall()
        if more:
            fresh=[k for k in more if k not in {r[0] for r in results}]
            if fresh:
                marks=','.join('?' for _ in fresh)
                results.extend(db.execute(f"""SELECT p.id,p.record_id,p.original,p.easy,p.indices,p.anchors,p.basis,q.spans
                FROM pairs p JOIN quality_offsets q ON q.pair_id=p.id
                WHERE p.status='usable' AND p.id IN ({marks})""",fresh).fetchall())
        if results and db.execute("SELECT 1 FROM sqlite_master WHERE name='excerpt_edits'").fetchone():
            ids=[r[0] for r in results]
            marks=','.join('?' for _ in ids)
            for pid,old,new in db.execute(f'SELECT pair_id,original,easy FROM excerpt_edits WHERE pair_id IN ({marks}) ORDER BY pair_id,length(original) DESC, original',ids):
                edits.setdefault(pid,[]).append((old,new))
    finally:db.close()
    hits=[]
    for key,record,src,easy,indices,raw_anchors,basis,spans in results:
        phrase_only=basis in ('paragraph/source_span_edit','paragraph/checked_context_gloss','paragraph/catalog_context_gloss','remaining/controlled_edit')
        if not phrase_only and (missing_action(src,easy) or not compatible_phase(src,easy,text)):continue
        if len(src)+len(easy)>1400:continue
        evidence=keywords(src)
        shared=wordset.intersection(evidence)
        sequence=bigrams.intersection(zip(evidence,evidence[1:]))
        informative={w for w in shared if len(w)>=3}
        anchors=[a for a in json.loads(raw_anchors) if matches_term(text,[a])]
        selected=None
        if phrase_only:
            selected=next(((old,new) for old,new in edits.get(key,()) if eligible_word(text,old)),None)
            if not selected:continue
            anchors=[selected[0]]
        if not anchors:continue
        # Require supporting context outside the changed expression itself.
        supporting=informative.difference({w for a in anchors for w in keywords(a)})
        if not (selected and clause_support(text,selected[0])):
            if not supporting and not any(len(a.replace(' ',''))>=4 for a in anchors):continue
            if not sequence and not supporting:continue
        if any(a in ('사회','수기','공제','기탁','이상','이하','상기','감사','부상') for a in anchors) and not (sequence and supporting):continue
        priority=len(sequence)*3+len(informative)
        if rerank:
            relevance=rerank(key,src)
            priority=round(relevance+min(priority,15)*.28+8*int(''.join(src.split()) in ''.join(text.split())),5)
        if selected:src,easy=selected
        hits.append((priority,basis=='paragraph/direct_context_edit',key,record,src,easy,indices,phrase_only,spans))
    distinct={}
    for score,direct,key,record,src,easy,indices,phrase_only,spans in sorted(hits,key=lambda x:(-x[0],-x[1],x[2])):
        distinct.setdefault(''.join(src.split()),(score,key,record,src,easy,indices,phrase_only,spans))
    return tuple(list(distinct.values())[:2])

# Preserve equivalent dates across notations and retain units and comparison words.
CALENDAR=r'(?<!\d)(?P<year>\d{4})(?P<ys>\s*(?:년\s*|[./-]\s*))(?P<month>\d{1,2})(?P<ms>\s*(?:월\s*|[./-]\s*))(?P<day>\d{1,2})(?!\d)(?P<ds>일|\.)?'
EXAMPLE_VALUE=re.compile(r'(?P<url>(?:https?://|www\.)[^)\s]+|(?:[a-zA-Z0-9-]+\.)+(?:kr|com|org|net)(?![a-zA-Z])(?:/[^)\s]*)?)|'+CALENDAR+r'|(?P<num>\d+(?:,\d{3})*(?:\.\d+)?)')
def example_texts(source,easy):
    # Expand a dotted month/day range only if the explanation also names
    # those dates, so that decimal quantities retain their original meaning.
    def month_range(m):
        a,b,c,d=map(int,m.groups())
        if not (1<=a<=12 and 1<=c<=12 and 1<=b<=31 and 1<=d<=31):
            return m[0]
        if not re.search(rf'(?<!\d){a}월\s*{b}일.{{0,8}}?{c}월\s*{d}일',easy):
            return m[0]
        return f'{a}월 {b}일~{c}월 {d}일'
    source=re.sub(r'(?<![\d.])(\d{1,2})\.(\d{1,2})\s*[~～∼]\s*(\d{1,2})\.(\d{1,2})(?![\d.])',month_range,source)
    labels={}
    def label(kind,key):
        values=labels.setdefault(kind,{})
        if key not in values:
            values[key]=f'〈{kind} {len(values)+1}〉'
        return values[key]
    def mask(m):
        if m['year']:
            return ''.join(label(name,str(int(m[group])))+(m[sep] or '')
                           for name,group,sep in [('연도','year','ys'),('월','month','ms'),('일','day','ds')])
        if m['url']:
            return label('주소',m[0])
        # Only the generic one-person denominator is structural.
        if m['num']=='1' and (re.match(r'\s*(?:인|명)당',m.string[m.end():]) or
                              (re.match(r'\s*인의',m.string[m.end():]) and re.search(r'(?<!\d)1명당',easy))):
            return m[0]
        return label('수치',m['num'].replace(',',''))
    return EXAMPLE_VALUE.sub(mask,source),EXAMPLE_VALUE.sub(mask,easy)

STRUCTURES={
    'both_and_choice': (
        r'(?:또는|이거나)', r'(?:두 조건을 모두|두 가지 조건을 모두)',
        (r'또는|이거나',r'이면서|로서|로써|모두|동시에',r'신청|참여|자격|대상|해당'),
        '두 가지 요건을 모두 갖추며 한 요건 안에 선택지가 있는 경우',
        '두 조건을 따로 설명한다. 선택지가 있는 조건 안에서만 둘 중 하나로 풀어 쓴다.'),
    'limit_exception': (
        r'(?:이내|이하|한도)[\s\S]*제외',r'까지[\s\S]*(?:이용할 수 없|제외|포함하지)',
        (r'이내|이하|한도',r'제외|포함하지'),
        '합산 한도와 제외 항목이 함께 있는 경우','한도를 먼저 설명한다. 그 한도에 포함되는 항목과 제외되는 항목을 따로 알린다.'),
    'exception_duty': (
        r'다만[\s\S]*(?:라도|여도)[\s\S]*(?:하여야|해야)',r'다만[\s\S]*반드시',
        (r'다만',r'라도|여도',r'해야|하여야'),
        '예외처럼 보이는 대상에도 특정 조건에서 의무가 적용되는 경우',
        '다만, 해당 대상이어도 이 조건에 해당하면 그 행동을 반드시 해야 한다고 풀어 쓴다.'),
}

def structure_examples(units,ids):
    if not signature():return []
    result={}
    db=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        for k in ids:
            if k not in units:continue
            text=units[k]['text']
            for name,(_,_,patterns,shape,rewrite) in STRUCTURES.items():
                if not all(re.search(pattern,text) for pattern in patterns):continue
                row=db.execute('SELECT p.id,p.record_id,p.indices FROM structures s JOIN pairs p ON p.id=s.pair_id WHERE s.shape=? ORDER BY length(p.original),p.id LIMIT 1',(name,)).fetchone()
                if not row:continue
                item=result.setdefault(name,dict(id='reviewed-structure/'+name,role='style_only_not_document_facts',
                    original_example=shape,explanation=rewrite,source_record=row[1],source_sentence_indices=json.loads(row[2]),
                    scope='검수 예문에서 추출한 설명 방식. 조건의 실제 순서, 대상과 내용은 현재 원문만 따른다.',
                    do_not_copy_dates_amounts_or_eligibility=True,eligible_source_ids=[]))
                ref=units[k]['source']
                if ref not in item['eligible_source_ids']:item['eligible_source_ids'].append(ref)
    finally:db.close()
    return list(result.values())

def select_units(units,ids):
    stamp=signature()
    if not stamp:return []
    ranked={}
    vectors=hybrid_rank.batch_vectors(stamp,[units[k]['text'] for k in ids if k in units])
    for k in ids:
        if k not in units:continue
        for score,key,record,src,easy,indices,phrase_only,spans in _search(stamp,units[k]['text'],vectors[units[k]['text']].tobytes() if units[k]['text'] in vectors else None):
            src,easy=example_texts(src,easy)
            identifier='reviewed-api-'+str(key)
            if phrase_only:identifier+='-wording-'+src
            item=ranked.setdefault(identifier,dict(id=identifier,reference_kind='wording' if phrase_only else 'sentence',role='style_only_not_document_facts',
                original_example=src,explanation=easy,source_record=record,source_sentence_indices=json.loads(indices),source_character_spans=json.loads(spans),
                scope='현재 문맥에 맞을 때 이 표현만 풀어 쓴다.' if phrase_only else '과거 문서의 표현 예문. 현재 문서의 대상, 날짜, 금액, 예외는 현재 원문에서만 확인한다.',
                do_not_copy_dates_amounts_or_eligibility=True,eligible_source_ids=[],score=score))
            ref=units[k]['source']
            if ref not in item['eligible_source_ids']:item['eligible_source_ids'].append(ref)
            item['score']=max(item['score'],score)
    return sorted(ranked.values(),key=lambda item:(-item['score'],item['id']))[:2]


@lru_cache(maxsize=2)
def _wording_spans(stamp):
    if not stamp:
        return ()
    with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as db:
        table=db.execute("SELECT 1 FROM sqlite_master WHERE name='wording_spans'").fetchone()
        if not table:
            return ()
        return tuple(db.execute("SELECT term,easy,record_id,indices FROM wording_spans ORDER BY length(term) DESC,attestations DESC,easy"))


def wording_spans(units, ids):
    result=[]
    seen=set()
    for term,easy,record,indices in _wording_spans(signature()):
        if term in seen:
            continue
        eligible=list(dict.fromkeys(units[k]['source'] for k in ids if k in units and matches_term(units[k]['text'],[term])))
        if eligible:
            result.append(dict(id='reviewed-wording/'+term,role='style_only_not_document_facts',
                original_example=term,explanation=easy,source_record=record,source_sentence_indices=json.loads(indices),
                scope='원문과 쉬운 설명에서 확인한 표현 예시. 현재 문장의 뜻에 맞을 때만 쓴다.',
                do_not_copy_dates_amounts_or_eligibility=True,eligible_source_ids=eligible))
            seen.add(term)
            if len(result)==3:
                break
    return result
