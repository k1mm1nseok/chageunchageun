"""Compare local Korean triggers in an evidence span and its explanation.

Changes are confined to a corresponding predicate with a unique source
anchor. Questions can also be used by the existing independent reviewer.
We never choose a connective from a bag of words for a whole document.
"""
import re

def flat(s):return ''.join(s.split())
def once(pattern,s):
    hits=list(re.finditer(pattern,s))
    if len(hits)==1:return hits[0]

# The semantic role of the bracket is preserved verbatim, not interpreted.
def form_name(s,t):
    if not ('('in s or '（'in s)or re.search(r'둘|각각|모두|각 |서로|두 (?:개|부|종류)|다른|「|『|버튼|메뉴',t):return t
    work=r'(접수|제출|발급|등록|신청|확인|작성|보관|송부|배부|출력|발송|수령|준비|공개|회수|검토)'
    for a,b,act in re.findall(r'(?<![가-힣])([가-힣]{2,12}(?:서|증|표|증명|원|장|금))\s*[（(]([가-힣]{2,12}(?:서|증|표|증명|원|장|금))[）)]\s*'+work,s):
        if a==b or any(v.count(x)!=1 for v in (flat(s),flat(t)) for x in (a,b)):continue
        t=re.sub(r'(?<![가-힣])'+a+r'(?:와|과| 및)\s+'+b+r'(?=\s+'+act+r')',a+'('+b+')',t)
    return t

# Do not derive an end date from the place where a deduction etc. starts.
def start_at(s,t):
    if '부터'not in s or not re.search(r'에서|에만',t):return t
    if re.search(r'부터.{0,12}(?:까지|제외|예외|연기|변경|보류)|소급|각각|가능|택일|택1|(?:또는|혹은|거나)',s):return t
    verbal=[('차감|공제|감액',r'빼|뺍|깎|줄여|줄입|(?:차감|공제|감액)(?:해|하|합|돼|됩|되)'),
            ('반영|적용',r'(?:적용|반영)(?:해|하|합|돼|됩|되)'),('납부|납입',r'내요|내야|냅|(?:납부|납입)(?:해|하|합|돼|됩|되)'),
            ('지원|지급',r'(?:지급|지원)(?:해|하|합|돼|됩|되)|줘요|받아|줍니다')]
    for src,dst in verbal:
        one=once(r'(?<![가-힣0-9])((?:마지막|최초|첫|해당|다음|이번|제\s*\d+|\d+)\s*(?:회차|차수|학기|분기|회분|차분|회|차))\s*부터\s*(?:먼저\s*)?('+src+r')',s)
        if not one or flat(s).count(flat(one[1]))!=1 or flat(t).count(flat(one[1]))!=1:continue
        part=re.escape(one[1]).replace('\\ ',r'\s*')
        w=once(r'(?<![가-힣0-9])('+part+r')에서(?=\s+(?:[가-힣]{1,9}[을를이가]\s+)?(?:먼저\s*)?(?:'+dst+r'))',t)
        if not w or re.search(r'안\s|않|만\s|없|지\s*못|수\s*있|예정|예외',t[w.end():].split('.')[0]):continue
        t=t[:w.start()]+w[1]+'부터'+t[w.end():]
    return t

# Coordinate events only when they share an explicit positive condition,
# the same two stems, the same object and a unique local attachment.
_ACTION='확인|승인|결제|접수|지정|납부|인증|수료|이수|검사|수리|검토|발급|교부|연락|등록|선정|통보|신고|동의|작성|제출|기재|서명|신청|발송|수령|작성|통과|완료|반환|반납|결정|제공|회신|발표'
def concurrent(s,t):
    if '및' not in s or not re.search(r'하거나|되거나',t):return t
    first=r'(?<![가-힣])([가-힣]{2,11})\s+('+_ACTION+r')\s+및\s+('+_ACTION+r')(?:된|한|할|될|하는|되는)\s*경우'
    for m in re.finditer(first,s):
        obj,a,b=m.groups()
        if obj.startswith(('미','불','또는','이하','혹은'))or obj.endswith(('또는','그리고','하거나','경우','하고','거나','중','선택','대신','대상','미'))or a==b:continue
        left=s[:m.start()].split('\n')[-1].split('.')[-1][-48:]
        left=re.split(r'(?:에서|측이|측은|에서는)\s+',left)[-1]
        if re.search(r'미이행|불이행|택일|택1|1개|택\s*\d|하나|전후|각각|또는|혹은|[·/,+ㆍ]|하거나|가능|않|못|예외|대신|무관|및',left):continue
        if re.match(r'\s*(?:중|에\s*하나|로서|만\s*제외|는\s*아니|에\s*각각|또는|나|와|뿐)',s[m.end():]):continue
        if len(re.findall(a+r'(?:\s*(?:하|되))?\s*(?:거나|또는|및|혹은|[·,/])\s*'+b,s))!=1:continue
        w=once(r'(?<![가-힣])('+obj+r'(?:을|를|이|가)?\s+'+a+r')(하|되)거나(?=\s+'+b+r'(?:한|하는|할|된|되는|될)\s*경우)',t)
        if not w:continue
        lead=t[:w.start()].split('.')[-1][-45:]
        if re.search('중 하나|다음 중|각각|하거나|되거나|아무|택일|또는|중에서|못|않|무관|하나만',lead):continue
        t=t[:w.start()]+w[1]+w[2]+'고'+t[w.end():]
    return t

