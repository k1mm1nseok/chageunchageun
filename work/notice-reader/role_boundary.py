"""Check who participates and which side contains an example date.

Only use a directly printed label repeated by a physical line. An address
extension must include the very same quote, precede the field, and survive
inspection with all the previous source addresses. Never infer attendance
from a single unqualified age limit or the name of a course.
"""
import re,datetime
from companion_rules import plain

def tight(s):return ''.join(s.split())
PERSON=r'자녀|아동|어린이|청소년|청년|유아|학생|초등학생|중학생|고등학생|영유아'
# Korean dependent noun modifiers "with a child" vs "the child".
_OWNER=re.compile(r'(?P<age>(?:만\s*)?[1-9]\d{0,2}\s*(?:세|살)\s*(?:이상|이하|미만|초과))\s*(?P<p>'+PERSON+r')(?P<owner>(?:가|이)\s*있는|(?:를|을)\s*둔)\s*(?P<who>사람|분|보호자|학부모|부모)(?P<post>을|를|이|가|은|는|만)(?=\s*(?:대상|참여|정원|참가|수강|신청|교육))')
_FORBID=re.compile('동반|동행|있는가정|있는가구|신청인|신청대상|신청자|가족반|부모반|부모와함께|보호자반|와부모|와보호자|및부모|및보호자|보호자와함께|제외|자녀를둔|자녀가있는|법정대리|불가|예외|아닌|특별|대리신청')
def particle(s,part):
    last=bool((ord(s[-1])-0xac00)%28)
    for pair in ('을를','이가','은는'):
        if part in pair:return pair[0 if last else 1]
    return part

def participant(old,quotes,units):
    hits=list(_OWNER.finditer(old))
    if len(hits)!=1:return
    m=hits[0]
    age,p=tight(m['age']),m['p']
    if re.search('인솔|제외|아닌|불가|아니|신청하는|신청인|신청자|신청대상',tight(old)):return
    raw=' '.join(s['quote']for s in quotes)
    if _FORBID.search(tight(raw)):return
    freq=list(dict.fromkeys(re.findall(r'(?:만)?\d{1,3}(?:세|살)(?:이상|이하|미만|초과)',tight(raw))))
    if freq!=[age]:return
    candidates=[]
    for i,sp in enumerate(quotes):
        v=units[sp['id']]
        if v.get('kind')!='text' or not plain(v):continue
        text=v['text'];src=tight(text)
        if len(src)>360 or _FORBID.search(src) or src.count(age+p)!=1 or sp['quote'] not in text:continue
        if not re.search(r'(?:수강|교육|수업|강습|참가|참여|모집)대상',src):continue
        if not re.search(age+p+r'(?:[）)]|대상)?\d+명',src):continue
        anchors=[]
        for line in v.get('layout_evidence',[]):
            h=tight(line['text'])
            if line.get('parallel_segments')or line.get('reading_order_inferred')or len(h)>72:continue
            if not re.search(r'[(（\[]'+p+r'(?:반|전용|과정|부|대상)[）)\]]$',h):continue
            if src.count(h)!=1 or src.index(h)>=src.index(age+p):continue
            if not any(x in h for x in re.findall('[가-힣]{2,}',old[:m.start()])if x not in ('대상','시민','사람')):continue
            anchors.append(h)
        if len(anchors)==1 and re.search(r'(?:(?:각각|각|따로|별도|나누어|분리)(?:1|한|강좌|수업|참여|수강|교육|운영|참가)|전용)',tight(raw)+anchors[0]):
            candidates.append((i,text))
    if len(candidates)!=1:return
    i,extended=candidates[0]
    new=old[:m.start('owner')]+particle(p,m['post'])+old[m.end():]
    return new,i,extended

# Exact examples provide an additional witness for a category boundary.
# Requiring opposite outcomes at two dates rules out generic before/after
# substitutions, where the cut-off can be inclusive, exclusive or unclear.
_DATE=r"(?<!\d)(?:[’']?\d{2}|(?:19|20)\d{2})[.]\s*\d{1,2}[.]\s*\d{1,2}[.]?"
_EDGE=re.compile('('+_DATE+r')\s+(전|후)에\s+(가입|등록|수령|제출|신청|발급|계약|납부|접수|사망|출생|취업|퇴직|이사|전입|전출|입주|설립|졸업|입학|해지|입사|이용|입금|신고|구매|결제|예매)(?=한|하|된)')
def date(v):
    yr,mo,dy=map(int,re.findall(r'\d+',v))
    return datetime.date(yr+2000 if yr<100 else yr,mo,dy)
def edge(old,quotes,units):
    matches=list(_EDGE.finditer(old))
    if len(matches)!=1:return
    m=matches[0]
    if len({s['page']for s in quotes})>1:return
    if any(not plain(units[s['id']]) or units[s['id']].get('kind')!='text'for s in quotes):return
    d,side,event=m.groups()
    x=tight(d);proof=tight(''.join(s['quote']for s in quotes))
    if proof.count(x+'이'+side+'에'+event)!=1 or proof.count(x)!=2:return
    sample=re.compile(r'(?:예시|보기|예|예제)[):：]?'+re.escape(x)+event+r'(?:→|⇒|->)([가-힣]{2,8})(불가|가능)[,;/]('+_DATE+')'+event+r'(?:→|⇒|->)\1(불가|가능)')
    z=sample.search(proof)
    if not z or z[2]==z[4] or proof.count(z[0])!=1:return
    # Both example fragments must be contiguous in a single original unit.
    if not any(z[0]in tight(units[s['id']]['text'])for s in quotes):return
    try:
        if (date(z[3])-date(d)).days!=(1 if side=='전'else -1):return
    except ValueError:return
    subsequent=tight(old[m.end():])
    a,sep,b=subsequent.partition(z[3])
    if not sep or z[1]not in a or z[1]not in b or len(a)>50 or len(b)>65:return
    def polarity(t):
        return '불가' if re.search('할수없|받을수없|불가|하지못',t)else '가능' if re.search('할수있|받을수있|가능',t)else None
    if polarity(a)!=z[2] or polarity(b)!=z[4] or not b.startswith('에'+event):return
    return old[:m.start(2)]+'또는 그 '+old[m.start(2):],None,None

def apply(rows,units,keys,core):
    log=[]
    for row in rows:
        sp=row.get('spans',[])
        if not sp or any(row.get(k)for k in ('scope_disputed','nav_table','printed_request','row_units','notation_proof','field_witness')):continue
        t=row['text']
        if not (_EDGE.search(t) or _OWNER.search(t)):continue
        if len({s['page']for s in sp})!=1 or any(s.get('reading_origin') or s['id']not in units or not plain(units[s['id']])for s in sp):continue
        for reason,method in [('participant',participant),('dated_example',edge)]:
            proposal=method(t,sp,units)
            if not proposal:continue
            text,i,q=proposal
            support=[dict(i=keys.index(z['id'])+1,q=(q if j==i else z['quote']))for j,z in enumerate(sp)]
            target=dict(role=row['role'],t=text,support=support)
            candidate,why=core.inspect(target,keys,units)
            if why or not candidate or candidate['text']!=text or candidate['role']!=row['role']:continue
            linked=candidate['spans']
            if len(linked)!=len(sp)or any(x['id']!=y['id']or x['ref']!=y['ref']or x['page']!=y['page']or x['quote']not in y['quote']for x,y in zip(sp,linked)):continue
            row.update(text=text,spans=linked)
            log.append(dict(reason=reason,before=t,after=text,ids=[s['id']for s in linked]))
            break
    return log
