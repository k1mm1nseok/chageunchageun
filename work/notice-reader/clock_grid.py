"""Read dense repeated clock grids from vector borders.

Only complete rectangles with independently corroborated printed text are
eligible. A span belongs to the printed rectangle, not to each column it
touches. Day bands and opposite directions keep their own heading paths.
Pages with missing borders, ambiguous or crossed headers use the ordinary
path and keep their source text. No inference from neighbouring pages.
"""
import re
from collections import Counter
def compact(s):return ''.join(s.split())
def tidy(t):return ' '.join((t or '').split())
_CLOCK=re.compile(r'(?<!\d)(?:[012]?\d:[0-5]\d)(?!\d)')
def clocks(text):return _CLOCK.findall(text)
def equal(v,w):return abs(v-w)<1
def split_header(table,rows,cut):
    body=rows[cut:]
    heads=[(box,t) for r in rows[:cut] for box,t in r if t]
    if not heads or any(len(t)>45 or re.search(r'비고란에|예외|제외|경우|대상자|제출|수수료|금지|이내|이상|이하|까지|변경일|날짜만|유의사항',compact(t)) for b,t in heads):return
    # Use every printed grid line. A split can occur only where a top
    # heading starts AND the identifying columns start again.
    columns=table.columns
    if not 4<=len(columns)<=44:return
    # pdfplumber columns report widths based on nonempty row-start cells;
    # a spanning cell can make a column wider than one track.
    xs=sorted({r[0][0]for row in rows for r in row}|{r[0][2]for row in rows for r in row})
    if min(b-a for a,b in zip(xs,xs[1:]))<2:return
    paths=[]
    for a,b in zip(xs,xs[1:]):
        mid=(a+b)/2
        names=[(box,t) for box,t in heads if box[0]<mid<box[2]]
        if not names:
            if any(box[0]<mid<box[2] and t for row in body for box,t in row):return
            names=[((a,0,b,0),'')]
        paths.append(names)
    leaves=[compact(n[-1][1]) for n in paths]
    starts=[p for p,x in enumerate(leaves[:-1]) if leaves[p:p+2]==leaves[:2]]
    if not starts or len(starts)>4:return
    grouped=starts+[len(leaves)]
    if any(y-x<4 for x,y in zip(grouped,grouped[1:])):return
    # No internal spanning group may cross the boundary of the next panel.
    if any(box[0]+1<xs[p]<box[2]-1 for p in starts[1:]for box,t in heads):return
    out=[]
    for s,e in zip(grouped,grouped[1:]):
        left,right=xs[s],xs[e];p=paths[s:e]
        common=[(c,t)for c,t in heads if c[0]>=left-1 and c[2]<=right+1 and
                (c[2]-c[0])>.58*(right-left) and abs(c[1]-table.bbox[1])<1]
        if len(common)>1 or len(starts)>1 and not common:return
        owner=tidy(common[0][1]) if common else ''
        if owner:
            owner=re.sub(r'시\s*간\s*표','시간표',re.sub(r'운\s*행','운행',owner))
        if not re.search('시간|시각|출발|도착|운행|시작|종료|등교|하교|기점|종점|회차|오전|오후|탑승|출근|퇴근|시간표',compact(' '.join(x for g in p for _,x in g))):return
        hboxes=[list(b)for b,t in heads if left-.1<=b[0] and b[2]<=right+.1]
        start=body[0][0][0][1]
        if any(b[3]>start+.8 for b in hboxes):return
        tracks=[(x,y,tuple(tidy(v)for b,v in g if common!=[(b,v)])) for (x,y),g in zip(zip(xs[s:e],xs[s+1:e+1]),p)]
        if any(not v for a,b,v in tracks):return
        # Row identifier columns may be nested under a band in only one panel.
        projected=[]
        for r in body:
            if any(b[0]+1<edge<b[2]-1 for edge in [left,right] for b,t in r if t):return
            row=[(b,t)for b,t in r if left-.1<=b[0] and b[2]<=right+.1]
            if not any(t for _,t in row):continue
            if not any(clocks(t)for _,t in row) or len(row)<3 or not row[0][1]:return
            if any(abs(b[3]-row[0][0][3])>1 or abs(b[1]-row[0][0][1])>1 for b,t in row):return
            if not equal(row[0][0][0],left) or not equal(row[-1][0][2],right):return
            if any(not equal(a[0][2],b[0][0])for a,b in zip(row,row[1:])):return
            names=[];values=[];boxes=[]
            for j,(box,t)in enumerate(row):
                within=[v for x,y,v in tracks if box[0]-.1<=x and y<=box[2]+.1]
                if not within:return
                within=list(dict.fromkeys(within))
                if within==[('',)]:
                    if t:return
                    continue
                if len(within)==1:
                    # Retain original levels of the header paths.
                    caption=' / '.join(within[0])
                else:
                    # One route printed across multiple destinations. No
                    # assignment to an individual stop or fictitious time.
                    if len({v[:-1] for v in within})>1:return
                    caption=' / '.join([*within[0][:-1],'한 칸에 함께 적힌 내용'])
                    # The original header list is kept in the source table.
                    caption+=' ('+', '.join(v[-1] for v in within)+')'
                if j==0 and owner:caption=owner+' / '+caption
                if not t:t=''
                if not caption or len(t)>184:return
                names.append(caption);values.append(t);boxes.append(list(box))
            # A divider under one header may make a populated cell
            # and a completely empty sliver. No text can fill that sliver.
            for k in range(len(names)-1,0,-1):
                if names[k]==names[k-1] and not values[k]:
                    names.pop(k);values.pop(k);boxes.pop(k)
            if len(set(names))<len(names):return
            projected.append((names,values,boxes))
        if not projected:continue
        if len(projected)<3:return
        # Group consecutive rows of the same physical shape only.
        chunks=[]
        for names,values,boxes in projected:
            if not chunks or chunks[-1]['columns']!=names:
                chunks.append(dict(columns=names,rows=[],cell_boxes=[],header_boxes=hboxes,
                    owner_title=owner,method='physical_clock_paths',bbox=[left,table.bbox[1],right,boxes[-1][3]]))
            chunks[-1]['rows'].append(values);chunks[-1]['cell_boxes'].append(boxes)
            chunks[-1]['bbox'][3]=boxes[-1][3]
        out.extend(chunks)
    return out

