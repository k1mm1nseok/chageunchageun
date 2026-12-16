"""Preserve explicit provisional dates. Separate independently timed
channels in the same table note; never split an unlabelled exception."""
import re,datetime
def flat(t):return re.sub(r'\s+','',t)
_DATE=re.compile(r'(?<![\d.])(?P<y>(?:19|20)\d{2})\s*[년./-]\s*(?P<m>\d{1,2})\s*[월./-]\s*(?P<d>\d{1,2})(?!\d)(?:일|[.](?=\s*[(（]))?(?:\s*[(（][월화수목금토일](?:요일)?[)）])?')
def when(m):
    try:return datetime.date(*[int(m[x])for x in ['y','m','d']])
    except ValueError:return
def tentative(source):
    evidence={}
    for line in source.splitlines():
        for match in _DATE.finditer(line):
            day=when(match)
            if not day:continue
            l=flat(line[:match.start()]);r=flat(line[match.end():])
            flag=bool(re.match(r'^[.·]?[（(]?예정(?:[）)]|$|이|[,，.※*])',r)
                      or re.search(r'(?:일정|일자|일|일시|날짜)[(（]예정[)）][:：]$',l)
                      or re.search(r'(?:예정일|예정일시|예정날짜|예정일자)[:：]$',l))
            if re.search('변경전|최초예정|당초|기존|변경후|예정이었|였으나|확정|아님|보류|취소|예정없|[~∼～]',l[-18:]+r[:26]):flag=False
            evidence.setdefault(day,set()).add(flag)
    return {k for k,v in evidence.items()if v=={True}}
def revise(source,text):
    if '예정' not in source:return text,[]
    marks=tentative(source)
    if not marks:return text,[]
    errors=[]
    def alter(m):
        if when(m)not in marks:return m[0]
        tail=flat(text[m.end():])[:17]
        lead=flat(text[:m.start()])[-14:]
        if re.match(r'[.·]?(?:[（(])?예정|[.·]?까지[가-힣]{1,8}예정',tail) or re.search(r'예정(?:일|일시|일자|날짜|인|된)?(?:은|는|이|가)?[:：]?$',lead):return m[0]
        if re.search(r'확정(?:일|일자|인|된)?(?:은|는|이|가)?[:：]?$',lead) or re.match(r'(?:에|이|으로|로|은|는)?확정',tail):
            errors.append('일정이 아직 예정인 날짜를 확정한 날짜로 바꿨어요.');return m[0]
        if re.match('[~∼～]',tail) or lead.endswith(('~','～','∼')):return m[0]
        return m[0]+'(예정)'
    return _DATE.sub(alter,text),errors
def apply(units,t,source):
    if any(x.get('source_quality')or x.get('ocr')or x.get('unresolved_columns')or x.get('diagram_context')for x in units):return t,[]
    return revise(source,t)
def restore(rows,units):
    notes=[]
    for i,row in enumerate(rows,1):
        refs=[units[k] for k in row.get('ids',[]) if k in units]
        source='\n'.join(u.get('text','')for u in refs)
        before=row.get('body','')
        if not before:continue
        new,e=apply(refs,before,source)
        if not e and new!=before:
            row['body']=new
            notes.append(dict(row=i,before=before,after=new))
    return notes
_CLOCK=r'(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d'
_BAND=re.compile(_CLOCK+r'[∼～~\-–]'+_CLOCK)
def channel(v):
    p=flat(v)
    ranges=_BAND.findall(p)
    if len(ranges)!=1 or len(re.findall(_CLOCK,p))!=2:return
    if re.search('다만|[※*]|경우에만|아래|위와|다음|대신|동일|이후|이전|제외|불가|공통|둘다|모두|변경|전화|우편|택배|팩스|방문가능|접수불|함께|추가|단,|또는|이때|경우에도',p):return
    # An online-vulnerable *audience* is not an online submission channel.
    online=bool(re.search(r'홈페이지|누리집|https?://|www\.|온라인(?:으?로|신청|접수)|인터넷(?:신청|접수)',p))
    person=bool(re.search('방문(?:시|신청|접수|등록|제출)|현장(?:접수|신청|등록|제출)|창구(?:접수|신청|등록|제출)',p))
    if online==person:return
    return ('web' if online else 'visit'),ranges[0]
def independent(segments):
    if len(segments)!=2:return False
    left,right=map(channel,segments)
    if not left or not right or left[0]==right[0]or left[1]==right[1]:return False
    for seg in segments:
        if re.search('동시에|제한없이|인정하지|단서|가능한경우|접수자에|실패시|이용시|에따라|상기|앞서',flat(seg)):return False
    return True
def times(t):
    from fact_checks import normalize
    return [(int(h),int(m))for h,m in re.findall(r'(?<!\d)([01]?\d|2[0-3]):([0-5]\d)',normalize(t))]
def association(units,t):
    if not (re.search(r'\d\s*(?:시|:)',t)and re.search(r'\d\s*(?:시|:)',str([s.get('text','')for s in units]))):return []
    found=[]
    for unit in units:
        if unit.get('ocr')or unit.get('source_quality')or unit.get('unresolved_columns'):continue
        for chunk in (unit.get('table_cells')or{}).get('cells',[]) or [unit.get('text','')]:
            vs=re.split(r'(?m)\n\s*(?=[‣•▪∙◦▶⬝❍○●◆])',str(chunk))
            if not independent(vs):continue
            d={channel(v)[0]:tuple(times(v))for v in vs}
            if all(len(q)==2 for q in d.values()) and d not in found:found.append(d)
    if len(found)!=1:return []
    by=found[0]
    for part in re.split(r'(?<=[요다][.?!])\s+|[,，;]\s*(?=(?:방문|현장|창구|온라인|인터넷))|(?:이고|이며|까지고|하고|이지만|고|까지)\s+(?=(?:방문|현장|창구|온라인|인터넷))',t):
        vals=times(part)
        if not vals:continue
        s=flat(part)
        off=bool(re.search('현장|방문|창구|직접오|직접가',s))
        on=bool(re.search(r'홈페이지|누리집|https?://|www\.|온라인|인터넷(?!이용이어려|사용이어려|취약|을쓰기어려|을이용하기어려|사용하기어려|이용이어렵|을쓸수없는|을못)',s))
        if on and off and (len(vals)<4 or re.search('모두|같은|똑같|공통',s)):
            return ['방문과 인터넷으로 신청할 수 있는 시간이 달라요. 방법마다 시각을 구분해야 해요.']
        if on==off:continue
        own=by['web' if on else 'visit']
        other=by['visit' if on else 'web']
        if set(vals)&(set(other)-set(own)) or (tuple(vals)==tuple(reversed(own)) and own[0]!=own[1]):
            return ['온라인과 방문 중 어느 방법에 해당하는 시간인지 확인해야 해요.']
    return []
