"""Link the strength of a claim to its printed object.

Free interest is not free principal. An advisory about one action is
not a prohibition on the next. No propagation across unknown subjects.
The full evidence and scope checks still run after a correction.
"""
import re
def tight(s):return ''.join(s.split())
_AVOID=re.compile(r'http|www\.|[“”「」<>‘’]|이하라는|명칭|버튼|기재란|대신\s*쓰|라고\s*적|예시로')
_FEE=r'(?:대출금|대여금|융자금|납부금|이용대금|상환금|할부금|등록금|수강료|원금|전세금|임대료|이용료|사용료|납입금|교육비|보증금|학자금)'
_ZERO=re.compile(r'(?<![가-힣])(?P<rate>(?:(?:월|연|매월|매년)\s*)?'+_FEE+r')'
    r'(?:(?:는|은|가|이)?\s*(?:전혀\s*없어요|없어요|무료(?:예요|에요)|면제(?:돼요|예요)|0\s*원(?:이에요|입니다))'
    r'|(?:를|을|는|은)\s*(?:전혀\s*)?(?:내지\s*않아(?:요|도\s*돼요)|안\s*내(?:요|도\s*돼요)|낼\s*필요가?\s*없어요))(?=\s*[.!?]|$)')
_INTEREST=r'(?:무이자|이자(?:를)?면제|이자율(?:은|이)?0%)'
_FULL=r'(?:무료|상환불필요|원금면제|부담없|전액(?:지원|면제|감면)|무상|이자외|모두면제|100%|(?<!\d)0원|받지않|없음|원금탕감|면제대상)'
def interest_bound(src,t):
    if '이자'not in src and not re.search(r'이\s+자',src):return []
    s=tight(src)
    if not re.search(_INTEREST,s)or re.search(_FULL,s):return []
    if re.search(r'의무이자|책무이자|채무이자|업무이자|무이자(?:할부|대신|여부|는아|가아|불가|조건비교)|유이자|일부면제|비교예시|수준|검토|예정|가능성|적용되지|불가|제외|여부|아니|부인|거절|한정|미충족|아니라|안됨|아님|가능|가정|특례폐지|종료|중단|아닙|부담해야|무이자해제',s):return []
    pairs=[]
    for m in _ZERO.finditer(t):
        charge=tight(m['rate'])
        if charge not in s or s.count(charge)!=1 or ',' in m['rate'] or not charge:continue
        # One named charge, one printed scope, the same condition.
        window=re.search(re.escape(charge)+r'(?:(?:의)?경우|에대해서는|에한해|에는|에대한|는|은|:|의|이|가|중)?'
             r'(?P<who>(?:만)?\d+세(?:이하|이상|미만|초과)(?:는|은|인경우|에게는|면)?|)'
             +_INTEREST+r'(?!없|[가-힣]{0,3}제외|미적용|해당없|아님|가아니|로하지|가아님)',s)
        if not window:continue
        who=window['who']
        pre=tight(re.split(r'[\n.!?]',t[:m.start()])[-1])
        if who:
            age=re.search(r'\d+세(?:이하|이상|미만|초과)',who)[0]
            if not re.search(r'(?<!\d)'+age+r'(?:(?:인)?경우(?:에는)?|는|은|이면|면|인분은|에게는)?$',pre):continue
            if ('만' in who)!=('만'+age in pre):continue
        elif pre or len(s)>40:continue
        if re.search(r'또는|및|그리고|뿐아니라|와$|과$|전액|아니|아닌|모두|합쳐서',pre):continue
        if re.search(r'무이자(?:가|는|로|대출|혜택)?(?:적용)?(?:제외|미적용|아님|아닙|되?지않)|이자면제(?:를)?(?:취소|제외|불가|하지)',s):continue
        pairs.append(m)
    return pairs
def fees(src,t):
    if _AVOID.search(t):return t
    for entry in reversed(interest_bound(src,t)):
        t=t[:entry.start()]+entry['rate']+'에 이자가 붙지 않아요'+t[entry.end():]
    return t

# Each verb family names only one act. Never weaken a ban by reading
# a nearby recommendation, or turn general advice into a new permission.
_ACTS=[
    (r'입수|물에들어가',r'물에\s*들어가|입수하',r'물에들어가|입수'),
    (r'외출',r'외출하|밖에\s*나가',r'외출|외부출입'),
    (r'방문',r'방문하|찾아가',r'방문|출입'),
    (r'야외활동',r'야외에서\s*활동하|야외\s*활동을?\s*하',r'야외활동|실외활동'),
    (r'외부활동',r'실외에서\s*활동하|외부\s*활동을?\s*하',r'외부활동|실외활동'),
    (r'연락',r'연락하',r'연락'),
    (r'산행',r'산에\s*오르|등산하|산행하',r'산행|등산'),
    (r'차량운행',r'운전하|차량을\s*운행하',r'운전|차량운행')
]
_COMMANDS=[(re.compile('(?:'+a+r')(?:은|는|을|를)?(?:하[시는]*것을?)?자제(?!외|공|도|재|작|한|출|한적|작자)'),
            re.compile('(?<![가-힣])('+b+r')지\s*(?:마세요|말아야\s*해요|않아야\s*해요)(?=[.!?]|$)'),
            re.compile(c))for a,b,c in _ACTS]
def advisory(src,t):
    if '자제' not in src or '지' not in t or _AVOID.search(t):return t
    s=tight(src)
    for rule,phrase,target in _COMMANDS:
        soft=list(rule.finditer(s));hard=list(phrase.finditer(t))
        if len(soft)!=1 or len(hard)!=1 or len(target.findall(s))!=1:continue
        before=re.split(r'[,;。]',s[max(0,soft[0].start()-14):soft[0].start()])[-1]
        after=s[soft[0].end():soft[0].end()+12]
        if re.search('금지|통제|폐쇄|금하다|불가|제한|취소|긴급|강제|엄금',before):continue
        if re.match('하지|하지않|또는금지|안함|해제|취소|금지|가아|는아|는예외|권고해제',after):continue
        a=hard[0];pre=t[max(0,a.start()-24):a.start()]
        if re.search('금지|불가|절대|가급적|제발|권[고장]|가능하면|되도록|꼭|반드시|무조건|전면',pre):continue
        replacement=a[1]+'지 않는 게 좋아요'
        t=t[:a.start()]+replacement+t[a.end():]
    return t

def restore(src,t):
    return advisory(src,fees(src,t))
def hints(src,t):
    out=[]
    if '이자'in src and re.search(_INTEREST,tight(src)) and _ZERO.search(t):
        out.append('면제되는 비용이 이자뿐인지 확인하고 원금이나 다른 요금까지 무료로 넓히지 않는다.')
    if '자제'in src and re.search(r'지\s*마세요|금지|하면\s*안',t):
        if any(x.search(tight(src))for x,_,_ in _COMMANDS):
            out.append('같은 문장 안에서도 행동 금지와 되도록 피하라는 권고의 대상이 다를 수 있다. 각 행동의 강도를 따로 구분한다.')
    return out
