"""Compare a possible extra reading with earlier statements at the same source.

A delegate may promote a verified detail only. No text is synthesized here.
A negative result leaves the complete detail and every original link intact.
A word overlap score alone is never sufficient to identify a repeat.
"""
import re,unicodedata

def tight(s):
    return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if c.isalnum())

def grams(t,n=2):
    return {t[i:i+n]for i in range(len(t)-n+1)}
def overlap(t,previous):
    v=grams(tight(t));have=set()
    for z in previous:have.update(grams(tight(z)))
    return len(have&v)/max(len(v),1)

# A changed number, unit, URL, contact method, person, date qualifier or
# mandatory exception is a signal to keep a possibly similar item available.
_DATA=re.compile(r'(?i)https?://[^ \n가-힣]+|[\w.%+-]+@[a-z.\d\-]+\.[a-z]+|(?:0\d{1,2}-)?\d{3,4}-\d{4}|(?:[+-]?\d+(?:[,:./]\d+)*)(?:\s*(?:만원|억원|퍼센트|시간|개월|일간|분간|주간|일|명|인|분|시|부(?!터)|개|장|호|회|원|배|월|주|%|년|세|층|학기))?')
_LIMIT=re.compile(r'경우에만|에한해|만해당|만가능|예외|제외|초과|미만|또는|이하|이상|이내|전까지|이후|부터|전부|함께|한꺼번에|없이|하지않|않으면|낼수없|해도|대신|제한|제적|정지|취소|무효|빠진|누락|돌려[주줘]|가산|본인|대리인|명의|공동|각각|추가|(?<!무)조건|신분증|서명|도장|통장|보호자|원본|복사본|신고|방문|휴일|영업일|평일|신청후|심사후|당일|수료|마감|예약|합격|허가|장애|동의')
_CONTENT=re.compile(r'[가-힣a-zA-Z]{2,}')
_CASES=re.compile(r'(?:을|를|에|은|는|이|가|에서|에는|이라는|하면|하는|하세요|해요|이에요|예요|입니다|으로|로|까지|부터|에게|의|도|과|와|보다|처럼|이어야)$')
_GLUE={'이때','해야','주세요','있어요','해요','하세요','해도','먼저','함께','하세','아래','신청','확인','해당','해야만','경우','관련','있으면','알려','같은','다음','위해','무조건','합니다','이용할','이용','하는','신청할','해당하는','신청하','있는','사람','하세요','하거나','하여','대상','이에요','사용할','따라','항목','제출','필요','가능','모두','신청한','이것','제출할','작업할','착용하','기준','이름','먼저','포함','이용하'}
def numbers(t):
    return {re.sub(r'[,\s]','',z.group(0)).lower() for z in _DATA.finditer(t)}
def signals(t):
    return set(_LIMIT.findall(tight(t)))
def roots(t):
    return {v for w in _CONTENT.findall(t) if (v:=_CASES.sub('',w).lower()) and len(v)>=2 and w not in _GLUE and v not in _GLUE}

