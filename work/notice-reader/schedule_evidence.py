"""Cross-check printed future operating days against current schedules.

Do not pick a current rule for the reader on two different pages. Attach
a conflict explanation and both literal lines. The assigned action cannot
be used as its own proof, or lend numeric facts to the other schedule.
"""
import re
from collections import defaultdict
def flat(t):return ''.join(t.split())
_CHANGE=re.compile(r'(?:추후|추가로|향후|앞으로)?([월화수목금토일])요일(?:도|까지|에)?(?:추가|확대)?(?:운영|개방|개장|운행|이용|진료)(?:시간)?(?:확대|예정|실시|추가|시작|변경|검토){1,3}')
_SLOT=re.compile(r'(주말|[월화수목금토일]요일)(?:[ㆍ·•,및/](공휴일|휴일))?(?:에는|은|는|[：:])?(?:오전|오후)?\d{1,2}(?::\d{2}|시)(?:부터|~|∼|\-|–)(?:다음날|익일)?(?:오전|오후)?\d{1,2}(?::\d{2}|시)')
def actual_scopes(units,keys):
    # OCR in a referenced annex may signal a discrepancy. It must
    # never become primary proof of the programme heading, dates or fee.
    linked=defaultdict(set)
    for k in keys:
        row=units[k]
        if row.get('subject_annex') and row.get('section_owner'):linked[row['page']].add(row['section_owner'])
    owner={}
    for k in keys:
        u=units[k];root=u.get('section_owner')
        if not root and u.get('source_quality') and len(linked.get(u.get('page'),()))==1:
            root=next(iter(linked[u['page']]))
        owner[k]=root
    return owner
def mismatches(units,keys):
    owners=actual_scopes(units,keys)
    changes=[];now=[]
    for k in keys:
        v=units[k]
        if any(v.get(x) for x in ('parent_id','unresolved_columns','diagram_context','table_cells')):continue
        for q in v['text'].splitlines():
            if not q.strip() or len(flat(q))>68:continue
            match=_CHANGE.search(flat(q))
            if (match and not v.get('source_quality') and re.search(r'(예정|검토|추후|향후|앞으로)',flat(q))
                and not re.search('예정일|시간변경|시행일|중단|축소|폐지|종료|취소|연기|없|아님|미정',flat(q))):
                changes.append((k,match[1],q.strip()))
            if re.search(r'예정|검토|예시|준비|추후|제외|휴무|중단|예약|접수|안함|폐지|휴관|불가|요일별예|전까지|미운영|확대|이후부터',flat(q)):continue
            for z in _SLOT.finditer(flat(q)):now.append((k,z[1],q.strip()))
    if not changes or not now:return []
    result=[]
    for a,day,change in changes:
        for b,term,hours in now:
            if term!=day+'요일' and not (term=='주말' and day in '토일'):continue
            # '주말(토)' doesn't match the broad slot expression.
            if a==b or units[a]['page']==units[b]['page']:continue
            if not owners[a] or owners[a]!=owners[b]:continue
            if ('요일' in change and re.search(r'\d+월|\d+일|\d+년',change))or re.search(r'\d+월|\d+일|\d+년',hours):continue
            result.append(dict(change=a,hours=b,day=day,term=term,plan=change,slot=hours,owner=owners[a]))
    return result

def pointers(book,keys,units):
    entries=[]
    positions={k:i for i,k in enumerate(keys,1)}
    for x in mismatches(units,keys):
        pair=[]
        for k,q in [(x['change'],x['plan']),(x['hours'],x['slot'])]:
            loc=book.index[positions[k]]
            hits=[t for t in loc if flat(q) in flat(book.labels[t])]
            if len(hits)==1:pair.append(hits[0])
        if len(pair)==2:entries.append(pair)
    if entries:book.payload['weekday_scope_check']=entries

def attach(keys,units,lines,core):
    for x in mismatches(units,keys):
        a,b,day=x['change'],x['hours'],x['day']+'요일'
        extra=core.original_spans([dict(i=keys.index(a)+1,q=x['plan']),dict(i=keys.index(b)+1,q=x['slot'])],keys,units)
        if len(extra)!=2:continue
        for line in lines:
            ids={z['id']for z in line['spans']}
            if not {a,b}&ids or line.get('schedule_note'):continue
            if not re.search('주말|'+day,line['text']) or not re.search(r'운영|이용|운행|진료|개방|개장',line['text']):continue
            if day in line['text'] and re.search('다르게|문의|확인',line['text'])and a in ids and b in ids:continue
            if re.search(r'확대|예정|검토|추후',line['text']) and b not in ids:continue
            pa,pb=units[a]['page'],units[b]['page']
            if not isinstance(pa,int)or not isinstance(pb,int):continue
            source='확대할 계획' if '확대' in x['plan'] else '앞으로의 계획'
            if '검토' in x['plan']:source='검토 중인 내용'
            line['schedule_note']=(f'{day}에 이용할 수 있는지 먼저 확인하세요. '
                 f'{pa}쪽에는 {source}으로 나와요. {pb}쪽에는 {x["term"]} 시간이 따로 적혀 있어요.')
            for anchor in extra:
                if not any(v['id']==anchor['id']and flat(anchor['quote'])in flat(v['quote'])for v in line['spans']):line['spans'].append(anchor)
