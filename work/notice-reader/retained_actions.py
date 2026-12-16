"""Account for proposed actions when a later change displaced their facts.

An address, an edit or a duplicate flag does not establish coverage. Keep
local, immutable candidate text separately from the visible explanation.
A fresh selection may nominate the original string, never publish it.
Existing source check and independent reviewer have the last word.
"""
import re,hashlib,json
from collections import Counter
import added_value as av
from reader_intent import event_staff
from service import obj
def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def flat(s):return ''.join(s.split())
_NO_BEGIN=re.compile('^(?:이때|또한|또는|같은 경우|다만|아래|그중|그 외|그 밖|이 경우|이 날짜|이 기간|이 금액|그 후|그리고|단[, ]|위의|이 서류|위와|첫째|이 중|이렇게|이후에는|예를 들어)')
_OP=re.compile(r'(?:부터|까지|하셔야|해야|않으면|경우에만|이후에만|이내|미만|초과|이상|이하|기준|필요|한도|기한|대상|자격|가능|해당|거주|살고|예외|제외|납부|면제|제한|먼저|신청|방문|의무|서명|금지|등록|준비|접수|따라|주세요|세요|해야|안돼|수없|제출|대신|반납|주민등록|지켜|갖고|약속)')
_AVOID=re.compile('예를들|예시|특별히|노력할|최선을|보도자료|안내책자|추진할|도모하|업무협약|이번사업|기관의입장|보도시점|공지드립니다|보다자세|언론|배포일시|보도시각|담당팀장|담당부서장|세부내용은')
_HARD=re.compile(r'(?:제외|면제|선착순|취소|직접|이전|금지|무효|기준|신청일|기한|서명|신분증|필수|반드시|때만|경우에만|소득|한도|거주|대신|대리|제한|납부|기간|받지못|안돼|아니|않으면|제출|기산|마감|준비물|반납|환불|신청할수|할수없|하지마|받을수없|증명서|원본|한해|제출처)')
_CLOCK=re.compile(r'\d{1,2}:\d{2}|\d{1,2}시(?:\d{1,2}분)?')
def imprint(ids,labels):
    return digest([(i,labels[i])for i in ids])
def seal(row,labels):
    return digest([row['n'],row['role'],row['t'],imprint(row['ids'],labels),row['first'],row['issues']])
def store(result,targets,book,v):
    """No source text outside the current document is ever eligible."""
    labels=book.labels
    if not isinstance(labels,dict) or not 1<=len(labels)<=600:return
    seed=[];refused={w['n']:list(w.get('reasons')or[]) for w in result.get('rejected',[])if 'n'in w}
    for x in targets:
        n=x.get('n');line=x.get('line')or{};t=line.get('t');ids=line.get('ids')
        if type(n)!=int or not n>0 or not isinstance(t,str)or not isinstance(ids,list)or not ids:continue
        if not 1<=len(ids)<=45 or len(t)>550 or not all(type(i)==int and i in labels for i in ids):continue
        fate=v.get('decisions',{}).get(str(n),'unsure')
        ref=v.get('reconciliation',{}).get(str(n))or{}
        if not isinstance(ref,dict):ref={}
        route=ref.get('disposition') or ('same' if n in (v.get('suppressed')or {}) else fate)
        # Include the exact sentence, its role, and the source content, not
        # only the line number. A reused address can belong to a new page.
        row=dict(n=n,role=line.get('role'),t=t,ids=ids[:],first=route,issues=refused.get(n,[]))
        row['hash']=seal(row,labels)
        seed.append(row)
    if seed:result['action_history']=seed

def local_text(row,initial):
    refs=set(row['ids'])
    return [z['t']for z in initial['기존안내']if refs.intersection(z['ids'])]
def keyphrases(t):
    return {q for q in av.roots(t)if len(q)>=3 and not re.search(r'(?:시거나|주세요|하세요|하세요|이에요|해요|받아요|주세요|받으면)$',q)}
def priority(row,initial):
    """Source-local novelty only determines what to show the reviewer."""
    tx=row['t'];s=flat(tx)
    if not(11<=len(tx)<=265)or len(row['ids'])>22 or row['first']=='inaccurate' or _NO_BEGIN.search(tx)or _AVOID.search(s):return
    if not _OP.search(s)and len(_CLOCK.findall(s))<2:return
    if event_staff('안내',initial.get('제목',''),' '.join(x['t']for x in initial['기존안내']),tx):return
    near=local_text(row,initial)
    if any(s in flat(w)for w in near):return
    raw='\n'.join(initial['sources'][i]for i in row['ids'])
    proof=flat(raw)
    earlier=' '.join(near);local=flat(earlier)
    terms={w for w in keyphrases(tx) if w in proof and w not in local}
    acts={w for w in _HARD.findall(s) if w in proof and w not in local}
    nr=av.numbers(tx)-av.numbers(earlier)
    strong=bool(row['issues'] and any(r not in ('review','editorial','duplicate') for r in row['issues']))
    if not terms and not acts and not nr and not strong:return
    if near and av.overlap(tx,near)>.8 and not nr and not acts and not strong:return
    if not strong and not acts and not nr and (len(terms)<2 or not _HARD.search(s)):return
    if not near and av.overlap(tx,[x['t']for x in initial['기존안내']])>.83:return
    score=9*strong+3*bool(acts)+min(len(terms),3)+2*min(2,len(nr))+int(not near)
    # If the receiving item is gone, the old covered verdict cannot be
    # treated as proof. Also inspect the independent source reader.
    if not near and row['first']in('join','same','correct','polish'):score+=3
    if len(_CLOCK.findall(s))>=2 and nr:score+=3
    return score
