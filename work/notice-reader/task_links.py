"""Complete an action while keeping the same subject and the same proof.

Instead of appending an entire approval to a short guide, align the two
verified readings on one address and carry over the exact required operand.
A link/ID never comes from a similar document, the glossary or an example.
"""
from collections import defaultdict
import re
def flat(t):return re.sub(r'\s+','',t)
def split(t):return re.split(r'(?<=[요다죠음]\.)\s+',t)
_EXCLUDE=('missing_explanation','coverage_warning','confirmation','checks','meaning_uncertainty',
          'source_facts','details','context_ids','typed')
def approved(result,units,index):
    """A row with context, a scan warning or a second parent is not portable."""
    out=defaultdict(list)
    for item in result.get('items',[]):
        for c in item.get('clauses',[]):
            if c.get('state')!='generated'or any(c.get(f)for f in _EXCLUDE):continue
            ids=c.get('fact_ids')or[]
            if not ids or not all(k in units for k in ids):continue
            parents={units[k].get('parent_id')or k for k in ids}
            if len(parents)!=1:continue
            k=next(iter(parents))
            if k not in index or k not in ids:continue
            u=units[k];ref=u.get('source');ps=result.get('passages',{})
            if set(c.get('sources',[]))!={ref}or ref not in ps:continue
            if any(ps[ref].get(f)for f in ('unreadable_page','incomplete_extraction','extraction_warnings')):continue
            if any(u.get(f)for f in ('diagram_context','unresolved_columns','column','source_quality','ocr','parent_id')):continue
            if c.get('table_rows')and (len(c['table_rows'])!=1 or not u.get('table_cells')):continue
            raw=flat(u.get('text',''))
            if not raw or len(raw)>2150:continue
            if any(flat(units[z].get('text',''))not in raw for z in ids if z!=k):continue
            ev=flat(c.get('unit_evidence',''))
            if ev!=raw and ev!=raw+''.join(flat(units[z]['text'])for z in ids if z!=k):
                if not ev.startswith(raw):continue
                # The evidence exporter repeats a printed caption and a
                # parenthesised condition. Require both as exact subspans.
                proof=re.sub('[:：]','',raw)
                ctx=c['unit_evidence'].strip().splitlines()[len(u['text'].strip().splitlines()):]
                if not ctx or any(re.sub('[:：]','',flat(line))not in proof for line in ctx):continue
            t=c.get('text','').strip()
            if not t or len(t)>1300 or re.search('확인되지 않|원문 확인|직접 확인이 필요|근거가 없|어느 쪽인지|알 수 없',t):continue
            if t not in out[k]:out[k].append(t)
    return out

_URL=re.compile(r'(?<![a-zA-Z0-9@._/-])(?:https?://|www\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:/[A-Za-z0-9_/.~-]*)?(?![A-Za-z0-9/?&#=+%._-])',re.I)
_SIGNIN=re.compile(r'(?:로그인\s*[(（]\s*(?P<post>수험번호|학번|사번|교번|접수번호|신청번호|응시번호|발급번호|회원번호|사용자번호)\s*[)）]|(?P<pre>수험번호|학번|사번|교번|접수번호|신청번호|응시번호|발급번호|회원번호|사용자번호)\s*(?:으)?로\s*(?:로그인|접속))')
_DO=r'신청|응모|제출|접수|참가|출품|등록|예약|올려|업로드|입력|청약|신고'
_UNSAFE=r'허위|스미싱|사기|피싱|도용|예시|예제|위장|위조|문자메시지|위험|의심|개인별링크|악성|금지|접속하지|주의요망'
def login(t,src,body,alltext):
    if t.count('로그인')!=1 or re.search(_UNSAFE,flat(src)):return
    fields={m['post']or m['pre']for m in _SIGNIN.finditer(src)}
    if len(fields)!=1:return
    key=next(iter(fields))
    if key in alltext:return
    if re.search(r'비밀번호|패스워드|주민등록번호|비회원|신입생은|재학생은|말고|대신|또는|이외|제외|예외|학번이없|다른아이디',flat(src)):return
    if not re.search(key+'(?:으)?로로그인',flat(body)):return
    if not re.search(r'(?<![가-힣])로그인(?:해|하|한|을|하세요|→|\s|[,.])',t):return
    if re.search(r'번호로|인증서로|아이디로|계정으로|로그인이|없이|하지|필요없|경우에만|신규가입|가입하거나|[0-9]자리',flat(t)):return
    from ko_particles import particle
    return t.replace('로그인',key+particle(key,'으로')+' 로그인',1)
