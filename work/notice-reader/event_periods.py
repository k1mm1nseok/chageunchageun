"""Reconstruct nonconsecutive registration windows inside a single ruled row.

The left and right boxes must have independently verified geometry. Poppler
and layout text may interleave a spanning heading into a later time. Prefer
the *one* printed label when removing only the proven heading pieces leaves
exactly the right-hand cell, punctuation and notes included. Never invent
a date from the number of days. The count and weekdays are cross-checks.
"""
from collections import defaultdict,Counter
from datetime import date
import re
def tight(t):return re.sub(r'[\s\u200b]+','',t)
_D=r'(?:(?:19|20)\d{2}[.년])?(?:1[0-2]|0?[1-9])[.월](?:3[01]|[12][0-9]|0?[1-9])(?:[.]|일)(?:[(（][월화수목금토일](?:요일)?[)）])?'
_T=r'(?:[01]?\d|2[0-3])(?::[0-5]\d|시(?:[0-5]?\d분)?)'
_WINDOW=re.compile(r'('+_D+')('+_T+')'+r'(?:~|∼|～|부터|–)('+_D+r')?('+_T+r')(?:까지)?(?:[/,]?[（(]?(?:총)?(\d{1,3})일간[)）]?)?')
def day(text,year=None):
    names=re.findall(r'[(（]([월화수목금토일])',text)
    values=list(map(int,re.findall(r'\d+',text)))
    if len(values)==2:
        if not year:return
        values.insert(0,year)
    if len(values)!=3:return
    try:d=date(*values)
    except ValueError:return
    if names and '월화수목금토일'[d.weekday()]!=names[0]:return
    return d
def spoken_date(d,yr,src):
    return (str(d.year)+'년 ' if yr else '')+str(d.month)+'월 '+str(d.day)+'일'+('('+'월화수목금토일'[d.weekday()]+')' if '(' in src or '（' in src else '')
def spoken_time(s):
    numbers=list(map(int,re.findall(r'\d+',s)))
    h,m=(numbers+[0])[:2]
    return (('오전 ' if h<12 else '낮 ' if h==12 and not m else '오후 ')+str(h%12 or 12) if h else '0')+'시'+(' '+str(m)+'분' if m else '')
def minutes(s):
    h,m=(list(map(int,re.findall(r'\d+',s)))+[0])[:2]
    return h*60+m
def parsed(lines):
    if not 2<=len(lines)<=6:return
    last=None;total=0;count=None;parts=[]
    for i,line in enumerate(lines):
        m=_WINDOW.fullmatch(tight(line))
        if not m:return
        left,start,right,end,n=m.groups()
        a=day(left)
        if not a:return
        b=day(right,a.year)if right else a
        if (not b or b<a or (b==a and minutes(start)>=minutes(end)) or last and a<=last):return
        if n and i!=len(lines)-1:return
        count=int(n)if n else None
        total+=(b-a).days+1
        p=spoken_date(a,True,left)+' '+spoken_time(start)+'부터 '
        if right:p+=spoken_date(b,a.year!=b.year,right)+' '
        parts.append(p+spoken_time(end)+'까지')
        last=b
    if count is not None and count!=total:return
    return dict(parts=parts,days=count)
def heading(label):
    text=' '.join(label.split())
    if re.search(r'[^가-힣A-Za-z ·ㆍ(),（）/]',text)or re.search('제외|불가|예시|반대|개별|이후|미적용|미정|까지|소진|휴관',text):return
    qual=re.search(r'[(（]([^()（）]+)[)）]$',text)
    name=text[:qual.start()].strip() if qual else text
    if not re.fullmatch('[가-힣A-Za-z ·ㆍ/]{1,30}(?:접수|신청|등록|모집|제출|면접|예약|수강|납부)(?: 기간|기간| 일정|일정)?',name):return
    # Only a term explicitly used for remaining seats. No default audiences.
    v=tight(name)
    if re.fullmatch('(?:접수)?(?:미달분|미달인원|미충원인원|잔여석|남은자리)추가(?:모집|접수|신청)',v):
        name='남은 자리에 추가로 신청하는 기간'
    suffix=''
    if qual:
        h=tight(qual[1])
        if h in ('온라인선착순','온라인접수선착순','인터넷선착순'):
            suffix='인터넷으로 먼저 신청한 순서대로 받아요.'
        elif h in ('방문선착순','현장선착순'):
            suffix='직접 와서 먼저 신청한 순서대로 받아요.'
        else:name+=' ('+qual[1]+')'
    return name,suffix