# A proxy can be included in the set of applicants without every
# applicant being a proxy. Keep an express mention of both roles.
def actor(s,t):
    for v,n in [('신청','신청인'),('신고','신고인'),('접수','접수인'),('제출','제출인'),('수령','수령인')]:
        if v not in t or '대신'not in t:continue
        a=once(r'(?<![가-힣])'+n+r'\s*[(（]\s*대리\s*(?:'+n+r'|인)\s*포함\s*[)）]\s*(?:의\s*)?(?:(?:범위|자격|대상)\s*)?[:：]\s*([가-힣 ]{0,10}본인)\s*[,，]',s)
        if not a or re.search('제외|불가|불인정|대리인만|대리하지|대리할수없',flat(s)):continue
        w=once(r'(?:(?<=\. )|^)(대신\s+'+v+r'할 수 있는 사람은 )(?='+re.escape(a[1].strip())+r'\s*[,，])',t)
        if not w:continue
        listing=re.match(r'[^.?!]{1,160}?(?:예요|이에요|입니다)\.',t[w.end():])
        if not listing:continue
        end=w.end()+len(listing[0])
        t=t[:w.start()]+v+'할 수 있는 사람은 '+listing[0]+' 여기에는 본인 대신 '+v+'하는 사람도 포함돼요.'+t[end:]
    return t

def channel(s,t):
    if '비대면'not in s or '직접 참여하는'not in t or '만나지' in t:return t
    if re.search('온라인과|대면(?:과|이나|또는|및)|(?<!비)대면|직접|현장|인터넷과|오프라인|자율|본인인증|선택',flat(s)):return t
    w=once(r'(?<![가-힣])직접 참여하는 ((?:[가-힣]{2,9} )?[가-힣]{0,9}(?:조사|면담|교육|수업|평가|면접|강의|연수|심사|회의|면접))(?:에|에는|를|은|는|에서)',t)
    if not w:return t
    named=flat(w[1])
    if not re.search(r'비대면[)）]?'+re.escape(named),flat(s)):
        tail=w[1].split()[-1]
        if (len(tail)<3 or w[1]==tail or flat(s).count(tail)!=1
            or not re.search(r'비대면[)）]?'+re.escape(tail)+r'에(?:는)?참여',flat(s))):return t
    return t[:w.start()]+'직접 만나지 않고 참여하는 '+t[w.start()+len('직접 참여하는 '):]

def named_certificate(src,t):
    """Return only the printed requirement, with its count. An action
    inferred purely from a form name is not a qualifying condition."""
    s=flat(src)
    if not re.fullmatch(r'[^0-9가-힣]*(?:구비서류|제출서류|준비물|첨부서류|준비서류)[:：]?(?:[가-힣]{2,16}\d+[부매통장][.。,·;]*){1,10}',s):return t
    if re.search('대리인|신청인|경우|일때|한함|필요시|해당|만제출|대상자|제외|이상|이내|선택|면제|또는|대체|공통|생략|각각',s):return t
    nm=r'(?P<topic>[가-힣]{2,9}) (?:신청|신고|접수|등록|이용|지원)이면 (?P<title>(?P=topic)(?:확인|신청|증명|등록|접수|통지|결정|동의|계약|신고|검사|승인|진단)[서증원]) (?P<num>[0-9]+[부매통장])'
    def write(m):
        if s.count(m['topic'])!=1 or not re.search(r'(?<![가-힣])'+m['title']+m['num']+'(?![가-힣])',s):return m[0]
        return '준비할 서류 목록에 '+m['title']+' '+m['num']+'도 적혀 있어요'
    return re.sub(r'(?:^|(?<=\. ))'+nm+r'(?:도|을|를)? (?:내세요|내야 해요|제출하세요|준비하세요)(?=\.|$)',write,t)

def repair(src,t):
    if not src or not t:return t
    if re.search(r'「[^」]*$|http[s]?://|(?:버튼|메뉴|클릭|누르|선택란|원문에.{0,10}적혀)',t):return t
    if '거' in t:t=concurrent(src,t)
    if '본인'in t:t=actor(src,t)
    if '이면'in t:t=named_certificate(src,t)
    return start_at(src,channel(src,form_name(src,t)))

def advice(src,t):
    a=[]
    s=flat(src);z=flat(t)
    if repair(src,t)!=t:a.append('원문과 같은 대상을 가리키는지, 함께 필요한지, 시작점과 진행 방식을 그대로 옮겼는지 확인한다.')
    if '비대면'in s and re.search('직접참여|직접만나|직접방문|직접찾아|직접가서|직접대면',z) and not re.search('만나지|대면하지|가지않|방문하지|비대면',z):a.append('비대면은 서로 만나지 않고 하는 것이다. 직접 만나는 일처럼 설명하지 않는다.')
    # A product or certificate name alone is not a conditional clause.
    if re.search('구비서류|준비물|제출자료|제출서류|첨부서류',s):
        for m in re.finditer(r'(?<![가-힣])([가-힣]{2,9})\s*(?:신청|대상|신고|접수|등록|이용|지원|제출)?(?:이면|하는 경우|할 때는|일 경우)',t):
            val=m[1];pre=re.sub('(?:신청|대상|신고|접수|등록|이용|지원|제출)$','',val)
            if len(pre)<2 or pre not in t[m.end():]:continue
            if s.count(pre)==1 and re.search(re.escape(pre)+r'(?:확인|신청|증명|등록|접수|통지|결정|동의|계약|신고|검사|승인|진단)[서증원]',s)and not re.search('해당|에한|필요시|에따라|경우|라면|일때|한정|신청시|관련자|대상자만',s):
                a.append('서류명만 보고 특정한 경우에만 필요하다고 정하지 않는다. 원문이 서류 이름만 나열하면 준비물 목록에 적혀 있다고만 설명한다.');break
    return a
