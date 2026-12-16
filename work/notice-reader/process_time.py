"""A time window named after the last step is not a window for joining
the site, logging in, preparing the file, or any other preliminary step.
Require a printed sequence, a unique posted period, an exact range
match and the same two verbs. Only move the intact time expression.
"""
import re
_EVENT=r'회원가입|로그인|본인확인|본인인증|인증|인증서발급|회원등록|수강신청|사전등록|방문예약|사전예약|가입|접속|등록|신청|대여|이용|제출|접수|예약|접종|입금|납부|결제|갱신|수강|교육|수령|발급|동의|출력|확인|업로드|첨부|작성|구입|신고|신청서작성|제출서류등록'
_HINT=re.compile(r'('+_EVENT+')(?:가능)?(?:기간|일정|기한|마감일?)[:：]?(?!내|중|이전|전)')
_VERB=re.compile(_EVENT)
_ARROW=re.compile(r'→|➔|▶|⇒|⟶|➜|➝|➡|->')
_DATE=r'(?:(?:19|20)\d{2}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일(?:\s*[(][월화수목금토일](?:요일)?[)])?'
_MOVE=re.compile(r'(?<![0-9년월일])(?P<period>'+_DATE+r'\s*부터\s*'+_DATE+r'\s*까지)\s+(?P<first>[^.。!?0-9]{0,40}?(?P<verb>'+_EVENT+r')\s*(?:을|를)?\s*(?:한\s*(?:후|뒤|다음)|하고\s*(?:난\s*)?나서|을\s*마친\s*(?:뒤|후))[,，]?\s+)(?P<end>[^.。!?\n]{2,126})')
_NO=re.compile(r'이전|이후|앞서|[0-9]|달리|각각|게되면|포함|모두|하더라도|중에서|선택|먼저|때부터|동안|만[은이]|전에|부터|까지만|또는|하지않|있으면|하는경우|일때|하는사람')
def flat(t):return ''.join(t.split())
def stages(refs):
    ranges=[];chains=[]
    for n,v in enumerate(refs):
        s=flat(v)
        if not s or len(s)>490:continue
        if _ARROW.search(s):
            parts=_ARROW.split(s)
            if not 2<=len(parts)<=12:continue
            if re.search('또는|다만|취소|일정|반려|불가|선택|[~%]|신청과정에서',s):continue
            steps=[]
            for step in parts:
                suffix=re.split('방법|절차|순서|[：:]',step)[-1]
                acts=_VERB.findall(suffix)
                if acts:steps.append(acts[-1])
            if len(steps)>1 and len(set(steps))==len(steps):chains.append((n,steps))
        if not re.search(r'\d',s):continue
        for m in _HINT.finditer(s):
            if '신청및' in s[:m.start()] or re.search('및$|[·ㆍ,/&]$|겸$|하고$|과$|와$',s[:m.start()]):continue
            ranges.append((n,m[1],s[m.end():]))
    for j,event,period in ranges:
        for i,seq in chains:
            if i==j or abs(i-j)>3 or event!=seq[-1]:continue
            if any(k!=j and prev in seq and abs(k-i)<=4 for k,prev,v in ranges):continue
            yield (i,j,seq,period)

def calendar(window):
    from fact_checks import normalize
    s=flat(normalize(window))
    s=re.sub(r'\([월화수목금토일](요일)?\)','',s)
    return [m[0]for m in re.finditer(r'(?:(?:19|20)\d{2}년)?\d{1,2}월\d{1,2}일',s)]
def bind(refs,text):
    if not('부터'in text and '까지'in text and any(_ARROW.search(v) for v in refs)):return text
    moves=list(_MOVE.finditer(text))
    if len(moves)!=1:return text
    m=moves[0];before=m['verb'];tail=flat(m['end'])
    if _NO.search(flat(m['first']))or _NO.search(tail)or re.search(r'한해|당시|대상|중에|만약|가입일',tail):return text
    links=list(stages(refs))
    if len(links)!=1:return text
    _,_,steps,period=links[0]
    target=steps[-1]
    if before not in steps[:-1]or before in target or target in before:return text
    if target in flat(m['first'])or before in tail:return text
    if not re.search(target+r'.{0,24}(?:해야|하세요|마치|마쳐|마치세|해주세요|할수|하세|받으세|끝내)',tail):return text
    if re.search(r'(?:까지|내|전에|부터|이미|했으면|했거나|해야|사전|선결|동시)[, ]*$',text[:m.start()]):return text
    if not re.search('[~∼～-]|부터',period)or re.search(r'제외|조기|[0-9]시|[0-9]:|다만|이전|이후|마감|연장|[0-9]분',period):return text
    dates=calendar(m['period'])
    if len(dates)!=2 or calendar(period)!=dates:return text
    # Keep punctuation, names, units, politeness and order of actions.
    # No inference about when the preliminary step *may* be performed.
    return text[:m.start()]+m['first']+m['period']+' '+text[m.start('end'):]
def table(labels):
    idx=list(labels)
    if not any(_ARROW.search(s)for s in labels.values()):return []
    return [dict(순서=idx[i],기간=idx[j],해당단계=seq[-1])for i,j,seq,t in stages(list(labels.values()))
            if len(calendar(t))in (1,2) and abs(idx[i]-idx[j])<=3][:8]