def portal(t,src,body,alltext):
    if re.search(_UNSAFE,flat(src))or not re.search(_DO,t):return
    links=set(_URL.findall(src))
    if len(links)!=1 or _URL.search(t):return
    link=next(iter(links))
    if link not in body or link in alltext or len(link)>90:return
    if re.search('개인정보|비밀번호|@|이메일로만|우편으로만|수강료환불',flat(src)):return
    if not re.search(r'(?:신청|응모|출품|신고|접수|제출|참가|예약|등록|청약)(?:방법|하는곳|처|홈페이지|사이트|링크)|(?:온라인|누리집|홈페이지|사이트)(?:으로|에서|를통해|을통해)?(?:신청|응모|접수|제출|신고|입력|등록)',flat(src)):return
    noun='홈페이지|누리집|사이트|신청 페이지|예약 페이지|신청 화면'
    if len(re.findall(noun,t))!=1:return
    if not re.search(r'(?:홈페이지|누리집|사이트|온라인|홈피|포털|접수처|신청처|신청방법)[(（:：]?(?:주소[:：]?)?'+re.escape(link),flat(src)):return
    if re.search(r'홈페이지|사이트|누리집|온라인|포털',body)and not re.search('방문해서만|우편으로만|접수하지|접수할수없|신청할수없',flat(t)):
        return re.sub(noun,lambda m:m.group(0)+'('+link+')',t,count=1)

def enrol(t,src,body,alltext):
    if re.search('회원가입|회원으로가입|가입한뒤|아이디를만',flat(alltext))or not re.search('신청|접수|가입|등록',t):return
    if not re.search(r'회원가입(?:및|과|후|하고|뒤|하고나서|한다음|완료|을한후|이|은|을|을해야|필수)',flat(src)):return
    if re.search('없이|비회원|제외|선택|해당자|생략|기존회원|이미가입|접수한뒤|신청한뒤',flat(src)):return
    options=[z for z in split(body)if '회원가입'in flat(z) and re.search('해야|하세요|필수',z)
             and len(z)<=95 and re.search(r'신청|접수|등록',z)]
    if len(options)!=1:return
    candidate=options[0]
    sites=re.findall(r'[(（]([가-힣A-Za-z][가-힣A-Za-z0-9]{1,18})[)）]',candidate)
    if not any(w and w in t and w in src for w in sites):
        names={z[0]for z in re.finditer(r'[가-힣A-Za-z0-9]{2,20}(?:포털|포탈|누리집|사이트|센터|홈페이지)',candidate)}
        if not any(w in t and w in src for w in names):return
    if re.search('하지|취소|아니|다만|문의|해당|별도로|확인되지|(?:제\\d+조)|^[그이] |^위 |^및 |^또한|^따라서|경우|대신',candidate):return
    for word in sites:
        if word not in t or word not in src:continue
        point=re.search(re.escape(word)+r'(?:에서|에|로|을 통해|를 통해|를 이용해)?\s*(?=(?:사업\s*)?(?:온라인\s*)?(?:등록|신청|접수))',t)
        if point and re.search(r'회원가입(?:한 뒤|을 하고|하고|을 한 뒤)',candidate):
            if re.search('신청 전에|신청 전|신청보다 먼저',candidate):continue
            if re.search('회원가입(?:및|과)',flat(src)):
                if re.match('온라인 신청(?:도|을)',t[point.end():]):
                    return t[:point.start()]+word+'에서 회원가입과 '+t[point.end():]
                continue
            return t[:point.start()]+word+'에 회원가입한 뒤 '+t[point.end():]
    # A second mention of the same mandatory registration distracts
    # from the first prerequisite and implies a third action.
    for w in sites:
        if w not in t or w not in src or not re.search('회원가입(?:및|과)',flat(src)):continue
        marker=re.search(re.escape(w)+r'(?:에서도|에도)\s*((?:사업 |온라인 )?신청을 등록해야 해요\.)',t)
        if marker and t.count(w)==1 and '회원가입하고'in candidate:
            return t[:marker.start()]+w+'에 회원가입하고 '+marker[1]+t[marker.end():]
    return candidate+' '+t

def bind(result,valid,units,keys,core):
    index={k:i for i,k in enumerate(keys,1)}
    candidates=approved(result,units,index)
    if not candidates:return []
    audits=[]
    rendered=' '.join(r['text']for r in valid if not r.get('when_needed'))
    for row in valid:
        if row.get('when_needed')or row.get('calendar_rows')or row.get('source_note'):continue
        if row.get('role')in {'문의','선정 이후','결과'}:continue
        supports=[dict(i=index[z['id']],q=z['quote'])for z in row['spans'] if z.get('id')in index]
        if len(supports)!=len(row['spans']):continue
        import prerequisites as p
        for extend in (login,portal,enrol,p.choices,p.dim,p.standing,p.advance,p.worksheet):
            if row['role']=='선정 방법' and extend!=p.advance:continue
            choices={}
            for sp in row['spans']:
                paragraph=sp['id'];raw=sp['quote']
                for body in candidates.get(paragraph,[]):
                    t=extend(row['text'],raw,body,rendered)
                    if t and t!=row['text']:choices[t]=paragraph
            if len(choices)!=1:continue
            t,k=next(iter(choices.items()))
            if len(t)>480:continue
            accepted,errs=core.inspect(dict(role=row['role'],t=t,support=supports),keys,units)
            if not accepted or errs or accepted['text']!=t:continue
            if [(z['id'],z['quote'])for z in accepted['spans']]!=[(z['id'],z['quote'])for z in row['spans']]:continue
            audits.append(dict(address=k,method=extend.__name__,before=row['text'],after=t))
            row['text']=t;rendered+=' '+t
    return audits
