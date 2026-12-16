"""Keep separate the actor, the act, its constraints and the channel.
A rule can request a fresh citation or stop a contradicted assertion.
It never authorises a claim and never derives a person's eligibility.
"""
import re
def flat(s):
    return re.sub(r'\s+','',s)
def parts(s):
    return [p for v in re.split(r'(?<=[다요음함])[.!?]\s+|[。\n]',s) if (p:=flat(v))]
def restriction_source(s):
    # Embedded nouns such as payment of wages and pension payments are
    # not a ban. Do not match inside an unrelated word in an address.
    return re.sub(r'(?<=금)지(?=급)','_지',s)
def negative(s):
    return bool(re.search(r'않|없|못|금지|뺀|빼|안\s*돼|안\s*되|제외|말아|마세요|불가|아니|아닌|지\s*말(?:고|아|도록|면|라|기|아야)|지\s*마(?:시|셔)',s))
def proves_scope(a,b):
    """Positive necessity may preserve 'only if'. Require an equivalent
    predicate with an anchored controller. All independent tests still run.
    """
    src,t=flat(a),flat(b)
    from clause_links import guards_variable
    from condition_links import matched_subject_date
    from closing_event import proved
    if guards_variable(a,b) or matched_subject_date(a,b) or proved(a,b):return True
    if re.search(r'다만|특례',src):return False
    if re.search('불가|제외|금지',src) and re.search('아니[에고며]|아닌|아닙|되지말|지말고|지마세',t):
        return True
    if re.search('에한하여|경우에만|에한함|에한해',src):
        for k in ['도착','수신','입금','접수','제출','발급','등록','신고','확인','신청','완료','납부','결제','신청완료','인증']:
            if not re.search(k+r'(?:한|된|이완료된|완료된)(?:[가-힣]{0,8}에한하|경우에만|[가-힣]{0,8}에한해)',src):continue
            if not re.search(k+r'(?:해|돼|되어|하여)야(?:만|하|돼|해|인정|접수|등록|신청|제출|확인|가능|유효|받)',t):continue
            required=['기한','시간','기간','시각','마감','당일','소인','도착','수신','까지','본인','신청인','직접','원본']
            def cues(s):
                req={q for q in required if q in s}
                if req&{'기한','시간','기간','시각','마감','까지'}:
                    req-=set(required[:5]+['까지']);req.add('기한')
                return req
            if cues(src)<=cues(t) and not re.search('아니어도|않아도|안해도|상관없',t):
                return True
    # A lower or upper bound with a plain mandatory instruction.
    m=re.search(r'단[,，]([가-힣]{2,12})(이상|이하|미만|초과).{0,6}(?:필수|必|의무)(?:[.)]|$)',src)
    if m and m[1]+m[2] in t and re.search(m[1]+m[2]+r'(?:이[어여]야|을내야|으로|을지급|지급|을줘야)',t):
        return True
    if re.search('단[,，]',src) and re.search('필수|만|여야|어야|해야|이어야',t):
        req=re.findall(r'단[,，](?:[가-힣]{0,8})?([가-힣]{2,12}(?:용|한함))必',src)
        if req and all(q in t for q in req) and re.search('해야|여야|만가능|필요|필수|만돼',t):return True
    return False

# Positive alternatives must be assigned to the corresponding office.
CHANNELS={'인터넷':'온라인','온라인':'온라인','누리집':'온라인','홈페이지':'온라인',
          '방문':'방문','찾아가':'방문','창구':'방문','우편':'우편','등기':'우편','등기우편':'우편',
          '전자우편':'이메일','이메일':'이메일','팩스':'팩스','전화':'전화'}
ROUTE=r'(?:등기우편|전자우편|이메일|인터넷|온라인|방문|우편|팩스|전화)'
PAIR=re.compile(r'(?:(?P<owner>[가-힣]{2,12})\s*[-–—:：]\s*)?(?P<a>'+ROUTE+r')\s*(?:/|／|또는|혹은|및|,|ㆍ|·)\s*(?P<b>'+ROUTE+r')(?=\s*(?:신청|접수|제출|예약|발급|신고|등록|결제|납부))')
def channels(s):
    return {CHANNELS[x] for x in re.findall('|'.join(sorted(CHANNELS,key=len,reverse=True)),flat(s))}
def route_conflict(s,t):
    for m in PAIR.finditer(s):
        if re.match('.{0,4}(?:제외|불가|금지|금함)',s[m.end():]):continue
        owner=m['owner']
        scoped=bool(owner and re.search(r'(?:센터|기관|협회|은행|청|처|조합|지점|대학|사업소|공단|보험사)$',owner))
        if scoped and owner not in flat(t):continue
        pair={CHANNELS[m['a']],CHANNELS[m['b']]}
        observed=channels(t)
        if len(pair)<2 or not observed&pair or not re.search('신청|접수|예약|발급|제출|신고|등록|납부|결제',t):continue
        # A location or requirement specific to one option is not an
        # assertion that only this channel is available.
        if not pair<=observed and (scoped or re.search('으로만|에서만|접수는|방법은|접수예|만가능',flat(t))):
            if not re.search('경우|할때|라면|하실때|이용시|신청시|하려면',flat(t)):
                return True
            if scoped and re.search(re.escape(owner)+r'.{0,12}(?:접수예|으로만|에서만|만가능)',flat(t)):return True
    return False