def read_table(table,number):
    lines=table.extract()
    if not 6<=len(lines)<=135:return
    rows=[[(b,tidy(t))for b,t in zip(r.cells,line)if b]for r,line in zip(table.rows,lines)]
    start=next((i for i,r in enumerate(rows)if len(clocks(' '.join(t for b,t in r)))>=2),None)
    if not start or start>5:return
    end=next((i for i,r in enumerate(rows) if i>=start and (
        (not any(clocks(t) for b,t in r) and sum(bool(t) for b,t in r)<2) or
        len(r)<3)),len(rows))
    if end-start<4:return
    trailing=rows[end] if end<len(rows)and not any(t for b,t in rows[end])else []
    rows=rows[:end]
    body=rows[start:]
    if any(not r or not any(clocks(t)for b,t in r)for r in body):return
    if sum(len(clocks(t))for r in body for b,t in r)<16:return
    grids=split_header(table,rows,start)
    if not grids:return
    text='\n'.join(' '.join(x for _,x in r if x) for r in rows)
    expected=Counter(x for r in body for b,x in r if x)
    actual=Counter(x for g in grids for r in g['rows']for x in r if x)
    if expected!=actual:return
    # No unassigned header symbols or trailing rows in the proof.
    area=[*table.bbox[:3],max(b[3]for b,t in body[-1] if t)]
    if not all(area[0]>=0 and area[1]>=0 and c[1]>=area[1]-.1 and c[3]<=area[3]+.1 for r in rows for c,t in r if t):return
    if trailing and all(abs(b[1]-area[3])<1 for b,t in trailing):area[3]=max(b[3]for b,t in trailing)
    for g in grids:g['page']=number
    return dict(page=number,kind='clock_projection',grid=grids,transcript=text,bbox=area)

def probe(page,number,lines):
    text='\n'.join(lines)
    if len(clocks(text))<16:return
    if not re.search('시간|시각|출발|도착|운행|시작|종료|등교|하교|기점|종점|회차|오전|오후|탑승|출근|퇴근|시간표',compact(text)):return
    tables=page.find_tables({'horizontal_strategy':'lines_strict','vertical_strategy':'lines_strict'})
    candidates=[]
    for t in tables:
        if not 5<=len(t.rows)<=140 or not 4<=len(t.columns)<=44:continue
        if t.bbox[0]<0 or t.bbox[1]<0 or t.bbox[2]>page.width or t.bbox[3]>page.height:continue
        z=read_table(t,number)
        if z:candidates.append(z)
    if len(candidates)==1:return candidates[0]