def candidate(row,initial):
    ids=list(dict.fromkeys(row['ids']))
    refs=initial['sources']
    words=av.grams(av.tight(row['t']))
    options=[]
    for i in ids:
        for part in re.split(r'[\n。]|(?<=[다요][.])',refs[i]):
            part=part.strip()
            if len(flat(part))<5:continue
            for off in range(0,max(1,len(part)-30),23):
                c=part[off:off+42].strip()
                if len(flat(c))<5:continue
                score=len(words&av.grams(av.tight(c)))
                if score>=2:options.append((score,i,c))
    if not options:return
    _,i,anchor=max(options,key=lambda q:q[0])
    return dict(target=0,role=row['role'],ids=ids,anchor=anchor,problem='빠진 행동',t=row['t'])
def preserve(guide,initial,inspect,limit=12):
    seed=guide.get('action_history')or[]
    if not seed:return {},[]
    if not isinstance(seed,list)or len(seed)>300:return {},[]
    order=[];log=[]
    for row in seed:
        if (not isinstance(row,dict) or type(row.get('n'))!=int or not isinstance(row.get('t'),str)
            or not isinstance(row.get('ids'),list) or not all(type(i)==int for i in row['ids'])
            or not {'role','first','issues','hash'}<=row.keys()):continue
        key=row['n'];entry=dict(n=key);log.append(entry)
        if not all(i in initial['sources']for i in row['ids'])or row['hash']!=seal(row,initial['sources']):
            entry['state']='address_changed';continue
        if row['first']=='inaccurate':
            entry['state']='source_disagreed';continue
        if any(flat(row['t']) in flat(t)for t in local_text(row,initial)):
            entry['state']='intact';continue
        rank=priority(row,initial)
        if not rank:entry['state']='no_new_operands';continue
        entry['state']='not_nominated'
        order.append((-rank,key,entry,row))
    choices={};seen=[]
    for _,n,entry,row in sorted(order,key=lambda z:(z[0],z[1])):
        if len(choices)>=limit:entry['state']='beyond_review_limit';continue
        if any(flat(other['t'])==flat(row['t'])or (set(row['ids'])&set(other['ids']) and av.repeated(row['t'],'\n'.join(initial['sources'][i]for i in row['ids']),[other['t']]))for other in seen):
            entry['state']='similar_candidate';continue
        proposed=candidate(row,initial)
        if not proposed:entry['state']='no_local_anchor';continue
        checked,why=inspect(proposed)
        if why or not checked:
            entry['state']='needs_source_correction';entry['reason']=str(why)[:140];continue
        # Use the exact post-check text and full source references. If
        # the string changed, require an identical second validation.
        if checked['text']!=proposed['t']:
            proposed=dict(proposed,t=checked['text'])
            checked,why=inspect(proposed)
            if why or not checked or checked['text']!=proposed['t']:
                entry['state']='unstable_text';continue
        key='a'+str(n);choices[key]=proposed;seen.append(proposed)
        entry['state']='routed_to_review'
    return choices,log
