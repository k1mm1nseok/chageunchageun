"""Preserve who does what, under which restriction and at which stage.

A qualifier only travels with its own predicate. Numbers nearby in the same
passage, or an exception mentioned in a different sentence, never license it.
Only exact source anchors, never RAG or a benchmark, supply missing clauses.
"""
import re
def flat(t):return re.sub(r'\s+','',t)
def sentences(text):
    return re.split(r'(?<=[.!?])(?=\s+[^0-9])|(?<=[요다죠음]\.)(?=\s+)',text)
# Presence of a reason can be the difference between a sanction and no sanction.
_EXCUSE=r'(?P<exc>정당한|합당한|타당한|특별한|부득이한|불가피한|별다른|별도(?:의)?)\s*(?:사유|이유)\s*(?:없(?:이|는경우)|없이도|가\s*없는데)'
_BASE=r'(?:결제|신청|신고|계약|등록|수료|납부|선정|예약|합격|승인|확정|수강|배정|취소|접수|지급|발표|입금)'
_MEASURE=r'(?:(?:전체|총|누적|연속|한달에|매월|매년)?\s*\d+(?:\.\d+)?\s*(?:%|일|개월|회|번|시간|주)\s*(?:이상|미만|이하|초과|이내|넘게|간)?\s*(?:을|를|이나|동안|에)?\s*)?'
_EVENT=r'(?:결석|불참|불출석|미참석|지각|지연|불응|거부|기피|위반|취소|포기|미납|미제출|미이행|이탈|중단|연기)'
_EX=re.compile(r'(?:(?P<pre>'+_BASE+r')\s*(?:이후|후|한\s*뒤)\s*)?'+_EXCUSE+r'\s*(?P<count>'+_MEASURE+r')(?P<event>'+_EVENT+r')')
_HAS_EXCUSE=r'(?:(?:정당|합당|타당|특별|부득이|불가피|마땅)한|별다른|제대로된|그럴만한|어쩔수없는|별도의?)?(?:사유|이유)(?:가|도|는)?(?:없이|없을|없는데|없고|없는|없으면|없다면|있지않)'
def measure(k):return re.sub('번','회',re.sub(r'(?:을|를|이나|동안|에)$','',flat(k)))
def reasons(src,s):
    matches=list(_EX.finditer(src))
    if not matches:return s,None
    for m in matches:
        action=m['event']
        if action not in s:continue
        if re.search(r'(?:사유|이유)(?:가|도|는)?있(?:어도|으면서|으면|더라도|는데)',flat(s)):
            if re.search('중단|환수|돌려|불가|취소|불이익|부과|제재|박탈|과태료|벌금',s):return s,'이유가 있을 때와 없을 때를 바꿨어요.'
            continue
        if re.search(_HAS_EXCUSE,flat(s)):continue
        printed=flat(src)
        if re.search('경우|해당|하거나|하면|한때|시에는|한사람|한경우|하는사람|해야|하지않|한뒤',flat(s)) is None:continue
        if not re.search(r'중단|중지|환수|돌려|부과|취소|제재|박탈|불이익|반환|제한|무효|대상|제외|자격|금지|감점|미지급|안돼|못해|없어|끊기|내야|과태료|벌금',s):continue
        if not re.search(r'중단|중지|환수|취소|부과|제재|박탈|불이익|반환|제한|무효|대상|제외|자격|금지|감점|미지급|과태료|벌금|부정|불성실',printed):continue
        verbs=list(re.finditer(r'(?<![0-9가-힣])(?P<count>'+_MEASURE+r')'+action+r'(?=하거나|하면|하는|한|할|해|했|시|이|을|를|이면)',s))
        if len(verbs)!=1:continue
        v=verbs[0]
        if measure(m['count'])!=measure(v['count']):continue
        if '제외' in printed[max(0,printed.find(flat(m[0]))-5):printed.find(flat(m[0]))] or re.search('하지않|예외|대신|상관없이|아니|어떤|무조건|때문|보고|정당|취소하지|못하면|않으면|결석률',flat(s[:v.end()])):continue
        if not m['count'] and printed.count(action)>1:continue
        if len({(x['pre'],x['exc'])for x in matches if x['event']==action})>1:return s,'같은 행동에 붙은 사유가 서로 달라요.'
        if re.match('하지않|하지못|하지말|하거나말거나',flat(s[v.end():])):continue
        intro=m['exc']+' 이유 없이 '
        if m['pre'] and m['pre'] not in s[:v.start()]:
            intro=m['pre']+' 후 '+intro
        pos=v.start()
        if re.fullmatch(r'[\s가-힣]{1,17}에\s+',s[:pos]) and '후' in intro:pos=len(s)-len(s.lstrip())
        return s[:pos]+intro+s[pos:],None
    return s,None