def match_lines(text,grid):
    """The other parser uses Poppler's native-layout text. Require an
    unambiguous consecutive interval with identical character counts,
    including labels, blanks in headings excepted. Also check every
    complete printed clock value, not just the histogram of its digits."""
    raw=text.splitlines()
    lines=[(j,compact(t))for j,t in enumerate(raw)if t.strip()]
    expected=Counter(compact(grid['transcript']))
    digits=Counter(clocks(grid['transcript']))
    n=expected.total()
    if not digits or n<65:return
    hits=[];total=0;start=0
    for end,(_,s) in enumerate(lines):
        total+=len(s)
        while total>n:
            total-=len(lines[start][1]);start+=1
        if total!=n:continue
        z='\n'.join(raw[lines[start][0]:lines[end][0]+1])
        if Counter(compact(z))!=expected or Counter(clocks(z))!=digits:continue
        hits.append((lines[start][0],lines[end][0]+1))
    if len(hits)==1:return hits[0]

def register(records,passages,exclude):
    """A failed integrity check is a no-op. Preserve the physical article
    text for citation including all header and merged text. Only identified
    table lines are represented by their physical row units once."""
    clean=[row for row in records if row.get('kind')!='clock_projection']
    for rec in records:
        if rec.get('kind')!='clock_projection':continue
        n=rec['page']
        if n in exclude:continue
        keys=[k for k,p in passages.items()if p['page']==n]
        if not keys:continue
        data=[(k,line) for k in keys for line in passages[k]['text'].splitlines()]
        hit=match_lines('\n'.join(line for k,line in data),rec)
        if not hit:continue
        a,b=hit
        selected={k for k,line in data[a:b]}
        if any(any(passages[k].get(f)for f in ('ocr','incomplete_extraction','unresolved_columns','layout_role'))for k in selected):continue
        owner=data[a][0]
        left,top,right,bottom=rec['bbox']
        def inside(box):
            return (box[0]>=left-1.5 and box[2]<=right+1.5 and box[1]>=top-1.5 and box[3]<=bottom+1.5)
        def overlaps(box):
            return (max(left,box[0])<min(right,box[2])-1.5 and max(top,box[1])<min(bottom,box[3])-1.5)
        # Keep an independent table or note on the same page. A partially
        # overlapping table which we cannot separate invalidates the split.
        out=[];ok=True
        for row in clean:
            if row['page']!=n or not row.get('clock_fallback_bbox') or not overlaps(row['clock_fallback_bbox']):
                out.append(row);continue
            if row.get('kind')=='cell_grid':
                if any(overlaps(c['bbox'])and not inside(c['bbox'])for c in row['cells']):
                    ok=False;break
                keep=[c for c in row['cells']if not inside(c['bbox'])]
                if keep:out.append(dict(row,cells=keep))
            elif not inside(row['clock_fallback_bbox']):ok=False;break
        if not ok:continue
        for k in selected:
            rest='\n'.join(line for j,(ref,line) in enumerate(data)if ref==k and not a<=j<b)
            passages[k]['non_grid_text']=rest
            passages[k]['grid_ref']=owner
        passages[owner]['table_context']=rec['grid']
        clean=out
    return clean

def projection(table,i):
    if table.get('method')!='physical_clock_paths':return
    cols=table['columns'];values=table['rows'][i];boxes=table['cell_boxes'][i]
    if not len(cols)==len(values)==len(boxes)or len(values)<2 or not any(clocks(s)for s in values):return
    if any(not label or len(label)>132 for label in cols):return
    if not all(b[0]<b[2] and b[1]<b[3] for b in boxes):return
    if any(f[2]>t[0]+.3 or abs(f[1]-t[1])>.9 or abs(f[3]-t[3])>.9 for f,t in zip(boxes,boxes[1:])):return
    return dict(kind='clock_grid',heading=table['owner_title'] or '시간표',
                fields=[(label,val or '빈칸') for label,val in zip(cols,values)])

def encode(book,units,keys):
    """Factor repeated headers ONLY on the wire. Eligibility and form
    documents keep their independent full source paragraphs. Round-trip
    byte comparison before replacing even one prompt field."""
    from collections import defaultdict
    by=defaultdict(list)
    for n,v in book.raw.items():
        u=units[keys[v['i']-1]]
        if not u.get('clock_verified') or u.get('source_quality'):continue
        table=u.get('table_cells')
        if not table or '\n' in ''.join(table['cells']):continue
        values=[s if s.strip() else '[표시 없음]' for s in table['cells']]
        names=tuple(table['columns'])
        if len(names)!=len(values)or len(names)<4:continue
        text='\n'.join(nm+': '+dt for nm,dt in zip(names,values))
        if text==book.labels[n]:by[names].append((n,values))
    labels=book.labels.copy();headers={}
    for cols,rows in by.items():
        if len(rows)<4:continue
        code='G'+str(len(headers)+1);headers[code]=list(cols)
        for n,values in rows:labels[n]=[code,*values]
    if headers:
        book.payload.update(sources=labels,clock_headers=headers)