def render(label,windows):
    parts=heading(label)
    if not parts:return
    title,suffix=parts
    t=title+('은'if (ord(title.split(' (')[0][-1])-44032)%28 else '는')+' '+', '.join(windows['parts'])+'예요.'
    if windows['days']:t+=' 모두 '+str(windows['days'])+'일간이에요.'
    if suffix:t+=' '+suffix
    return t if len(t)<=365 else None

def footprint(t):return Counter(tight(t))
def prepare(units,passages):
    """If every native word is present, keep the native units and their
    original IDs. Layout duplicates are retained as geometry, with the full
    text recorded, not issued a second time to the model as another event.
    """
    by=defaultdict(list);retired=set()
    for k,u in units.items():by[u.get('source')].append(k)
    for ref,group in by.items():
        rows=[k for k in group if units[k].get('joint_dates')and units[k]['kind']=='text']
        if len(rows)!=1 or len(group)>12:continue
        p=passages.get(ref,{})
        if any(p.get(k)for k in ('ambiguous_panel','column','ocr','extraction_warnings','unreadable_page')):continue
        if any(any(units[k].get(a)for a in ('parent_id','unresolved_columns','source_quality'))for k in group):continue
        cells=p.get('layout_cells',[]);main=rows[0];u=units[main];j=u['joint_dates']
        w=parsed(j['lines'])
        if not w:continue
        wording=render(j['label'],w)
        if not wording:continue
        body=[k for k in group if units[k]['kind']=='text']
        extra=[k for k in group if units[k]['kind']=='layout_cell']
        if len(body)+len(extra)!=len(group)or len(body)>4:continue
        if tight(''.join(units[k]['text']for k in body))!=tight(p.get('text','')):continue
        labels=[tight(e.get('text',''))for e in cells]
        left=tight(j['label']);right=tight(j['contents'])
        if not left or not right or labels.count(left)!=1 or labels.count(right)!=1:continue
        rest=[s for s in labels if s not in (left,right)]
        if len(rest)>1 or any(not re.fullmatch('(?:예약|모집|운영|접수|신청|수강|제출|면접|납부|등록)(?:기간|일정)',s) for s in rest):continue
        if any(tight(units[k]['text'])not in (left,right)for k in extra):continue
        tail=tight(''.join(units[k]['text']for k in body if k!=main))
        if right!=''.join(tight(s)for s in j['lines'])+tail:continue
        if footprint(p['text'])!=footprint(''.join(labels)):continue
        # Read in print order. Such a label is often split over two
        # lines by the row below it. Check every token, in order, too.
        stripped=tight(u['text'])
        for s in j['lines']+rest:
            q=tight(s)
            if stripped.count(q)!=1:break
            stripped=stripped.replace(q,'')
        else:
            if stripped!=left:continue
            u['window_evidence']=dict(text=wording,label=j['label'],parts=w['parts'],
                    area=[dict(text=e['text'],bbox=e['bbox'])for e in cells],duplicates=extra)
            retired.update(extra)
    return {k:v for k,v in units.items() if k not in retired}

def supply(t,spans,keys,units,core):
    # A pure window is an exact transcription, never a license to replace
    # another condition or a different source in a combined claim.
    ids=list(dict.fromkeys(s['id']for s in spans))
    if len(ids)!=1:return spans,t
    k=ids[0];u=units[k];d=u.get('window_evidence')
    if not d or not re.search(r'\d[.월시:]|접수|모집|추가신청',tight(t)):return spans,t
    if not all(tight(s['quote'])in tight(u['text']) for s in spans):return spans,t
    proof=core.original_spans([dict(i=keys.index(k)+1,q=u['text'])],keys,units)
    if not proof:return spans,t
    return proof,d['text']

def complete(lines,units,keys,core):
    """A printed decision absent from the narrative is recovered only as
    a whole row, with a checked, clickable proof and a genuine subject."""
    for k in keys:
        u=units[k];proof=u.get('window_evidence')
        if not proof or not re.search('접수|신청|제출|등록|예약|면접|납부|모집',proof['label']):continue
        if any(k in {q['id']for q in x['spans']} and any(mark in tight(x['text'])for mark in u['joint_dates']['days'][-1]) for x in lines):continue
        if u.get('section_owner')or u.get('column')or u.get('ambiguous_panel'):continue
        ok,bad=core.inspect(dict(role='기간',t=proof['text'],support=[dict(i=keys.index(k)+1,q=u['text'])]),keys,units)
        if not ok or bad or ok['text']!=proof['text']:continue
        if any(tight(proof['text'])==tight(x['text'])for x in lines):continue
        i=next((i for i,x in enumerate(lines) if x.get('when_needed')or x['role']=='문의' or min(keys.index(s['id'])for s in x['spans'])>keys.index(k)),len(lines))
        lines.insert(i,ok)
