"""Show a conflict in a decision field without adjudicating it.

Proof is the native column heading and the exact cell in its column.
No inference from a heading, the institution or another section.
"""
from collections import defaultdict
import re
def clean(s):return ' '.join(s.split())
def flat(s):return ''.join(s.split())
_DENIAL=re.compile(r'^(?:[가-힣A-Za-z0-9/·ㆍ()~\-]{0,32}?)(신청|수강|등록|참여|이용|지원|제출|신고|납부|환불|납입|응모|출입|출석|예약|사용|발급|접수|지급|선택|방문|변경|취소|발송|탑승|입장)(?:이|은|는)?(?:불가(?:능)?|금지)$')
_ALLOW=re.compile('가능|허용|가능함|신청가능|참여가능|이용가능')
_OPEN=re.compile(r'가능|허용|해도|할수있|할수없|받을수있|받을수없|안돼|안되|못해|불가|금지|금합니다|금해요|돼요|됩니다|제외|대상|사용해|신청해|신청하세|신청하세요')
def pair(cols,cells):
    if not isinstance(cols,list) or not cells or len(cols)!=len(cells)or not all(isinstance(s,str)for s in cols+cells):return
    claims=[]
    for i,(a,b) in enumerate(zip(cols,cells)):
        m=_DENIAL.fullmatch(flat(a))
        if not m or not _ALLOW.fullmatch(flat(b)):continue
        if flat(b)not in ('가능','허용','가능함') and m[1]not in flat(b):continue
        claims.append((i,clean(a),clean(b),m[1]))
    if len(claims)==1:return claims[0]
def flag(u):
    if u.get('kind')!='table_row' or any(u.get(x) for x in ('ocr','unresolved_columns','parent_id','source_quality')):return
    t=u.get('table_cells')or{}
    return pair(t.get('columns'),t.get('cells'))
def note(proof):
    _,a,b,action=proof
    # An explicit statement of both labels. Do not promote the positive
    # cell, infer a double negative, or recommend an action based on it.
    a=re.sub(r'(?<=\w)(불가(?:능)?|금지)$',r' \1',a)
    return f'표 위에는 {a}라고 적혀 있어요. 하지만 아래에는 {b}이라고 적힌 칸도 있어요. {action}하기 전에 담당자에게 확인하세요.'
def mark(t):
    if not t.get('coordinate_transcript') or not t.get('header_boxes') or not t.get('cell_boxes'):return
    rows=t['rows'];cols=t['columns']
    findings={q for row in rows if (q:=pair(cols,row))}
    if len(findings)!=1:return
    j,a,b,action=next(iter(findings))
    if not all(flat(row[j])in ('불가','불가능','금지',flat(b))for row in rows):return
    reduced=[c for i,c in enumerate(cols)if i==0 or cols[i-1]!=c]
    if len(reduced)!=len(t['header_boxes'])or reduced.count(cols[j])!=1:return
    t['decision_caption']=dict(index=j,header=a,value=b,verb=action,bbox=t['header_boxes'][reduced.index(cols[j])])
def projects(units,passages):
    """For a fully proved rectangular table, retain every column verbatim.
    Both positive and negative cells stay available to inspect."""
    out={}
    for k,u in units.items():
        flag=u.get('decision_caption')
        if not flag:continue
        ref=u['source'];p=passages[ref]
        if any(p.get(x)for x in ('ocr','unreadable_page','unresolved_columns','extraction_warnings','ambiguous_panel','incomplete_extraction')):continue
        data=u['table_cells'];cols=data['columns'];row=data['cells']
        if not 2<=len(cols)==len(row)<=10 or flag['header']not in map(clean,cols):continue
        if not all(isinstance(s,str) and s.strip() and len(s)<=141 for s in cols+row):continue
        fields=[(clean(a),clean(b)) for a,b in zip(cols,row)]
        if flat(''.join(a+':'+b for a,b in fields))!=flat(u['text']):continue
        name=(u.get('printed_caption')or{}).get('name','') if u.get('matrix_heading')else ''
        out[k]=dict(kind='decision',heading=name or '표에 적힌 내용',fields=fields,decision=flag,owner=name)
    return out
def warning(units,t):
    for u in units:
        match=flag(u)
        if not match:continue
        table=u['table_cells']
        # The only two statements carrying the decision itself are the
        # complete neutral transcription and the exact two-label warning.
        transcript=''.join(a+b for a,b in zip(table['columns'],table['cells']))
        if flat(t)in (flat(note(match)),flat(transcript)):continue
        b=flat(t)
        if match[3]in b or _OPEN.search(b) or any(z in b for z in ('누구나','모두','지정돼','제한없')):
            return ['표 위의 제한과 아래 칸의 허용 표시가 달라요. 어느 쪽인지 정하지 말고 표에서 함께 알려 주세요.']
    return []
def guidance(payload,units,addresses,active):
    alerts=defaultdict(list)
    for k in sorted(active):
        if (p:=flag(units[k])):
            alerts[note(p)].extend(addresses.get(k,[]))
    if alerts:
        payload['서로다른표기']=[dict(원문=sorted(v),안내=s,방법='가능 여부를 판단하지 말고 이 안내를 한 번만 쓴다. 다른 칸의 이름과 금액은 해당 행에 따라 보존한다.')for s,v in alerts.items()]
def complete(valid,keys,units,core):
    repairs=defaultdict(dict)
    for i,k in enumerate(keys,1):
        u=units[k];pair=flag(u)
        if pair:repairs[note(pair)].setdefault((u['page'],u['source']),i)
    for t,hits in repairs.items():
        if any(flat(t)==flat(line['text'])for line in valid):continue
        # A representative complete row for each printed section is
        # enough to prove existence, never which rows get an entitlement.
        if len(hits)>8:continue
        line,err=core.inspect(dict(role='주의할 점',t=t,support=[dict(i=i,q='@')for i in hits.values()]),keys,units)
        if line and not err and line['text']==t:
            line['origin']='column_disagreement'
            valid.insert(min(len(valid),2),line)
