"""Quantities that carry both a type and a relationship in public notices.

Provide equivalent *comparison* forms. Never replace raw evidence. A limit
on beneficiaries is not a count of children, nor does a supply for N people
mean the service will admit exactly N participants.
"""
import re

WORD={'한':1,'두':2,'세':3,'네':4,'다섯':5,'여섯':6,'일곱':7,'여덟':8,'아홉':9,'열':10}
NUMBER=r'(?<![가-힣\d])('+'|'.join(WORD)+')'
PEOPLE=re.compile(NUMBER+r'[ \t]*(명(?![칭령부단시확예목함분절세품]))(?=[ \t\n.,:;()?!]|$|을|이|까지|에|은|당|만(?!원)|도|과|씩|의|으로|밖에|부터|마다)')
CHILDREN=re.compile(r'(?<![\d.제])([1-9]|1[0-9])[ \t]*자녀(?=[ \t]*(?:이상|이하|미만|초과|가정|가구|세대|지원|할인|다자녀|혜택|가족))')
ELIGIBLE=re.compile(r'(?:자녀|아이)(?:의?수)?(?:가|는|를|은|인)?(?:모두|합쳐서|만)?(\d{1,2})명(이상|이하|미만|초과)?')
HOUSE=re.compile(r'(?:한|1)(?:가구|가정|세대)(?:에서|에|당|마다|는|별로)?(?:최대)?(\d{1,2})명(?:씩|만|에게|까지|$|을|이|에|의|에게만|지급|선정|한정|한도|제한|가능|지원|[,.\n])')
APPROX=re.compile(r'(?<![가-힣])약\s*([1-9]\d{0,6})\s*(명분|인분|명(?!단|칭)|가구|세대|팀|개소|곳|개(?!월)|부(?!터))')
COUNTER=re.compile(r'([1-9]\d{0,6})[ \t]*여[ \t]*(명분|인분|명(?!단|칭)|가구|세대|팀|개소|곳|개(?!월)|부(?!터))')
QUOTA=re.compile(r'(?<![\d가-힣])(?:(?:한[ \t]*사람|1[ \t]*[명인])(?:당|은|이|에|마다|별로)?)(?:[ \t]*(?:\n[ \t]*)?최대\s*|[ \t]*)(\d{1,3})[ \t]*(작품|출품작)')
# Compare an explicitly printed integer multiplier and count. Never accept
# e.g. 1만 2천 명 -> 2,000, 2~5천 -> 2~5,000, or any amount in won.
_LARGE=re.compile(r'(?<![0-9가-힣.,/+-])([1-9]\d{0,2})[ \t]*(백만|십만|천만|백|천|만)[ \t]*(여[ \t]*)?(명분|명(?!령|칭|단|함|목|의자|세)|가구|세대|개소|건(?!물|강)|대(?!학|상|기|로))')
_FACTORS={'만':10000,'천':1000,'백':100,'백만':1000000,'십만':100000,'천만':10000000}
def large_counter(text):
    def on(m):
        before=text[max(0,m.start()-30):m.start()]
        if re.search(r'(?:\d\s*[만천백억조십]?|[만천백억조십])[ \t]*(?:[-~∼～～+/×,，·–][ \t]*)?$',before):return m[0]
        return str(int(m[1])*_FACTORS[m[2]])+(m[3]or'')+m[4]
    if '인구'in text:
        text=re.sub(r'(인구(?:수|가|는|를|은|이)?[ \t]*(?:\n[ \t]*)?)([1-9]\d{0,2}[ \t]*(?:천만|백만|만|천))(?=[ \t]*(?:이상|이하|미만|초과))',r'\1 \2명',text)
    return _LARGE.sub(on,text)
def single_count(text):
    text=re.sub(r'(?<![가-힣\d.])1[ \t]*(?:인|명)[ \t]+(?=[1-9]\d?[ \t]*개(?!월|소|사|년|국|교)(?:[ \t]|만|씩|까지|이내|한정|지급|배정))','1명당 ',text)
    text=re.sub(r'((?:보호자|동반자|동행자|보조자|대리인|활동지원사|가족|동거인|인솔자|부모님|가구원|세대원|신청자|지원자|참가자|참여자|대표자)[ \t]*[1-9]\d?)[ \t]*인(?=[ \t]*(?:동반|동행|포함|무료|한정|까지|할인|등록|면제|에[ \t]*한하여|[,/。.)]|$))',r'\1명',text)
    # In an explicit discount row, require separate printed percentage
    # fields, not a household size or e.g. two-person accommodation.
    if re.search(r'할인|감면',text):
        for line in text.splitlines():
            if len(re.findall(r'(?<![\d.])(\d+)인[ \t]*[_:：][ \t]*\d+(?:\.\d+)?%',line))<2:continue
            revised=re.sub(r'(?<![\d.])(\d+)인(?=[ \t]*[_:：][ \t]*\d+(?:\.\d+)?%)',r'\1명',line)
            text=text.replace(line,revised)
    return text