def mandatory_topic(s,t):
    # A heading or list pointing to a detailed rule does not itself order
    # the reader to conduct an optional activity. Even under "obligations",
    # a noun may merely name a regulated topic.
    src=flat(s)
    if not re.search(r'지침|유의사항|의무사항|준수사항|주의사항|세부내용|규정|안내사항|제한사항|관리기준',src):return
    for action in re.findall(r'(?:^|\n)\s*(?:[가-힣0-9]+[.)]\s*|[✔□※●◦*–-]\s*)?([^\n]{2,40})\s*(?=\n|$)',s):
        ident=flat(action).rstrip('.')
        m=re.search(r'(판매|대여|대관|배포|사용|취소|환불|운행|입장|촬영|게시|운영|공연|대출|예약|홍보|개최)(?:등|시|관련|에관한사항)?$',ident)
        if not m:continue
        k=m[1]
        if re.search(k+r'(?:해야|하여야|필수|할것|의무|하여주시|하셔야|이필요|하는것을원칙)',src):continue
        if re.search(k+r'(?:(?:와|과|및|,|·)(?:(?!지침|규정|기준|준수|수칙|관련|따라|에관한|주의|대해|경우|여부|할때|하려면|알아봐|확인|한다면)[가-힣,·]){1,18})?(?:을|를|도|을반드시|를반드시)?(?:해(?:야|주세요)|하세|하셔야|이필수|가필수|가의무|을해야|해야)',flat(t)):
            return k
def form_errors(s,t):
    a,b=flat(s),flat(t)
    failures=[]
    if re.search('귀하|귀중',a) and re.search('(?:수신처|받는사람|받는곳|받는기관|수신자|수신인).{0,25}(?:써|쓰세|적|기재|입력)',b):
        if not re.search(r'(?:수신처|받는사람|받는기관|받는곳|수신인|수신자).{0,24}(?:적|기재|입력|작성)',a):
            failures.append('인쇄된 받는 사람을 신청자가 기입한다고 단정할 근거가 없어요.')
    if '영문' in a and '영문' in b and re.search('영문(?:신청서|으로신청|신청을|으로발급|으로받).{0,10}(?:만|경우)',b):
        c=re.sub('영문(?:성명|이름)(?:\\(법인명\\))?','',b)
        if ('영문성명'in a or '영문이름'in a) and re.search(r'(?:한글(?:명|이름)|민원사항|한글성명|성명|이름).{0,20}(?:적|기재|써|씁|쓰|작성)',c):
            failures.append('영문으로 발급할 때만 쓰는 칸과 항상 쓰는 칸을 구분해야 해요.')
    return failures
def errors(s,t):
    import binding_facts
    import applied_limits
    out=form_errors(s,t)+binding_facts.scalar_errors(s,t)+applied_limits.advice(s,t)
    if route_conflict(s,t):
        out.append('같은 곳에 접수할 수 있는 방법 중 일부가 빠졌어요. 기관마다 허용한 방법을 구분해요.')
    topic=mandatory_topic(s,t)
    if topic:
        out.append('항목 이름만으로 '+topic+' 행동이 의무라고 판단할 수 없어요. 관련 지침에 따라야 하는 것과 구분해요.')
    return out

_BARRIER=r'(?:출입|통행|접근|진입|입장|통과|운행|이동|주차)'
def enforced_barrier(source,sentence):
    """A physical closure can express a ban on the identical action.
    Do not match prevention of a different event, passive warnings,
    suggestions, or a denial of the very same barrier."""
    a=flat(source);b=flat(sentence)
    if '금지' not in a or not ('막' in b or '통제' in b or '차단'in b):return False
    hits=re.findall('('+_BARRIER+')금지',a)
    if len(hits)!=1 or not len(re.findall(r'금지|제외|불가(?!피)|한함',a))==1:return False
    act=hits[0]
    if re.search(act+r'(?:은|는|이|가|을|를)?(?:가능|허용|해도|할수있)',b):return False
    return bool(re.search(act+r'(?:은|는|이|가|을|를)?(?:막(?:아야해요|아야합니다|으세요|아요|습니다)|(?:통제|차단)(?:하세요|해요|해야해요|해야합니다|합니다))(?=[.!?]|$)',b))

def restricted_heading(source,sentence):
    """A form heading can offer a ban OR a restriction. Require the
    restriction to be stated independently in the operative provision,
    on the same named location. Never infer a total closure."""
    s=flat(source);t=flat(sentence)
    label=re.search(r'(?:금지또는제한|제한또는금지)(?:의)?(?:대상|장소)([가-힣a-zA-Z0-9·ㆍ()\-]{2,38}?)구간',s)
    if not label or s.count('금지')!=1 or re.search('제외|불가(?!피)|예외|면제|해제|무관|허용|아니|아닌|가능|제한하지|제한없',s):return False
    subject=label[1]
    if subject not in t or subject not in s[label.end():]:return False
    if re.search('해제|제외|금지|차단|허용|가능|할수있|하세요|전면|모두|모든|아니|않|막아|불가|해도|지마',t):return False
    hits=re.findall('('+_BARRIER+r')(?:의|을|를)?제한(?!을?해제|하지|하지않|없|하지마)',s[label.end():])
    if len(set(hits))!=1:return False
    act=hits[0]
    if any(z!=act for z in re.findall('('+_BARRIER+r')(?:이|가|을|를)?제한',t)):return False
    return bool(re.search(act+r'(?:은|는|이|가|을|를)?제한(?:돼요|됩니다|해요|합니다|하고|하여|하며|되며|되고)(?=[.,]|우회|$)',t))
