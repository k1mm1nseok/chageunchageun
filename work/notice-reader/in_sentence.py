"""A short relative clause, selected locally from reviewed terms.

The reader should not have to look up a word elsewhere. Preserve the
visible term, all of its particles and its original clause. An entry is
only eligible when the document's sentence and the cited source support
the same sense. Already clear explanations receive no annotation.
"""
from pathlib import Path
from functools import lru_cache
import re
import action_phrases as ap
import reader_language as lang
from expression_bank import PROTECTED
from plain_review import preserves

FILE=Path(__file__).with_suffix('.tsv')
@lru_cache(maxsize=1)
def bank():
    db={}
    for row in FILE.read_text().splitlines():
        if not row or row.startswith('#'):continue
        k,yes,no,modifier=row.split('\t')
        if (k not in lang.EASY or k not in ap.bank()or k in db or not re.fullmatch('[가-힣 ]{5,31}',modifier)
            or not lang.explained(k,modifier+' '+k) or k in ap.compact(modifier)):
            raise ValueError('unreviewed cue '+k)
        db[k]=(re.compile(yes),re.compile(no),modifier,re.compile(r'(?<!\S)'+r'\s*'.join(map(re.escape,k))+_SUFF))
    return db

_CONTEXT=re.compile('다운로드|사이트에서 검색|서류명|문서명|기입란|입력란|버튼|선택(란|지)|세부항목|이름은|메뉴|클릭|라고 적|앞에 |체크|서식명|경로|누르|출력 예시|파일명|파일 이름|단추|입력하|과목명|→|https?://|예를 들|답변|담당 부서|라는 뜻|이라는 말|창구명|날인란')
_SUFF=r'(?=(?:(?:에게|에게서|에서|으로|로|부터|과|와|가|이|은|는|의|을|를|도|만|이다|이에요|예요|에|중|에게는|에서는|이나|나|에는)(?:만|도|는|은)?)?(?:[ .,!?·\n]|$))'
_OPEN=re.compile('(?:[가-힣]{2,12}(?:의|받은|한|된|하는|청구한|쓰는|있는|가진|자격을|따른|해당|확인하는|얻은|나온|받는|받을|위한|이란|이런|없는|드는|원하는|갖춘|내는|남은|같은|보는|준비한|쓰신|하는|예정인|적힌|정한|찾는|하신|을|를|이거나|이자)|공동|주된|최초|기존|직접|주거용|한|원본|개별|기초|발급|거주|제출|소득|유료|공인|자동|소득세|세금|해당|보험|정부|전세|보건|계약|주택|개인정보|보험금|납부|계약상|신청|종전|상환|보험회사|다른|보호|지원|법정|보호대상|공공|지역|장애인|장기|세금|모든|정식|민간|지정|일반|기타|별도|법인|경우의|일부|따로|에는|에만|미리|변경된|신규|단기|한도|특별)$')
def matches(s,k,rx):
    seen=list(rx.finditer(s))
    if len(seen)!=1:return
    m=seen[0]
    if any(m.start()<x.end()and x.start()<m.end()for x in PROTECTED.finditer(s)):return
    before=s[:m.start()].rstrip()
    if before and _OPEN.search(before):return
    if (before and before[-1]not in '.?!' and not re.search(
        r'(?:(?:다만|또는|및|만약|먼저|그리고|이때|또한|이후|대신|함께|혹은|뒤|후|때)|[가-힣]+(?:으면|면|에는|으로|해서|이라면|거나|에서|이거나|경우|때에|은|는|이나|이나마|한테|에게|도|와|과|나|에선))$',before)):return
    if re.search(r'(?:갚은|받은|알린|올린|발급한|예정인|따른|확인한|등|명의|신청한|전체|정해진|갚아야 하는|하는|아닌|신청서를 낸|미리 낸)$',before):return
    if re.match(r'\s*[(（]|\s+(?:접수일|기준|대상|방식|세대|접수|신청|단계|대상자|일정|자격|청약|가점|자격|특약|진행|계약|접수기간|선정|비율|날짜|주택|해당|금액|선발|신청자|작성|기간|의무)|(?:\s+)(?:신청서|가입서|고지서|동의서|계약서|확인서|증명서|명단|사본|주체|인적|서명|접수처|란|항목|조건|표시|칸|메뉴|안내문|정보|증명원|등록번호|확인|선택|하기|제외|파일|등록란|보증금|발급|번호)',s[m.end():]):return
    if len(s)<13 or len(re.split('[.!?]',before)[-1])>68:return
    return m.start()
def proposal(text,source,skip=()):
    if not 13<=len(text)<=375 or not source or len(source)>2800 or _CONTEXT.search(text):return
    if re.search(r'(?<!\s)\s*[:：]|[★□=]|(\w+[-~]?\d+){3}',text):return
    raw,val=ap.compact(source),ap.compact(text)
    metadata=bank()
    keys=[k for k in metadata if k in val and k in raw and k not in skip and not lang.explained(k,text)]
    if not keys:return
    if re.search('임차인|임대인',text)and re.search('임대인.{0,8}임차인|임차인.{0,8}임대인',text):return
    allowed={ap.compact(t)for t,v in ap.scan(source)}
    candidates=[]
    for k in keys:
        if k not in allowed or any(k!=v and k in v and v in raw for v in allowed):continue
        yes,no,h,regex=metadata[k]
        if no.search(val+raw)or not yes.search(raw)or not ap.applicable(k,source):continue
        idx=matches(text,k,regex)
        if idx is None:continue
        if k in ('임차인','임대인') and not re.search('아파트|전세|월세|주택|주거|거주지|세입자',val+raw):continue
        if any(len(w)>=3 and w in val for w in h.split()):continue
        proposed=text[:idx]+h+' '+text[idx:]
        if len(proposed)>max(46,len(text)*1.65)or not lang.keeps_names(text,proposed)or not preserves(text,proposed):continue
        if not lang.same_digits(proposed,text,source):continue
        if len(ap.harder(proposed))>=len(ap.harder(text)):continue
        candidates.append((idx,k,proposed))
    if candidates:
        _,k,new=min(candidates)
        return k,new

def displayed(rows,keys,units,core):
    """After repair and reconciliation; each gloss at most once per guide.
    No table rendering, name, source span, or coverage warning is altered."""
    positions={k:i for i,k in enumerate(keys,1)}
    used=set();notes=[]
    for j,row in enumerate(rows):
        spans=row.get('spans',[])
        if not spans or any(s['id']not in positions or any(units[s['id']].get(f)for f in ('ocr','unresolved_columns','source_quality','diagram_context'))for s in spans):continue
        text=row['text']
        packed=ap.compact(text)
        for k in bank():
            if k in packed and lang.explained(k,text):used.add(k)
        if row.keys() & {'fields','amount_rows','source_note','schedule_rows','table_rows','clock_rows','calendar','time_bands','value_groups','timetable'}:continue
        src='\n'.join(sp['quote'] for sp in spans)
        candidate=proposal(text,src,used)
        if not candidate:continue
        k,new=candidate
        data=dict(role=row['role'],t=new,support=[dict(i=positions[s['id']],q=s['quote'])for s in spans])
        revised,issues=core.inspect(data,keys,units)
        def identity(x):return [(s['id'],s['quote'],s['page'],s['ref'])for s in x]
        if not revised or issues or revised['text']!=new or identity(spans)!=identity(revised['spans']):continue
        notes.append(dict(index=j,term=k,before=text,after=new))
        row['text']=new;used.add(k)
    return notes
