"""Local expression retrieval. The only strings exported are editorial fragments
and conditional reading tips. No example text, document IDs or numbers go to Luna.
"""
import hashlib
import json
import logging
import math
import os
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from expression_bank import compact, unquoted
from term_matching import lexical_text

INDEX=Path(__file__).resolve().parents[2]/'outputs/easy-pair-rag/index.json'
EXPECTED='9b18b7485166b5359d9c00a0d5bb85bf5622ceb6a6e2e5a25178b692b1007f35'
# A shared topic does not imply shared facts. Require an explicit local cue.
# The same editorial question applies to both sides of a contrast pair.
GUIDES={
 '우선순위':('우선(?!지원대상기업)|선착순|가산점|선순위','먼저 뽑는 기준과 신청에 꼭 필요한 조건을 나눈다.'),
 '신청기한':('신청|접수|예산소진','신청을 시작하거나 마치는 기준이 되는 날을 함께 쓴다.'),
 '자격결합':('주민등록|거주|이상|이하|미만|초과|등록된|재직','조건이 여러 개면 누구에게 어떤 조건이 함께 필요한지 쓴다.'),
 '지원시점':('지급|지원|발생이자','어느 기간의 비용인지와 언제 받는지를 구별한다.'),
 '마감상태':('소진|조기마감|조기종료','이미 끝난 일과 조건에 따라 끝나는 일을 구별한다.'),
 '가능성':('예정|수있|변동|계획|추후','예정이거나 바뀔 수 있는 일을 확정해서 말하지 않는다.'),
 '예외':('제외|예외|다만|단,|중복|불가','먼저 기본 조건을 쓰고 바로 뒤에 누가 무엇에서 빠지는지 쓴다.'),
 '공식서류':('서류|신분증|등본|초본|증명서|신청서|사본|확인서','서류 이름을 그대로 쓰고 누가 언제 내야 하는지 붙인다.'),
 '대리신청':('대리인|대리신청|위임장','누구나 내는 서류와 대신 신청할 때 더 필요한 서류를 나눈다.'),
 '기간구분':('익월|익익월|전월|당월|말일','어느 달을 기준으로 앞뒤 달을 세는지 쓴다.'),
 '선정절차':('검토|결정|선정|심사|승인|통보','무엇을 확인하는 단계인지와 결정이 났는지를 구별한다.'),
 '기준일':('기준|현재|일부터|일까지|일로부터|기간','하루만 조건을 보는지 계속 유지해야 하는지 구분한다.'),
 '금액한도':('최대|한도|이내|정액','한 번에 받는 돈과 전체 한도를 구별하고 기간과 단위를 붙인다.'),
 '신청장소':('방문|소재지|주소지|관할|접수처','어느 주소를 기준으로 어디에 가는지 쓴다. 가까운 곳으로 바꾸지 않는다.'),
 '면제와유예':('유예|면제','내지 않아도 되는 돈과 나중에 내는 돈을 나눈다.'),
 '기준금액':('%|퍼센트|초과분','전체 금액과 기준을 넘은 금액 중 어디에 비율을 곱하는지 쓴다.'),
 '지원범위':('대상|조례|가입|주소를|지원','지원을 받는 사람과 지원하는 기관을 구별한다.'),
 '신청절차':('신청|발송|가입','원문에 순서가 있을 때만 먼저 할 일을 앞에 쓴다.'),
 '결정단계':('검토중|결정했|결정하','검토 중인지 이미 정했는지 문장 끝에서 드러낸다.'),
 '면제여부':('의견|제안','면제에 관한 의견은 찬반을 살리고 결정처럼 쓰지 않는다.'),
 '자격과우선순위':('우선선발|우선선정','신청할 수 있는 사람을 먼저 쓰고 그중 먼저 뽑는 사람을 밝힌다.'),
 '시간관계':('^(?=.*신청)(?=.*이용).*(?:부터|까지)','신청하는 날과 이용하는 날을 나누고 시작과 끝을 표시한다.'),
 '기간과시점':('공고일|마감일현재|상태를유지','기준일에만 맞으면 되는지 그 뒤까지 계속 유지해야 하는지 구분한다.'),
 '동의범위':('재제출|기존동의','누가 어떤 경우에 다시 내야 하거나 내지 않아도 되는지 쓴다.'),
 '서류구분':('^(?=.*(?:등본|초본|증명서))(?=.*(?:각|또는|모두))','각각 내는 서류와 하나를 골라 내는 서류를 구분한다.'),
 '주소기준':('주소지관할|대신접수','대신 내는 사람과 접수처를 정하는 주소의 주인을 구분한다.'),
 '반납의무':('연장신청|연장승인|반납','연장을 신청한 것과 허락받은 것을 구별해 반납 조건을 쓴다.'),
 '관계와순서':('결제|발급가능','무엇을 언제까지 마쳐야 다음 일을 할 수 있는지 쓴다.'),
 '감면대상':('별도부과|면제하되','비용마다 따로 내야 하는지 면제되는지 붙인다.'),
 '경계값':('미만|이하','미만은 기준값을 빼고 이하는 기준값을 포함한다.'),
 '연장가능성':('연장','자동으로 늘어나는지 늘어날 수도 있는지 구분한다.'),
 '신청과수령':('수령|지참','신청할 때와 받으러 갈 때 필요한 것을 구별한다.'),
 '환급과예외':('환급','돈을 돌려받을 수 있는 항목과 빠지는 항목을 나눈다.'),
 '제출기준':('소인분|도착분|소인까지|도착까지','우체국 도장 날짜와 접수처에 도착한 날짜 중 어느 쪽인지 밝힌다.'),
 '선택조건':('참석필수|모두참석','모두 참석해야 하는지 최소 몇 명이 와야 하는지 쓴다.'),
 '정식용어':('감면','따로 신청해야 하는지 자동으로 줄어드는지 구별한다.'),
 '메뉴명':('취소선택|취소요청|취소완료','버튼 이름을 유지하고 요청이 접수된 것과 취소가 끝난 것을 구분한다.'),
}
CUES={topic:re.compile(pattern) for topic,(pattern,_) in GUIDES.items()}

