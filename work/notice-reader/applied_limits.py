"""Keep the payer, eligible people, event and benefit separate.

A place in the publisher's name does not give an eligibility test. A limit
on an award does not require an applicant to be doing something for the
first time. Ask for the applicable clause if its owner cannot be proved.
"""
import re

def tight(t):return re.sub(r'\s+','',t)
_PLACE=r'(?<![가-힣])([가-힣]{1,11}(?:특별자치도|특별자치시|광역시|특별시|시|군|구|도|읍|면|동|리))'
_HOME=re.compile(_PLACE+r'(?:에|에서)\s*(?:(?:실제(?:로)?|계속)\s*)?(?:사는|살고\s*있는|거주하는|거주\s*중인)\s+')
_EVIDENCE=re.compile(r'주소|본적|주민등록|거주|거소|거처|전입|전출|등록지|관내|살고있|사는|살아야|살면|소재지|지역내|지역민|관할내|주거지|주민(?!센터)|[시군구도읍면]민(?!원)')
_RECEIVER=re.compile(r'(?:지급|지원|신청|이용|수혜|보조|참여|모집)?대상(?:자)?[:：]')
_START=re.compile(r'(?<![가-힣])(?:처음(?:으로)?|최초로)\s+((?:[가-힣0-9]+\s+){0,3})(신청|제출|반납|가입|등록|이용|입주|수강|접수|구매|참여|발급|방문|결제|설치|개설)(?:하(?:는|신)|한|할)\s*(?:경우|때|사람|분)(?:에(?:만|만\s*한해|게만|\s*한해(?:서만)?)|만)\s*')
_ONCE=re.compile(r'(?:최초)?(?:1회|한번|한차례)(?:에)?(?:한정|한해|한함|한하여|한하[고며]|만|제한|한도)(?:(?!신청|반납|입주|접수|제출|제외|로제한|방문|이용|결제|참여|설치|구입|조건|해당|대상|구매|최초|[.;!?]).){0,44}(제공|지급|교부|배부|발급)')
def residence(s,t):
    if not re.search(r'사는|거주|살고',t):return
    matches=list(_HOME.finditer(t))
    if len(matches)!=1:return
    m=matches[0];org=m[1];x=tight(s)
    if org not in x or _EVIDENCE.search(x):return
    # A named sponsor and a separately named beneficiary. Exclude
    # receiving a service *in* a city, addresses used to find an office,
    # or the service being carried out at a person's home.
    if not re.search(r'대상|지원|지급|수혜|장려금|지원금|보조금|주관|자격',x):return
    if not re.search(re.escape(org)+r'(?:에서(?:는)?|은|는|이|가|청(?:에서|장)|주관)',x):return
    if not re.search(r'대상|지원|신청|지급|접수|참여|자격|받을',t[m.end():m.end()+110]):return
    return m

def first(s,t):
    if not ('처음'in t or '최초'in t):return
    hits=list(_START.finditer(t));x=tight(s)
    if len(hits)!=1:return
    m=hits[0];event=m[2]
    award=list(_ONCE.finditer(x))
    if len(award)!=1 or event==award[0][1] or event not in x:return
    other=x[:award[0].start(0)]+x[award[0].end(0):]
    if re.search('신규|생애|최초|첫|처음|미이용|신입|첫째|첫번째|기신청|기등록|재참여|재신청|신청이력|받은적|참여한적|이용한적|1회|한번|한차례',other):return
    return m,award[0][1]

def repair(s,t):
    x=tight(s)
    # A restriction to the named holder does not extend to everyone
    # who belongs to the same group. Non-members are a narrower set.
    if re.search(r'본인(?:이외(?:에)?|외(?:에)?)다른사람|본인이아닌다른사람',x) and not re.search(
        r'가족|동반|대표자|비회원|회원이아닌|예외|대리|위임|가능한경우',x):
        def named(m):
            word=m[1]
            if word not in x:return m[0]
            return word+' 본인이 아닌 다른 사람'
        t=re.sub(r'(?<![가-힣])(회원|신청인|명의자|가입자|신청자|등록자|사용자|이용자|수령자|계약자|납부자|소유자|대상자|당첨자|수혜자)(?:이|가) 아닌 (?:다른 )?사람',named,t)
    if m:=residence(s,t):
        # Remove only the excess modifier, never delete a person or an
        # exception. Demand one explicit printed group after the modifier.
        if not t[:m.start()].strip() and not re.search(r'실제|계속',m[0]):
            target=tight(t[m.end():].split('.')[0])
            heads=[h for h in _RECEIVER.finditer(x)
                if not re.search(r'제외|제한|배제|우선|부적격|그외|추가|차순위|미지급|미지원|비지원|아닌|비$',x[max(0,h.start()-5):h.start()])]
            if len(heads)==1:
                printed=x[heads[0].end():]
                for prefix in re.finditer(r'(?:은|는|이|가|에게|이라면)',target):
                    key=target[:prefix.start()]
                    options=[key]
                    for hit in re.finditer(r'의\s+',t[m.end():]):
                        pos=len(tight(t[m.end():m.end()+hit.start()]))
                        if pos<len(key):options.append(key[:pos]+key[pos+1:])
                    if len(key)>=4 and any(printed.startswith(k) and
                       (len(printed)==len(k) or printed[len(k)] in '※○□△*▶◇●◆☞•▪ㆍ-.,;:②③④') for k in options):
                        t=t[m.end():];break
    if d:=first(s,t):
        m,award=d
        # There must be another explicit occurrence of the event and an
        # identical payment verb in the same sentence as the amount.
        stayed=t[:m.start()]
        right=t[m.end():]
        scope=re.split(r'[!?]|\.\s',right,1)[0]
        label=re.sub(r'[을를]$','',tight(m[1]))
        per=re.match(r'(?:1\s*인당|한\s*사람(?:당|에게))\s*',right)
        if (per and '1인당'in x and award in scope and re.search(r'\d.*원',scope) and
            not re.search(r'(?:신청|접수|신고|반납|등록|수강|이용|결제|설치|참여|구매|발급)(?:해|하|을|시)|경우|한다면|받아야|전에|후에|다만|별도',scope)
            and not re.search(r'신청서|제출처|제출서|이용자|등록증|입주자|계약자',m[1])
            and (not label or label in tight(stayed)) and re.search(m[2]+r'(?:한|하|해|시|을|했|하여|해야)',tight(stayed))):
            t=stayed+'한 사람에게 한 번만 '+right[per.end():]
    return t

def advice(s,t):
    a=[]
    if residence(s,t):
        a.append('기관 이름을 사는 곳의 조건으로 바꾸지 마세요. 실제로 거주 조건이 있는 문장을 근거에 포함해요.')
    if first(s,t):
        a.append('처음 해야 하는 일인지, 지원을 한 번만 받는다는 뜻인지 구분해요. 실제 횟수가 붙은 행동을 다시 확인해요.')
    return a
