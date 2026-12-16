"""Match stacked tables with overlapping column names to their printed body.

A textual heading is never a table identifier by itself. Each cell in a
ruled table is counted once, including merged cells. Reattachment requires
a unique closed transcript with intact numeric groups in each physical band.
"""
from collections import Counter,defaultdict
import re,math
def flat(t):return ''.join(t.split())
def _box(b):return bool(b and len(b)==4 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in b) and b[2]>b[0] and b[3]>b[1])
def _data(t):
    raw=t.get('physical_text');boxes=t.get('cell_boxes');headers=t.get('header_boxes')
    if not raw or not boxes or not headers or not _box(t.get('bbox')) or not all(isinstance(x,str)for x in raw):return
    if t.get('method') not in ('merged_cell_rectangles_and_header_paths','ruled_lines','merged_cells','ruled'):return
    labels=t.get('columns',[]);rows=t.get('rows',[])
    if len(rows)!=len(boxes) or len(rows)<2 or not 2<=len(labels)<=42 or len(raw)>2500:return
    header=raw[:len(headers)];data={}
    if not all(_box(b) for b in headers):return
    for row,mark in zip(rows,boxes):
        if len(row)!=len(mark)or len(row)!=len(labels):return
        for s,b in zip(row,mark):
            if not isinstance(s,str)or not _box(b)or data.setdefault(tuple(b),s)!=s:return
    if len(header)+len(data)!=len(raw):return
    reduced=[v for i,v in enumerate(labels)if not i or v!=labels[i-1]]
    if list(map(flat,reduced))!=list(map(flat,header)):return
    if Counter(map(flat,data.values()))!=Counter(map(flat,raw[len(headers):])):return
    return header,list(data.values())
def _matches(lines,target):
    text=''.join(lines)
    # Cell lines remain consecutive substrings in their order. Neighbouring
    # columns may interleave on another physical baseline, never inside a word.
    if Counter(text)!=Counter(flat(''.join(target))):return False
    for cell in target:
        pos=0
        for x in cell.splitlines():
            v=flat(x)
            if not v:continue
            a=text.find(v,pos)
            if a<0:return False
            pos=a+len(v)
    # Repeated values must fit without reusing an occurrence.
    tokens=Counter(flat(x) for c in target for x in c.splitlines()if flat(x))
    return all(n<=text.count(q) for q,n in tokens.items())
def transcript(t,lines):
    if not lines or len(lines)>900:return
    pieces=_data(t)
    if not pieces:return
    top,body=pieces
    size=len(flat(''.join(top)));bottom=len(flat(''.join(body)))
    if size<4 or bottom<12:return
    rows=list(map(flat,lines));hits=[]
    for a,first in enumerate(rows):
        if not first or len(first)>size:continue
        j=a;total=0
        while j<min(len(rows),a+7)and total<size:
            total+=len(rows[j]);j+=1
        if total!=size or not _matches(rows[a:j],top):continue
        b=j;total=0
        while b<len(rows)and total<bottom:
            total+=len(rows[b]);b+=1
        if total==bottom and _matches(rows[j:b],body):
            digits=lambda items:Counter(re.findall(r'\d+(?:[,.]\d+)*',' '.join(items)))
            if digits(lines[a:j])==digits(top) and digits(lines[j:b])==digits(body):hits.append((a,b))
    return hits[0] if len(hits)==1 else None
def locate(table,candidates,passages):
    if not table.get('physical_text') or len(candidates)<2:return
    hit=[k for k in candidates if not any(passages[k].get(f)for f in
        ('incomplete_extraction','extraction_warnings','ambiguous_panel','ocr','unresolved_columns','unreadable_page','layout_role'))
        and transcript(table,passages[k]['text'].splitlines())]
    if len(hit)==1:return hit[0]

_NAME=re.compile(r'([가나다라마바사아자차카타파하]|\d{1,2})[.)]\s*([가-힣A-Za-z][가-힣A-Za-z0-9 /·ㆍ]{1,26})')
def _caption(passages,refs,key,t):
    """One heading, above the matching table, within one normal line gap."""
    lines=passages[key]['text'].splitlines()
    i=t['coordinate_transcript'][0]
    if i:
        ref=key;title=lines[i-1].strip()
    elif refs.index(key):
        ref=refs[refs.index(key)-1]
        title=passages[ref]['text'].strip()
    else:return
    name=_NAME.fullmatch(title)
    if not name or len(flat(name[2]))<2 or name[2].endswith(('필수','사항','경우')):return
    top=t['bbox'];p=passages[ref]
    if p.get('ocr') or p.get('extraction_warnings')or p.get('ambiguous_panel'):return
    boxes=[a['bbox'] for a in p.get('layout_evidence',[]) if _box(a.get('bbox')) and not any(a.get(k)for k in
        ('origin','reading_order_inferred','parallel_segments')) and flat(a['text'])==flat(title)]
    if len(boxes)!=1:return
    l,y,r,b=boxes[0];h=b-y
    if h<5 or not (0<=top[1]-b<1.65*h and abs(l-top[0])<2.35*h and r<=top[2]):return
    return dict(ref=ref,text=title,name=name[2],label=name[1],bbox=boxes[0])