REVIEW="""
보류후보는 앞에서 썼다가 실제 핵심 안내에 전달되지 않았을 수 있는 문장이다. 틀린 초안일 수도 있다. 한 건씩 sources의 원문과 기존안내를 직접 대조해 coverage에 표시한다.
h는 독자에게 필요한 대표 문의처인지, 기사 작성용 담당자나 다른 주제의 연락처인지 확인한다. 이용자가 문제를 해결할 때 실제로 전화할 일반 번호가 없으면 안내를 따라가기 힘든지 판단한다. 팩스, 임의로 늘린 번호 등은 승인하지 않는다.\n핵심에필요는 원문에 근거한 이 문장 전체를 그대로 넣어야 독자가 신청하거나 행동할 수 있고 지금 안내에 그 사실이 없는 경우다. 조건과 선택지, 날짜와 기준, 당사자, 준비물이 하나라도 틀리거나 불완전하면 넣지 않는다. 같은 번호나 날짜 하나가 있어도 다른 상황의 설명이면 이미있음이 아니다. 같은 사실이 이미 있으면 이미있음, 곁가지나 세부 사항은 상세, 설명이 틀렸거나 사고를 부를 수 있으면 부정확. 필요한데 문장 수정 또는 결합이 필요하면 수정필요으로 정하고 changes에 전체 문장과 근거를 작성한다. 핵심에필요는 changes에 다시 쓰지 않는다. 같은 행동을 두 번 넣지 않는다. 보류후보끼리 같은 일정이나 행동이 겹치면 빠짐없이 읽을 수 있는 조합만 핵심에필요로 정한다. 겹치지만 서로 다른 조건이 있으면 한 곳에 합쳐 수정필요로 쓴다. 행사 운영진에게만 해당하는 일이나 취재용 배포 일시와 독자가 지켜야 할 절차를 구별한다.
"""
OPTIONS=['핵심에필요','이미있음','상세','부정확','수정필요']
def entry_id(k):return -int(k[1:])if k.startswith('h')else int(k[1:])
def trim(choices,initial,log,packed,limit=61500):
    while choices and len(packed(initial))+len(packed(choices))+90>limit:
        key,_=choices.popitem()
        for i in log:
            if i['n']==entry_id(key):i['state']='source_budget'
def offer(task,form,initial,choices):
    if not choices:return task,form
    initial['보류후보']={k:dict(t=c['t'],ids=c['ids'],role=c['role'])for k,c in choices.items()}
    sub=obj({k:dict(type='string',enum=OPTIONS)for k in choices})
    return task+REVIEW,obj(dict(coverage=sub,**form['properties']))
def merge(plan,choices,log):
    if not choices or not isinstance(plan,dict) or not isinstance(plan.get('changes'),list):return plan
    votes=plan.get('coverage')
    if not isinstance(votes,dict)or set(votes)!=set(choices)or not all(v in OPTIONS for v in votes.values()):return plan
    changes=list(plan['changes'])
    for k,d in choices.items():
        entry=next(i for i in log if i['n']==entry_id(k))
        entry['decision']=votes[k]
        if votes[k]!='핵심에필요':
            entry['state']='reader_'+votes[k];continue
        if len(changes)>=24:entry['state']='too_many_changes';continue
        if any(isinstance(q,dict)and isinstance(q.get('t'),str)and isinstance(q.get('ids'),list)and
                (flat(d['t'])in flat(q['t']) or (any(v in d['ids']for v in q['ids']) and av.overlap(d['t'],[q['t']])>.85 and not av.numbers(d['t'])-av.numbers(q['t'])))for q in changes):
            entry['state']='revised_elsewhere';continue
        entry['proposal']=len(changes)+1
        entry['state']='independent_review_pending'
        changes.append(d)
    return dict(plan,changes=changes)
def finish(trace,log):
    for row in trace:
        if 'proposal'not in row:continue
        history=[v for v in log if v.get('id')==row['proposal']and v.get('state')!='sent_for_review']
        if history:row['state']=history[-1]['state']
        else:row['state']='review_not_completed'
    return dict(counts=dict(Counter(r['state']for r in trace)),entries=trace)

# A timetable entry is a pair of clocks attached to one activity. A
# transit/teaching schedule may contain no application keyword at all.
_STAMP=re.compile(r'(?<![0-9])(?:[01]?\d|2[0-3]):[0-5]\d(?![0-9])')
_SPAN=re.compile(r'(?<!\d)((?:[01]?\d|2[0-3]):[0-5]\d)\s*(?:[-~∼〜～–—]|부터)\s*((?:[01]?\d|2[0-3]):[0-5]\d)(?!\d)')
def clocks(value):return [h.zfill(5)for h in _STAMP.findall(value)]
def timed_steps(refs,text):
    matches=list(_SPAN.finditer(text))
    if not matches or len(clocks(text))!=2*len(matches):return False
    blocks=[]
    for ref in refs:
        if len(flat(ref))>500:continue
        for line in ([ref]if len(clocks(ref))==2 else ref.splitlines()):
            if len(clocks(line))!=2:continue
            bound=_SPAN.search(line)
            if not bound:continue
            pair=clocks(bound[0])
            if pair[0]>=pair[1]:continue
            literal=av.tight(line[:bound.start()]+line[bound.end():])
            blocks.append((pair,literal))
    if not blocks:return False
    for i,m in enumerate(matches):
        nextpos=matches[i+1].start()if i+1<len(matches) else len(text)
        tail=text[m.end():nextpos].strip()
        cues=av.grams(av.tight(tail),3)
        if not any(p==clocks(m[0]) and any(re.fullmatch('[가-힣]{3}',g)and g in raw for g in cues)for p,raw in blocks):return False
    return True
