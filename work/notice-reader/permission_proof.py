"""Pair each positive or negative action with the object or channel.

Comparison features only. A pair is inferred solely from explicit labels
in the same passage. An isolated 'available' elsewhere never cancels a
contradiction. No polarity or modality changes are made to display text.
"""
import re
def flat(t):return re.sub(r'\s+','',t)
_MOD=r'(?:[Pp][Cc]|모바일|휴대폰|스마트폰|컴퓨터|온라인|방문|전화|우편|이메일|팩스|현장)'
_VERB=r'(?:신청|예약|등록|접수|제출|납부|이용|발급|송부|참여|결제|열람)'
_PANEL=re.compile(r'('+_VERB+r')(?:방법|경로|가능여부|수단|방식)?[:：]?[（(]?('+_MOD+r')[:：]?([oO○◯〇xX×✕])[,/·ㆍ|]('+_MOD+r')[:：]?([oO○◯〇xX×✕])(?=[）),，·\s]|$|[가-힣])')
def channels(source,body):
    a,b=flat(source),flat(body)
    matches=list(_PANEL.finditer(a))
    if len(matches)!=1:return {},[]
    verb,m1,v1,m2,v2=matches[0].groups()
    if m1==m2:return {},[]
    points={x:s in 'oO○◯〇'for x,s in [(m1,v1),(m2,v2)]}
    if len(set(points.values()))<2:return {},[]
    explicit=[]
    for mode,can in points.items():
        for m in re.finditer(re.escape(mode)+r'(?:으로|로|에서는|에서도|에서|은|는|도|만|의|로는|으로는){0,2}(?:'+verb+r')?(?:을|를|이|가|은|는)?(?:하실|할|받을|할수|하실수|될수)?(?:수)?(?:는|가)?(불가(?!피)|안돼|없|못[해하]|가능|있)',b):
            if m[1]=='가능' and re.match('하지않|한것은아니|하진않',b[m.end():]):continue
            if (m[1]in ('가능','있'))!=can:return {},['표에 표시된 신청 방법의 가능 여부가 서로 바뀌었어요.']
            explicit.append((mode,can))
    if not explicit:return {},[]
    # Retain both sides of the printed contrast, including an implicit
    # action name printed only once before the pair.
    return {(verb,k):v for k,v in points.items()},[]
def payments(src,t):
    if not re.search(r'납부(?:기간|금액|시간|방법|기한|가능|불가)',flat(src)):return t
    if re.search(r'서류|증명서|제출|신고서|신청서|신고기한|원서|의견|신분증|과제|문서|소리|사진|이름',flat(t)):return t
    return re.sub(r'(?<![가-힣])낼\s*수(?:는|가)?\s*(?=없|있)',r'납부할 수 ',t)
def benefit(src,t):
    # An explicit exclusion based on an earlier benefit. The phrase
    # between the start of the printed line and received must occur in
    # that order. In particular, a different programme is not evidence.
    if not re.search(r'신청자격|신청가능',flat(src)):return False
    def equivalent(v):
        return flat(v).replace('타지원','다른지원')
    for line in src.splitlines():
        m=re.fullmatch(r'[\s•※◦◆○▶*\-]*([가-힣 ·ㆍ]{6,65}(?:지원|급여|지원금|혜택))(?:을|를)\s*(?:이미\s*)?받은\s*경우\s*제외[. ]*',line)
        if not m:continue
        lead=equivalent(m[1])
        if re.search('미수급|중복분|횟수|금액|차감|기간|부분|이상|미만|정산',lead):continue
        if re.search(re.escape(lead)+r'(?:을|를)(?:이미)?(?:받았다면|받은경우(?:에는|는)?|받았으면)신청할수(?:는)?없',equivalent(t)):
            return True
    return False
def _marks(t):
    return set(re.findall(r'[가-힣]{2,20}',t))
def explicit_columns(src,text):
    # Both headers must be present, with separate, unambiguous nouns.
    # A "반납할 수 있어요" or a similarly explicit verb names the
    # allowed operation under the positive heading.
    a,b=flat(src),flat(text)
    rows=re.split(r'(?m)^(?=\s*(?:이용|사용|입장|반입|신청|접수)\s*(?:불가|가능))',src)
    if len(rows)!=3:return {},[]
    p=re.match(r'^(이용|사용|입장|반입|신청|접수)가능[가-힣/]{0,16}[:：](.*)',flat(rows[1]))
    q=re.match(r'^(이용|사용|입장|반입|신청|접수)불가[가-힣/]{0,16}[:：](.*)',flat(rows[2]))
    if not p or not q or p[1]!=q[1]:return {},[]
    verb=p[1]
    if re.search('다만|제외|예외|에게만|경우|대신|만가능|불가|할수없|아니|하지만',p[2]):return {},[]
    # Reject a reversed object even if BOTH positive and negative action
    # words are still in the answer. A repeated generic noun is no proof.
    good,bad=p[2],q[2].split('-',1)[0]
    pieces=re.split(r'(?<=[다요][.!?])\s+|[,，]\s*(?=[가-힣]{2,12}(?:은|는) )|(?<=지만)[,，]?\s+',text)
    marks=set()
    for piece in pieces:
        s=flat(piece)
        if not s:continue
        for v,truth in [(good,True),(bad,False)]:
            other=bad if truth else good
            nouns=[n for n in _marks(re.sub(r'(?:정상)?(?:이용|가능|불가|서비스|시설|입장|사용|신청|접수|반입)',' ',v)) if n not in other and n not in ('이용가능','포함','정상','있는','없는','제한','단체','전체','화요일','월요일','위치','가능한','경우') and len(n)>=3]
            matching=[n for n in nouns if n in s]
            if not matching:continue
            # The answer may use a different printed verb as its own
            # predicate (e.g. transport, return, sale). Never infer from
            # a word sharing one character or a generic "할 수 있다".
            action=re.search(verb+r'(?:은|는|을|를|이|가|도)?(?:할|될|하실|하실수|할수)?(?:는|가)?(없|있|불가|가능)',s)
            if not action and truth:
                action=re.search(r'(?:반납|대출|출입|입장|신청|수강|참가|예약|접수|발급|지원|판매|구매|제출|등록)(?:은|는|을|를|이|가)?할수(?:는)?(있|없)',s)
                if action and action[0][:2]not in good:action=None
            if not action:continue
            if re.search(r'지않|아니|경우|만약|안되|이외|제외|넘기면|못해',s):continue
            if (action[1]in ('있','가능'))!=truth:
                return {},['가능한 것과 할 수 없는 것의 항목이 뒤바뀌었어요.']
            marks.add(truth)
    if marks=={True,False}:return {(verb,''):marks},[]
    return {},[]
def roles(source,body,source_modes,claim_modes):
    import route_options
    conflict=route_options.modes(source,body,source_modes,claim_modes)
    if conflict:return conflict
    indicated,conflict=channels(source,body)
    if conflict:return conflict
    for (verb,mode),positive in indicated.items():
        source_modes[verb,{'인터넷':'온라인'}.get(mode,mode)].add(positive)
    if benefit(source,body):source_modes['신청',''].add(False)
    import column_permissions
    for matching in (column_permissions.roles,column_permissions.paired):
        verified,conflict=matching(source,body)
        if conflict:return conflict
        for key in verified:
            if source_modes.get(key)=={True,False} and not claim_modes[key]-{True,False}:claim_modes[key]|={True,False}
    evidenced,conflict=explicit_columns(source,body)
    for key,labels in evidenced.items():claim_modes[key]|=labels
    return conflict