def repeated(t,source,earlier):
    """Called only for the same source and owner. New evidence wins ties."""
    if not earlier:return False
    txt=tight(t);src=tight(source);prior=tight(' '.join(earlier))
    if len(txt)<7:return False
    if any(txt in tight(z) for z in earlier):return True
    if numbers(t)-set().union(*(numbers(z)for z in earlier)):return False
    new_signals=signals(t)-signals(prior)
    if '또는'in new_signals:
        # Korean alternative particles only when *both* token ends
        # and the same object agree. Never infer a choice from a comma.
        for m in re.finditer(r'([가-힣]{2,})\s+또는\s+([가-힣]{2,})',t):
            if not any(s in prior for s in (m[1]+'나'+m[2],m[1]+'이나'+m[2])):return False
        if ' 또는 'in t:new_signals.discard('또는')
    if any(q in src for q in new_signals):return False
    # Keep an unmentioned noun or activity directly transcribed from the
    # row, even when it occupies only two syllables of a long paragraph.
    for a in roots(t):
        if a in src and a not in prior and a not in ('작업장','작업자','허락','다른','소속','이용자','안내','경우'):return False
    # Require overlap of the proposed words *and* of the contiguous original
    # phrases shared by this proposal. Already-present answers need not use
    # the same sentence order or honorific endings.
    def compare(v):
        # The sequence 'A followed by B' stays separate from the
        # order 'B followed by A' unless both predicates also agree.
        return re.sub('무조건|반드시|또는','',v)
    shared=grams(compare(txt))&grams(compare(src))
    if len(shared)<3:return False
    if ('한도' in txt and '한도'not in prior)or re.search(r'(?:안|못)\s',t) and not re.search(r'(?:안|못)\s',' '.join(earlier)):return False
    if re.search(r'전(에는|에만|에)|후(에는|에만|에)|먼저|마지막|전날|다음날|다음달|마감전',txt):
        if set(re.findall(r'전에는|후에는|전에만|후에만|전에|후에|먼저|마지막|전날|다음날|다음달|마감전',txt))-set(re.findall(r'전에는|후에는|전에만|후에만|전에|후에|먼저|마지막|전날|다음날|다음달|마감전',prior)):return False
    # Same content words with opposite connectors must never be called a
    # duplicate. Differences in negation stay for independent verification.
    if re.search(r'아니|안\s|않|못하|없|이전|이후|미만|이상|(?<!무)조건|본인|만\s',t):
        if any(tok not in prior for tok in re.findall(r'아니|않|못하|없|이전|이후|미만|이상|본인',txt)):return False
    if '또는' in txt and '또는' not in prior and not any(
        m[1]+v+m[2] in prior for m in re.finditer(r'([가-힣]{2,})\s+또는\s+([가-힣]{2,})',t) for v in ('나','이나')):return False
    if any(len(roots(t))>=3 and roots(t)<=roots(z) and overlap(t,[z])>=.69 and
           len(shared&grams(tight(z)))>=.79*len(shared) for z in earlier):return True
    return overlap(t,earlier)>=.48 and len(shared&grams(prior))>=.84*len(shared)

def classify(text,refs,source,entries,delta=None):
    """Return a reason when a checked detail should remain in the body."""
    refs=set(refs)
    if not refs:return
    rows=[(t,set(ids))for t,ids in entries if set(ids)&refs]
    if not rows or not refs.issubset(set().union(*(ids for t,ids in rows))):return
    near=[t for t,ids in rows]
    if repeated(text,source,near):return 'same_source_same_action'
    if delta:
        if len(tight(delta))>=3 and any(tight(delta)in tight(t)for t in near):
            words=' '.join(near)
            if not (numbers(text)-numbers(words) or signals(text)-signals(words)
                    or any(a in tight(source) and a not in tight(words) for a in roots(text))) and overlap(text,near)>=.57:
                return 'stated_difference_already_present'

def annotate(brief):
    """Make prior readings visible next to the exact competing candidate."""
    core=brief['핵심'];later=brief['상황']
    def bind(candidate):
        addresses=set(candidate.get('ids',[]))
        prior=[i for i,q in enumerate(core,1)if addresses.intersection(q.get('ids',[]))]
        next_=[q['n']for q in later if addresses.intersection(q.get('ids',[]))]
        return dict(candidate,**({'이미읽은핵심':prior}if prior else{}),**({'이미읽은상황':next_}if next_ else{}))
    return dict(brief,핵심=[dict(q,n=i)for i,q in enumerate(core,1)],본문후보=[bind(q)for q in brief['본문후보']])

DELTA="""
기존 문장에 어느 정보가 이미 있는지 먼저 대조하라. 이미읽은핵심과 이미읽은상황은 같은 근거를 이용한 기존 문장 번호다. 다른 근거여도 같은 사실일 수 있다.
add의 delta에는 기존 글 어디에도 없어 행동이나 판단을 못 하는 내용 한 가지를 후보 문장 그대로 4~32자로 복사한다. 지침이나 이유를 쓰지 않는다. 새롭게 꼭 알아야 하는 이름, 행동, 조건 또는 일시와 단위를 포함한다.
이미 있는 안내를 짧게 나눈 문장, 당연한 절차, 내부에서 사람을 추천하거나 보고하는 일, 법령 번호, 행사의 세부 순서, 홍보, 이미 설명한 연락처와 같은 내용은 상세 설명에서 읽을 수 있다. 일정을 모아 놓은 문서라면 시간표 전체가 주제이므로 다르게 판단한다. 가격과 지원 기준, 이용자 선행 조건, 기한, 장소, 필수 서류, 미참여 결과, 취소, 직접 해야 하는 일과 안전 제한은 빠짐없이 확인한다. 신청과 무관한 독자에게까지 특정 집단의 의무를 적용하지 않는다. 추가할 정보와 이미 있는 정보가 섞여 기존 문장을 거의 반복하면 고르지 않는다.
"""