def grams(text):
    # No digit or punctuation bridges, so a changed amount cannot boost a match.
    return {word[i:i+2] for word in re.findall('[가-힣]{2,}',compact(text))
            for i in range(len(word)-1)}

@lru_cache(maxsize=1)
def load():
    if os.environ.get('NOTICE_PAIR_HINTS')=='0':return None
    try:
        raw=INDEX.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise ValueError('index digest')
        index=json.loads(raw)
        docs=index['docs']
        postings=defaultdict(list)
        for i,d in enumerate(docs):
            for g in d['grams']:postings[g].append(i)
        weights={g:1+math.log((len(docs)+1)/(len(ids)+1)) for g,ids in postings.items()}
        lengths=[sum(weights[g] for g in d['grams']) for d in docs]
        return docs,postings,weights,lengths,index['counts']
    except (OSError,KeyError,ValueError,TypeError) as exc:
        logging.warning('추가 표현 검색을 건너뜁니다 (%s)',type(exc).__name__)
        return None

def status():
    idx=load()
    return dict(enabled=bool(idx),version=EXPECTED if idx else 'off',counts=idx[-1] if idx else {})

@lru_cache(maxsize=200)
def surface(label):
    stem=r'[ \t]*'.join(re.escape(c) for c in compact(label))
    return re.compile(r'(?<!\w)'+stem+r'(?=(?:을|를|와|과|의|이|가|에|은|는|으로|로|만|까지|부터|에도|에는|인|시|시까지|시에는|자|자가|자는|할|한|하고|하면|하는|한다|하며|하여|하지|해야|합니다|가능|될|됩니다|됐다|된다|되면|되어|될지|해야만|일|말|말일|분|입니다)?(?!\w))')