def assign(passages):
    buckets=defaultdict(list)
    for k,p in passages.items():buckets[p['page'],p.get('column')].append(k)
    history=[]
    for refs in buckets.values():
        groups=defaultdict(list)
        for key in refs:
            v=passages[key]
            if any(v.get(k) for k in ('ocr','incomplete_extraction','unresolved_columns','ambiguous_panel','extraction_warnings')):continue
            for table in v.get('table_context',[]):
                if not table.get('physical_text')or not table.get('columns'):continue
                groups[tuple(flat(q)for q in table['columns'])].append((key,table))
        for candidates in groups.values():
            if len(candidates)>20:continue
            chosen=[]
            for key,t in candidates:
                if not _data(t):continue
                dest=locate(t,refs,passages) if len(refs)>1 else key
                if not dest:continue
                span=transcript(t,passages[dest]['text'].splitlines())
                if span:chosen.append((key,dest,span,t))
            # Reject two independently printed tables resolving to the
            # same block or order inconsistent with their page positions.
            if not chosen:continue
            chosen.sort(key=lambda row:row[3]['bbox'][1])
            if any(a[3]['bbox'][3]>b[3]['bbox'][1]+1 or refs.index(a[1])>refs.index(b[1])
                   or (a[1]==b[1]and a[2][1]>b[2][0]) for a,b in zip(chosen,chosen[1:])):continue
            caps=[]
            for key,dest,span,t in chosen:
                if key!=dest:
                    passages[key]['table_context'].remove(t)
                    if not passages[key]['table_context']:passages[key].pop('table_context')
                    passages[dest].setdefault('table_context',[]).append(t)
                    history.append((key,dest,span))
                t['coordinate_transcript']=list(span)
                import printed_choices
                printed_choices.mark(t)
                caps.append(_caption(passages,refs,dest,t))
            if not (len(chosen)==len(candidates)>=2 and all(caps)):continue
            if len(set(a['name']for a in caps))!=len(caps):continue
            def index(x):
                return int(x)if x.isdigit()else '가나다라마바사아자차카타파하'.index(x)+1
            if any(index(a['label'])+1!=index(b['label'])or a['label'].isdigit()!=b['label'].isdigit()for a,b in zip(caps,caps[1:])):continue
            for (*_,t),c in zip(chosen,caps):
                t['printed_caption']=dict(c,siblings=[v['name']for v in caps if v!=c])
    return history

def bind(units):
    # Captions remain real units, not a generated prefix on the row.
    by_ref=defaultdict(list)
    for k,u in units.items():
        if not any(u.get(j)for j in ('table_cells','source_quality','parent_id','ocr','unresolved_columns')):
            by_ref[u['source']].append(k)
    for k,u in units.items():
        c=u.get('printed_caption')
        if not c:continue
        hits=[v for v in by_ref[c['ref']]if flat(units[v]['text'])==flat(c['text']) and units[v]['page']==u['page']]
        if len(hits)==1:u['matrix_heading']=hits[0]

def check(units,answer):
    known={flat(u['printed_caption']['name'])for u in units if u.get('matrix_heading')}
    if not known:return []
    others={flat(s)for u in units if u.get('matrix_heading') for s in u['printed_caption']['siblings']}-known
    txt=flat(answer)
    if any(n in txt and not any(n in k for k in known) for n in others):
        return ['같은 열 이름을 쓰는 다른 표의 제목과 섞였어요.']
    return []
def attach(spans,keys,units,core):
    seen={q['id']for q in spans}
    for k in list(dict.fromkeys(units[s['id']].get('matrix_heading')for s in spans)):
        if k and k not in seen and k in keys:
            ext=core.original_spans([dict(i=keys.index(k)+1,q=units[k]['text'])],keys,units)
            if ext:spans=spans+ext
    return spans
def guidance(data,units,numbers,active):
    import step_frames
    step_frames.guidance(data,units,numbers,active)
    import referenced_lists
    referenced_lists.guidance(data,units,numbers,active)
    import printed_choices
    printed_choices.guidance(data,units,numbers,active)
    import exact_examples
    exact_examples.guidance(data,units,numbers,active)
    groups=defaultdict(list)
    for k in sorted(active):
        owner=units[k].get('matrix_heading')
        if owner:
            for n in numbers.get(owner,[]):groups[n].extend(numbers.get(k,[]))
    if groups:
        data['이름이같은표']=dict(머리와행={head:sorted(z)for head,z in groups.items()},읽는법='왼쪽 번호가 표 앞에 적힌 이름이다. 그 옆 번호만 이 이름에 속한다. 같은 이름의 열이 반복돼도 표마다 대상과 조건이 다르다. 해당하는 이름과 함께 설명해라.')
