"""A clock range belongs to its printed date, place and frequency.

Never forward-fill a date into a blank cell. The rule path requires all
four edges for each cell, a complete rectangular grid and exact row
transcriptions. The model cannot supply rows for this panel.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date
import re
def flat(s):return ''.join(s.split())
def spaced(s):return ' '.join(s.split())
def header(v):return flat(v).rstrip(':：')
def _date(s):
    m=re.fullmatch(r'(?:(20\d\d)(?:년|[.]))?(\d\d?)(?:월|[.])(\d\d?)(?:일|[.]?)[(（]([월화수목금토일])(?:요일)?[)）]',flat(s))
    if not m:return
    y,mo,day,weekday=m.groups()
    try:d=date(int(y or 2000),int(mo),int(day))
    except ValueError:return
    return y or '',d.month,d.day,weekday
def datewords(d):
    return (d[0]+'년 ' if d[0] else '')+str(d[1])+'월 '+str(d[2])+'일('+d[3]+')'
def clock(s):
    m=re.fullmatch(r'([012]?\d):([0-5]\d)',s)
    if not m or int(m[1])>=24:return
    return int(m[1])*60+int(m[2])
def hour(n):
    h,mi=divmod(n,60)
    return ('오전 'if h<12 else '오후 ')+str(h%12 or 12)+'시'+(' '+str(mi)+'분' if mi else '')
def range_parts(cells):
    if len(cells)!=2:return
    a,b=map(clock,cells)
    if a is None or b is None or not a<b:return
    return a,b
_ROWS=re.compile(r'(.+):t([0-9]+)r([0-9]+)')
_DATE_NAMES={'날짜','일시','일자','운영일','운행일','운행일자','행사일','교육일','이용일','수업일','시행일','일정'}
_TIME_NAMES={'운영시간','운행시간','운행시각','관람시간','이용시간','관람가능시간','개방시간','입장시간','행사시간','교육시간','수업시간','출발시간','운행시간대'}
_ROUTE={'발차지','출발지','출발장소','출발정류장','출발지점','출발지명'}
_OWNERS=_ROUTE|{'구분','장소','시설명','교실','과정','강좌','교육명','수업명','프로그램','지점','노선명','노선'}
_EVERY={'배차간격','운행간격','배차시간간격'}
def decode_table(physical,group):
    cols=[header(s)for s in physical.get('columns',[])]
    if not 3<=len(cols)<=5 or len(set(cols))!=len(cols)or any('예시'in x for x in cols):return
    own=cols[0]
    if own not in _OWNERS or cols[1] not in _DATE_NAMES or cols[2]not in _TIME_NAMES:return
    has_delta=bool(len(cols)>=4 and cols[3] in _EVERY)
    if has_delta and own not in _ROUTE|{'노선','노선명'}:return
    offset=4 if has_delta else 3
    if cols[offset:] not in ([],['비고']):return
    rows=physical['rows']
    if len(rows)!=len(group)or not 2<=len(rows)<=21:return
    grid=physical.get('cell_boxes',[])
    if len(grid)!=len(rows)or len(physical.get('header_boxes',[]))!=len(cols):return
    seq={};prior={};seen=set()
    for j,(k,u)in enumerate(group):
        raw=rows[j];boxes=grid[j];t=u.get('table_cells',{})
        if len(raw)!=len(cols)or len(boxes)!=len(cols)or any(not b or len(b)!=4 for b in boxes):return
        for b in boxes:
            if not b[0]<b[2] or not b[1]<b[3]:return
        for i in range(1,len(boxes)):
            if abs(boxes[i][0]-boxes[i-1][2])>.8:return
        link=boxes[2]
        if any(p[1]>link[1]+.8 or p[3]<link[3]-.8 for p in boxes[:offset]):return
        if tuple(link)in seen:return
        seen.add(tuple(link))
        if (t.get('cells')!=raw or t.get('columns')!=physical['columns']or u.get('unresolved_columns')or
            u.get('diagram_context') or u.get('source_quality') or u.get('parent_id') or any(v.strip()for v in raw[offset:])):return
        if any(not v.strip() for v in raw[:offset]):return
        owner=spaced(raw[0]);d=_date(raw[1]);width=flat(raw[2]);period=range_parts(re.split('[~～∼]',width))
        if not d or not period or len(owner)>48 or d[0] and date(int(d[0]),d[1],d[2]).weekday()!='월화수목금토일'.index(d[3]):return
        if (not re.fullmatch('[가-힣0-9A-Za-z ()/·ㆍ.-]{2,48}',owner)or
            re.search('관련|제외|예외|변경|무효|예비|취소|종료|이전|예시|종전|준비|예약|평일|공휴일|한함|시간표|[.]$',flat(owner))):return
        amt=flat(raw[3]) if has_delta else ''
        if has_delta and not re.fullmatch(r'[1-9]\d?분',amt):return
        if (owner,d)in prior and period[0]<prior[(owner,d)]:return
        prior[owner,d]=period[1]
        a,b=period
        meaning=hour(a)+'부터 '+hour(b)+'까지'+('\n'+amt+' 간격'if amt else '')
        seq.setdefault(owner,[]).append(dict(id=k,d=d,source=u['source'],a=a,b=b,frequency=amt,time_column=cols[2],owner=owner,field=own,category=datewords(d),period=meaning))
    if not seq or len(seq)>5 or any(len(v)>8 for v in seq.values()):return
    dd={c['d'] for v in seq.values()for c in v}
    if len(dd)<2 or len({d[:3] for d in dd})!=len(dd) or len({d[0]for d in dd})!=1:return
    return seq
def prepare(units,passages):
    grouped=defaultdict(list)
    for k,u in units.items():
        m=_ROWS.fullmatch(k)
        if m and m[1] in passages and not u.get('parent_id'):grouped[(m[1],int(m[2]))].append((k,u))
    for (ref,i),group in grouped.items():
        p=passages[ref]
        if any(p.get(s)for s in ('ocr','unresolved_columns','incomplete_extraction','unreadable_page','extraction_warnings')):continue
        if re.search(r'예시|이전\s*시간|시범\s*시간|예정\s*시간|가정|샘플|예를\s*들어',p['text'][:90]):continue
        if i>=len(p.get('table_context',[]))or not all(int(_ROWS.fullmatch(k)[3])==j for j,(k,u)in enumerate(group)):continue
        seq=decode_table(p['table_context'][i],group)
        if not seq:continue
        for owner,series in seq.items():
            for data in series:
                units[data['id']]['printed_window']=data
def series(units):
    table=defaultdict(dict)
    for u in units.values():
        z=u.get('printed_window')
        if z:table[z['id'].rsplit('r',1)[0]].setdefault(z['owner'],[]).append(z)
    return table
def clock_rules(units,index):
    result=[]
    for zones in series(units).values():
        for rows in zones.values():
            ks=[i for z in rows for i in index.get(z['id'],[])]
            if len(ks)==len(rows):result.append(ks)
    return result
def differences(dates,units):
    """Two printed weekdays for one MM.DD in the same header, another
    date for one of those weekdays in the parallel list. Never correct
    either version or infer from an unstated year."""
    if len(dates)<3 or len({d[:2]for d in dates})!=1 or len(dates)!=len({d[3]for d in dates}):return
    # Limit to the same consecutive set, not two different weekends.
    ds=sorted(dates)
    if ds[-1][2]-ds[0][2]!=len(ds)-1:return
    by_week={z[3]:z for z in ds}
    loc=defaultdict(list)
    for k,u in units.items():
        if not k.endswith('r0')or u.get('source_quality')or u.get('unresolved_columns')or u.get('parent_id'):continue
        header=u.get('table_cells',{}).get('columns',[])
        labels=[(q.split(' / ')[-1],_date(q.split(' / ')[-1]))for q in header if '/'in q]
        variants=[f for _,f in labels if f]
        if len(variants)!=len(ds) or len({f[3]for f in variants})!=len(variants):continue
        changed=[f for f in variants if f not in ds]
        if len(changed)!=1 or len({q[:3]for q in variants})!=len(ds)-1:continue
        b=changed[0];a=by_week.get(b[3])
        if not a or a[:2]!=b[:2] or b[:3] not in {q[:3]for q in ds}:continue
        q=next(q for q,f in labels if f==b)
        if flat(q)not in flat(u['text']):continue
        loc[a,b].append((k,q))
    if len(loc)==1:return next(iter(loc.items()))
def conflict_rows(rows,units,idx,keys,core):
    found=differences({tuple(z['d'])for z in rows},units)
    if not found:return
    (a,b),loc=found
    z=next(z for z in rows if tuple(z['d'])==a)
    kv=[(z['id'],units[z['id']]['text'])]+loc
    pts=[units[k]['page']for k,q in kv]
    if len(set(pts))<2 or len(set(pts[1:]))>6 or any(type(v)is not int for v in pts):return
    link=core.original_spans([dict(i=idx[k],q=q)for k,q in kv],keys,units)
    if len(link)!=len(kv):return
    def day(t):return str(t[1])+'월 '+str(t[2])+'일'
    head=(', '.join(str(p)for p in sorted(set(pts[1:])))+'쪽')
    return (a,b,(a[3]+'요일 날짜가 서로 달라요. '+str(pts[0])+'쪽은 '+day(a)+', '+head+'은 '+day(b)+'로 적혀 있어요. 이용하기 전에 날짜를 확인하세요.'), link)
def attach(units,keys,lines,core):
    tables=series(units)
    if len(tables)!=1 or not lines:return
    group=next(iter(tables.values()))
    rows=[v for values in group.values()for v in values]
    idx={k:i+1 for i,k in enumerate(keys)}
    if not all(r['id'] in idx for r in rows):return
    warning=conflict_rows(rows,units,idx,keys,core)
    refs={r['id'] for r in rows}
    if not any(refs.intersection(p['id'] for p in z['spans']) for z in lines):return
    insert=[]
    for owner,entries in group.items():
        if not 2<=len(entries)<=8:continue
        supports=[]
        label=entries[0]['time_column']
        title=owner+('에서 출발하는 시간이에요.' if entries[0]['field'] in _ROUTE else ' '+label+'이에요.')
        for z in entries:
            k=z['id']
            span=dict(i=idx[k],q=units[k]['text'])
            candidate=z['category']+' '+z['period'].replace('\n',' ')
            good,errors=core.inspect(dict(role='이용 시간',t=candidate,support=[span]),keys,units)
            if not good or errors:break
            supports.append(span)
        if len(supports)!=len(entries):continue
        summary,err=core.inspect(dict(role='이용 시간',t=title,support=supports),keys,units)
        if not summary or err:continue
        ids={q['id']for q in entries}
        panel=dict(columns=['날짜',spaced(label)+('과 간격' if entries[0]['frequency'] else '')],rows=[{k:r[k]for k in ('id','category','period')}for r in entries])
        # If a user-facing statement already covers a whole table, attach
        # the accessible matrix to that statement with no additional bullet.
        matches=[a for a in lines if not a.get('calendar_rows') and ids<={b['id']for b in a['spans']} and
                flat(owner)in flat(a['text'])and ('시간'in a['text']or '시'in a['text'])]
        if len(matches)==1:
            matches[0]['calendar_rows']=panel;matches[0].pop('when_needed',None)
        else:
            summary['calendar_rows']=panel
            insert.append(summary)
    if insert:
        after=next((i+1 for i,l in enumerate(lines)if any(x['id'] in refs for x in l['spans'])),1)
        lines[after:after]=insert
    if warning:
        a,b,note,anchors=warning
        applicable=[l for l in lines if not l.get('schedule_note')and any(x['id']in refs for x in l['spans'])]
        if not applicable:return
        main=applicable[0];main['schedule_note']=note;main.pop('when_needed',None)
        main['spans'].extend(s for s in anchors if not any(q['id']==s['id'] and flat(s['quote']) in flat(q['quote']) for q in main['spans']))

_DATESLOT=re.compile(r'(?<!\d)(?:(20\d\d)년 *)?([0-1]?\d)월 *([0-3]?\d)일 *(?:[(]([월화수목금토일])(?:요일)?[)]|[월화수목금토일]요일)? *(?:은|는|에|에는|의)?[ \t]*(?:[:：]|\n(?:[가-힣 ]{0,12}(?:시간|시각|일시)[:：]))?[ \t]*(\d\d?:\d\d)[ \t]*(?:부터|[~∼～\-])[ \t]*(\d\d?:\d\d)(?:까지|에|에는)?')
def dateclaims(s):
    if '월'not in s or ':'not in s:return
    for m in _DATESLOT.finditer(s):
        y,mo,day,dow,a,b=m.groups()
        try:date(int(y or 2000),int(mo),int(day))
        except ValueError:continue
        interval=range_parts((a,b))
        if not interval:continue
        following=s[m.end():m.end()+29]
        intervalword=re.match(r'[\s,()에]*(?:는\s*)?(?:배차\s*간격(?:은|이|:)?\s*)?(\d{1,3})분\s*(?:마다|간격)',following)
        yield (y or '',int(mo),int(day),dow or ''),interval,intervalword and intervalword[1]+'분',s[max(0,m.start()-48):m.start()]

def daymatch(d,e):
    return d[1:3]==e[1:3] and (not d[0]or not e[0] or d[0]==e[0]) and (not d[3]or not e[3]or d[3]==e[3])
def whole(a,b,edges):
    """Only a contiguous union or one exact interval can give a start and end.
    Reversed, transplanted or missing intervening pieces never match."""
    seen={a}
    for s,t in sorted(edges):
        if s in seen and s<t:seen.add(t)
    return b in seen
def issues(related,t):
    if not any(x.get('printed_window')for x in related):return []
    from fact_checks import normalize
    rows=[x['printed_window']for x in related if x.get('printed_window')]
    other=[x['text']for x in related if not x.get('printed_window')]
    otherclaims=[c for x in other for c in dateclaims(normalize(x))]
    for d,p,every,prefix in dateclaims(normalize(t)):
        hit=[q for q in rows if daymatch(d,q['d'])]
        if not hit:continue
        if any(daymatch(day,d)and pair==p and (not every or every==delta) for day,pair,delta,_ in otherclaims):continue
        names={v['owner']for v in rows if flat(v['owner'])in flat(prefix)}
        if len(names)==1:hit=[q for q in hit if q['owner']in names]
        # Locations and clock changes cannot be combined across places.
        if not any(whole(*p,[(q['a'],q['b'])for q in hit if q['owner']==who and (not every or q['frequency']==every)])
                   for who in set(q['owner']for q in hit)):
            return ['날짜와 장소에 맞는 시작 및 종료 시각과 간격을 같은 행에서 확인하세요.']
    return []

def explicit_pairs(source,t):
    """Check both ends of a date + clock range in plain lists.

    Do not assume a timetable for an undated row, an overnight shift,
    a date range or a mixed narrative. Other checks remain in force.
    """
    if not re.search(r'\d\s*:\s*\d',source) or not re.search(r'월|[.]\s*\d',source):return []
    from fact_checks import normalize
    xs=list(dateclaims(normalize(source)))
    if len({(z[0][1],z[0][2])for z in xs})<2:return []
    for d,span,delta,_ in dateclaims(normalize(t)):
        parts=[(p,e)for day,p,e,c in xs if daymatch(d,day)]
        if not parts:continue
        # Do not reinterpret two time slots as one interval in prose.
        if len(parts)>1:continue
        if any(span==p and (not delta or not e or e==delta) for p,e in parts):continue
        if any(d[1:3]!=day[1:3] and (p==span or p[1]==span[1] or p[0]==span[0]) for day,p,*_ in xs):
            return ['다른 날짜에 적힌 시간대가 섞여 있어요. 각 날짜의 시작 시각과 끝나는 시각을 함께 맞춰 주세요.']
    return []