def lookup(text):
    idx=load()
    if not idx:return []
    docs,postings,weights,lengths,_=idx
    candidates={}
    clean=unquoted(lexical_text(text))
    for clause in re.split(r'[;!?\n]|(?<=[다요음함])\.(?=\s|$)',clean):
        norm=compact(clause)
        if not norm or len(norm)>1000:continue
        grams_in=grams(norm)
        scores=Counter();common=Counter()
        for g in sorted(grams_in):
            for i in postings.get(g,()):
                scores[i]+=weights[g];common[i]+=1
        size=sum(weights.get(g,3) for g in sorted(grams_in))
        for i,total in scores.items():
            d=docs[i];topic=d['topic']
            similarity=2*total/(size+lengths[i])
            def offer(kind,label,help_text,bonus):
                key=(kind,label,help_text)
                rank=similarity+bonus
                if key not in candidates or candidates[key]['rank']<rank:
                    candidates[key]=dict(kind=kind,label=label,text=help_text,rank=round(rank,5),ref=d['ref'])
            # Both the source fragment and its aligned plain stem were checked
            # at build time. Match only complete expressions in this clause.
            for label,plain in d['pairs']:
                if compact(label) not in norm:continue
                if label=='연중' and '연중무휴' in norm:continue
                if label=='기수혜자' and re.search('기관|업체|단체|법인|기업|가구|학교',norm):continue
                if label=='전월' and re.search(r'전월(?:세|대비)',norm):continue
                if label in ('소인분','도착분') and not re.search('우편|우체국|등기|우송',norm):continue
                if label in ('제출 불필요','별도 제출 불필요','개인 신청절차 없음','신분증 필수 지참','중복 수혜 불가','수수료 면제','대체 가능','상시 접수','상시 신청','전액 환급','별도 부과','자동 연장','자동 감면') and re.search('아니|않|없다는|여부|검토|취소|불가피|폐지|불허|의견|금지|불가능|필요없',norm):continue
                if label in ('감면 확대','자동 감면') and not re.search('료|요금|비용|세금|세액|금액',norm):continue
                if label in ('대체 가능','공통서류') and not re.search('서류|확인서|증명서|등본|초본|신청서',norm):continue
                if label in ('별도 부과','납부 기한') and not re.search('료|요금|돈|비용|금|납부|세|원',norm):continue
                if surface(label).search(clause):
                    offer('표현 예시',label,plain,1+len(compact(label))*.04)
            if topic=='신청장소' and not re.search('주소지|소재지|관할|주민등록',norm):continue
            if topic=='자격결합' and not re.search('이면서|동시에|이고|모두|각각|하고|이며|등록|거주|재직|자격|및|또는',norm):continue
            if common[i]>=4 and similarity>=.31 and CUES[topic].search(norm):
                offer('점검','',GUIDES[topic][1],0)
    result=[]
    for hit in sorted(candidates.values(),key=lambda h:(-h['rank'],h['ref'])):
        if hit['label']:
            if any(compact(h['label']).startswith(compact(hit['label'])) for h in result):continue
            if sum(bool(h['label']) for h in result)>=3:continue
        elif any(not h['label'] for h in result):continue
        result.append(hit)
    return result

def plan(units,keys):
    result={}
    for k in keys:
        u=units[k]
        if u.get('source_quality') or u.get('kind')=='section_heading' or u.get('parent_id'):continue
        hits=lookup(u['text'])
        if hits:result[k]=hits
    return result

def attach(hints,body,keys,numbers,plan):
    known=set()
    for group in (body.get('hints',[]),hints.get('풀이',[]),hints.get('표현 예시',[]),hints.get('점검',[])):
        for labels,term,*_ in group:
            known.update((label,compact(term)) for label in labels)
    rows=defaultdict(list)
    for k in keys:
        label=numbers[k] if numbers is not None else k
        for hit in plan.get(k,()):
            term=hit['label'];text=hit['text'];key=(label,compact(term or text))
            if key in known:continue
            known.add(key)
            rows[(hit['kind'],term,text)].append((hit['rank'],label))
    ordered=sorted(rows.items(),key=lambda entry:-max(v[0] for v in entry[1]))
    budget=300;count=0;checks=0
    for (kind,term,text),values in ordered:
        if not term and checks>=2:continue
        ids=[v[1] for v in values][:12]
        row=(ids,term,text) if term else (ids,text)
        cost=len(json.dumps(row,ensure_ascii=False))
        if cost>budget:continue
        hints.setdefault(kind,[]).append(row)
        budget-=cost;count+=1;checks+=int(not term)
        if count>=5:break
