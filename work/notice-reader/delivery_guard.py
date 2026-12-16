"""Preserve source ownership through local recovery and delivery."""
import re
from collections import Counter
from fact_checks import normalize,dates,quantities,thresholds

def bounds(source,answer):
    """Bind parallel per-person limits to the owner, not the numerical set."""
    money=r'1\s*(?:인|명)(?:당)?\s*최대\s*(\d+)\s*(만원|원)'
    pairs=re.findall(r'(?<![가-힣])([가-힣]{2,16})\s+'+money,normalize(source))
    if len(pairs)<2:return []
    for who,n,u in pairs:
        pattern=r'(?<![가-힣])'+re.escape(who)+r'(?:에게는|에게|의 경우|은|는|이|가)?\s*'+money
        if set(re.findall(pattern,normalize(answer)))!={(n,u)}:
            return ['개인별 최대 금액이 원문의 대상과 일치하는지 확인해야 해요.']
    return []

def split_exception(first,second,units,check):
    """Recover only the complete explicit exception already stated by the
    reviewed parent. Never grant the exception the parent's other values."""
    if len(first['ids'])!=1 or len(second['ids'])!=1:return
    a,b=[units[r['ids'][0]] for r in (first,second)]
    if a['source']!=b['source'] or not re.match(r'^(?:단[,，]|다만)',b['text'].strip()):return
    parts=re.split(r'(?<=[.!?])\s+(?=다만[ ,，])',first['body'])
    if len(parts)!=2:return
    x,y=parts
    # Both readings must name the same restricted class and range.
    m=re.match(r'^(?:단[,，]|다만)[ ,，]*([가-힣 ]+)\(\s*(\d+)\s*[~∼～]\s*(\d+)\s*([가-힣]+)\s*\)\s*에\s*한',b['text'].strip())
    if not m:return
    owner,lo,hi,unit=m.groups()
    if int(lo)>=int(hi) or int(hi)-int(lo)>20:return
    label=re.sub(r'\s+','',owner)
    for body in (y,second['body']):
        if label not in re.sub(r'\s+','',body):return
        if {int(v) for v in re.findall(r'(\d+)\s*'+re.escape(unit),body)}!=set(range(int(lo),int(hi)+1)):return
        if '가능' in b['text'] and not re.search('할 수 있|받을 수 있|될 수 있|가능',body):return
    if '연속' in b['text'] and '연속' not in y:return
    rebuilt=[dict(first,body=x),dict(second,body=y)]
    if not any(check(v) for v in rebuilt):return rebuilt

def omitted(source,answer,doc,errors):
    if not errors:return False
    s,t=normalize(source,doc),normalize(answer,doc)
    # A contradictory value, failed role check or swapped date is not an omission.
    # Preserve a missing denominator ("1명에게" does not assert a per-person
    # rate). It may be sent back for clarification but cannot pass verification.
    extras=quantities(t)-quantities(s)
    if any((n,u+'당') not in quantities(s) for n,u in extras) or thresholds(t)-thresholds(s):return False
    if any(not any((m,d)==(mm,dd) for _,mm,dd in dates(s)) for _,m,d in dates(t)):return False
    return bool(quantities(s)-quantities(t) or thresholds(s)-thresholds(t)
         or any(not any((m,d)==(mm,dd) for _,mm,dd in dates(t)) for _,m,d in dates(s))
         or any('원문에서 빠진 수치' in e and any(
             v in re.sub(r'\s+','',s) and v not in re.sub(r'\s+','',t)
             for v in re.findall(r'\d+(?:\.\d+)?[가-힣%㎡]+',e)) for e in errors)
         or (re.search(r'\d+\s*(일간|주일|개월간|시간|일\s*(?:이내|이후|이전))',s) and any('기간과 횟수' in e for e in errors))
         or (re.search(r'제외|다만|단[,，]|불가|예외|한해서|경우에만',s)
             and not re.search(r'제외|다만|하지만|않|없|못|불가|경우|예외|빼',t))
         or (re.search(r'또는|혹은|택일',s) and not re.search(r'거나|또는|혹은|하나|선택',t))
         or (not answer.strip() and re.search(r'\d|신청|제외|예외|조건',source)))

def repair_batch(rows,blocked,votes,units,document,runs,contexts):
    targets=[];sources={};meta={};cost=0
    linked={k:run for run in runs for k in run}
    for i,errors in blocked.items():
        r=rows[i-1]
        if votes.get(i,{}).get('status') not in ('ok','fix') or len(r['ids'])!=1:continue
        k=r['ids'][0];u=units[k]
        if u.get('kind')!='text' or any(u.get(f) for f in ('unresolved_columns','source_quality','table_cells','coordinate_reading_lines')):continue
        if not omitted(u['text'],r['body'],document,errors):continue
        refs=linked.get(k,[k])[:]
        if k in contexts:refs.append(contexts[k])
        size=sum(len(units[f]['text']) for f in refs)+len(r['body'])+sum(map(len,errors))
        if cost+size>5200:continue
        cost+=size
        sources[i]=u['text']
        meta[i]=dict(title=u.get('article',''),context=[units[f]['text'] for f in refs if f!=k])
        targets.append(dict(i=i,ids=[i],t=r['body'],problems=errors))
        if len(targets)>=12:break
    return dict(sources=sources,targets=targets,context_only=meta)

def accept_fixes(entries,request,rows,check,restore):
    allowed={t['i'] for t in request['targets']}
    counts=Counter(e['i'] for e in entries if isinstance(e,dict) and type(e.get('i'))==int)
    for e in entries:
        if not isinstance(e,dict) or type(e.get('i'))!=int:continue
        i=e['i']
        if (i not in allowed or counts[i]!=1 or e.get('status')!='fix'
            or not isinstance(e.get('t'),str) or not e['t'].strip()):continue
        r=restore(dict(rows[i-1],body=e['t'].strip()))
        if not check(r):yield i,r