def equivalent(s):
    if '천'in s or '만'in s or '백'in s:s=large_counter(s)
    if '인'in s or '명'in s:s=single_count(s)
    # "any member, if ..." carries an existential, not a quota.
    # Do not rewrite general eligibility ("누구든 신청 가능").
    if '누구든' in s:
        s=re.sub(r'(?<=중)[ \t]*누구든(?:지)?(?=[^.!?;\n]{0,25}(?:받으면|하면|되면|인 경우|받을 경우|있으면|있을 경우))',' 1명이라도',s)
    if '자녀' in s:s=CHILDREN.sub(r'자녀 \1명',s)
    if '명' in s:
        s=PEOPLE.sub(lambda m:str(WORD[m[1]])+'명',s)
    if '여' in s:s=COUNTER.sub(r' 약 \1\2',s)
    if '작품' in s or '출품작' in s:
        s=QUOTA.sub(lambda m:'1명당 '+('최대 ' if '최대' in m[0] else '')+m[1]+m[2],s)
    return s

def _claims(s):
    s=re.sub(r'[ \t]','',s)
    return set(ELIGIBLE.findall(s)), set(HOUSE.findall(s))
def mismatches(s,a):
    """Called on normalized numbers. A core summary may be shorter,
    but cannot reassign a restriction or turn estimates into exact limits."""
    if ('동반' in s or '동행' in s or '보호자' in s) and ('같은'in s or '동일'in s):
        src,dst=[re.sub(r'\s+','',x)for x in (s,a)]
        for m in re.finditer(r'(보호자|동반자|동행자|인솔자|보조자){1}(\d{1,2})명(?:이하|까지|에한해|만)?(?:동반|동행|포함)?(?:무료|이용|할인|감면)?[（(]?(?:동일|같은)(종목|수업|강좌|과목|일자|행사|회차|시설|시간|장소|좌석)',src):
            if not (cnt:=re.search(m[1]+m[2]+r'명',dst)):continue
            around=dst[max(0,cnt.start()-40):cnt.end()+35]
            if (not re.search(r'(?:같은|동일한?|똑같은|같이(?:하는|받는|이용하는|듣는)|함께(?:하는|듣는))'+m[3]+'|'+m[3]+'(?:이|가|은|는|도)?(?:같|동일)',around)
                    or re.search(m[3]+r'(?:이|가|은|는|도)?(?:같지않|동일하지않|이?아니|다르|달라)|다른'+m[3]+r'(?:을|를|에|으로)?(?:참여|등록|바꾸|들어|해도|이용해도)',around)):
                return '함께 오는 사람에게도 적용되는 조건을 다시 확인해 주세요.'
    def approximations(s):
        known=set(APPROX.findall(s))
        count=re.findall(r'(?<![\d.])([1-9]\d{0,6})[ \t]*(명분|인분|명(?!단|칭)|가구|세대|팀|개소|곳|개(?!월)|부(?!터))',APPROX.sub('',s))
        return known,set(count)
    if '약' in s+a or '명분' in s+a or '인분' in s+a:
        approx,exact=approximations(s); est,values=approximations(a)
        if (approx-exact)&values or (est&exact)-approx:
            return '인원이나 수량이 대략인지 확정인지 확인해야 해요.'
        supplies={k for k,u in approx|exact if u in ('명분','인분')}
        people={k for k,u in approx|exact if u=='명'}
        if any((k in supplies-people and u=='명') or (k in people-supplies and u in ('명분','인분'))
               for k,u in est|values):
            return '준비된 수량과 실제로 신청할 수 있는 사람 수를 구별해야 해요.'
    if '자녀'in s or '자녀'in a:
        children,total=_claims(s); claimed,limit=_claims(a)
        if children and claimed-children:
            return '자녀 수 기준과 받을 수 있는 사람 수가 섞였어요.'
        if total and limit-total:
            return '한 가구에서 지원받을 수 있는 사람 수가 달라요.'
        if children and not claimed and not total and set(x[0]for x in children)&limit:
            return '자녀 수 기준이 지급 인원으로 바뀌었어요.'
    if ('명당' in a or '작품' in a) and ('작품' in s or '출품작' in s):
        expected=set(QUOTA.findall(s)); proposed=set(QUOTA.findall(a))
        if expected and proposed-expected:return '한 사람이 낼 수 있는 수와 단위를 확인해야 해요.'
    return ''