# A shared consequence with a group trigger is easily conflated with
# several successes. Parse the action, head count and result separately.
_UNIT=r'(?:세대|가구|팀|단체|조|가족|기관|업체|학교|기업)'
_APPLY=r'(?:신청|응모|청약|접수|지원|참여|참가)'
_DRAW=r'(?:선정|합격|당첨|선발|채택|수상)'
_SHARED=re.compile(r'(?P<owner>1|한|동일한?|같은)(?P<unit>'+_UNIT+r')(?:에서|당|내에서|내|의|중)?(?P<count>2|두|3|세|4|네|5|다섯)(?:인|명)이상(?:이|은|의사람이)?(?:각각|동시|함께|중복)?(?P<apply>'+_APPLY+r')(?:하여|해서|하고|해|한경우|한뒤|시|하면)(?:그중)?(?:한|1)명(?:이|만)?라도(?P<draw>'+_DRAW+r')(?:될경우|되는경우|할경우|한경우|시|되면|되었을때|된경우)(?:중복'+_APPLY+r'으로|중복'+_APPLY+r'로)?(?:신청자|참가자|해당자|전원|신청건)?(?:모두|전원|전체)(?P<result>부적격|무효|탈락|취소|제외)')
def collective(src,s):
    if not re.search(r'(?:1|한)\s*명(?:이|만)?라도',src)or not re.search(r'모두|전원|전체|다같이',s):return s,None
    facts=set(m.groups()[1:] for m in _SHARED.finditer(flat(src)))
    if len(facts)!=1:return s,None
    unit,count,act,draw,effect=next(iter(facts))
    v=flat(s)
    if effect not in v or not re.search('중복'+draw+'|둘다'+draw+'|여러명이'+draw+'|두명이상(?:이)?'+draw+'|둘이'+draw,v):return s,None
    if unit not in v and not re.search('다같이|전원|신청자',v):return s,None
    # A separately printed subset can be true at the same time. A table
    # might distinguish e.g. "guardians other than X" under a benefit.
    f=flat(src)
    other=re.search(r'(?<![가-힣])([가-힣]{2,12})(?:가\s*아닌|이\s*아닌|\s*외의?|을\s*제외한|를\s*제외한)\s*('+unit+r'(?:원|구성원|소속)(?:이|도|까지)?)(?:\s*((?:같은|동일한)\s*[가-힣]{2,8})에)?\s*중복\s*'+draw,s)
    if other and (not other[3] or flat(other[3]) in f) and re.search(re.escape(other[1])+r'외(?:의)?'+re.escape(other[2])+r'(?:(?:모두|전원|전체)'+effect+r'(?:처리)?)?중복'+draw,f):return s,None
    # No blanket rewrites of unresolved restrictions or negative claims.
    bad='같이 신청한 인원과 한 명만 뽑혀도 생기는 결과를 구분해야 해요.'
    pattern=r'(?:같은|동일한|한|1)\s*'+unit+r'(?:에서|당|에서만|의|에|내에서)?\s*(?:(?P<except>[가-힣]{2,8})(?:가|이)\s*아닌\s*사람(?:까지|도|이|들까지)?)?\s*(?:중복|둘\s*다|여러\s*명이|두\s*명\s*이상이?)\s*'+draw+r'(?:되면|된\s*경우|될\s*경우|되었을\s*때|하면|했을\s*때)\s*(?:에는|에|은|는)?\s*(?:모두|전원)\s*'+effect+r'(?:으로|로)?\s*(?:처리)?(?:돼요|예요|이에요|됩니다|해요|이\s*돼요|됩니다)\.'
    p=re.fullmatch(pattern,s.strip())
    if not p:return s,bad
    if p['except'] and not re.search(r'(?:다만|단,?).{0,78}?'+p['except']+r'(?:는|은|의경우|가|이).{0,50}중복'+act,flat(src)):return s,bad
    counter={'2':'두','3':'세','4':'네','5':'다섯'}.get(count,count)
    event='하'if draw=='수상' else '되'
    result={'부적격':'신청한 사람 모두 자격 요건을 갖추지 못한 것으로 봐요','무효':'모두 무효가 돼요','탈락':'모두 탈락해요','취소':'모두 취소돼요','제외':'모두 제외돼요'}[effect]
    lead=s[:len(s)-len(s.lstrip())]
    return lead+'같은 '+unit+'에서 '+counter+' 명 이상이 '+act+'하고 한 명이라도 '+draw+event+'면 원칙적으로 '+result+'.',None

def proposals(source,t):
    if not re.search(r'사유|이유|(?:1|한)\s*명(?:이|만)?라도',source):return t,[]
    parts=[];issues=[]
    for s in sentences(t):
        a,d=reasons(source,s)
        b,e=collective(source,a)
        if d or e:issues.append(d or e)
        parts.append(b)
    return ''.join(parts),list(dict.fromkeys(issues))
def edits(src,t,refs):
    if not refs or any(r.get('ocr')or r.get('source_quality')or r.get('unresolved_columns')for r in refs):return t
    out,issues=proposals(src,t)
    if issues or out==t or len(out)>550:return t
    # Never replace the exclusion of a subgroup unless its rule can be
    # read on the very same item. Keep the exception next to the trigger.
    for group in re.findall(r'([가-힣]{2,8})(?:가|이)\s*아닌\s*사람',t):
        if out.count(group)>=t.count(group):continue
        if not re.search(group+r'.{1,60}(?:중복|'+_DRAW+'|'+_APPLY+')',out):return t
        if re.search(r'(?:발표일.{1,6}같|같은.{1,4}발표일)',src)and not re.search(r'발표일.{1,6}같|같은.{1,4}발표일',out):return t
        out=re.sub(r'(원칙적으로[^.!?]{1,64}\.)\s*'+group,r'\1 다만 '+group,out,count=1)
    return out
def checks(src,t):
    out,issues=proposals(src,t)
    if out!=t:issues.append('판단에 영향을 주는 사유나 인원 조건이 빠졌어요.')
    return issues
