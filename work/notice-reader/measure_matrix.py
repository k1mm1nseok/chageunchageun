"""Prove a multi-key statistical table before transcribing it.

A merged *label* supplies exactly the rows inside its printed bounding box.
Do not infer a group from a previous label or copy a measure across rows.
A second text extraction must confirm both the region and the ordered runs
of numbers. An incomplete match leaves the table for regular review.
"""
import re
from collections import defaultdict
import numeric_panels as numeric
from source_matrix import physical_row_span
tight=numeric.compact
clean=numeric.clean
RISK=('ocr','ambiguous_panel','incomplete_extraction','unreadable_page','unresolved_columns','extraction_warnings','source_quality','diagram_context')
def measure_edge(rows):
    for j in range(len(rows[0])):
        if all(numeric.value_or_mark(v) for row in rows for v in row[j:]):
            return j
def closed_grid(table,pivot):
    rows=table['rows'];cells=table.get('cell_boxes');heads=table.get('header_boxes')
    if not cells or len(rows)!=len(cells) or not heads or len(heads)!=len(rows[0]):return False
    if any(not c or len(c)!=4 for c in heads) or any(len(r)!=len(heads) or any(not c or len(c)!=4 for c in r) for r in cells):return False
    heads=sorted(heads,key=lambda c:c[0])
    def eq(a,b):return abs(a-b)<.4
    if any(not eq(a[2],b[0])for a,b in zip(heads,heads[1:])):return False
    if any(not eq(h[1],heads[0][1])or not eq(h[3],heads[0][3]) for h in heads):return False
    bottom=heads[0][3];claimed={};bands=[]
    for boxes,row in zip(cells,rows):
        start,finish=boxes[pivot][1],boxes[pivot][3]
        if finish-start<2 or not eq(start,bottom):return False
        for j,(c,h,v)in enumerate(zip(boxes,heads,row)):
            if not eq(c[0],h[0]) or not eq(c[2],h[2]):return False
            if c[1]>start+.4 or c[3]<finish-.4:return False
            if j>=pivot and (not eq(c[1],start) or not eq(c[3],finish)):return False
            if claimed.setdefault(tuple(c),v)!=v:return False
        bottom=finish;bands.append((start,finish))
    for j in range(pivot):
        prev=None
        for boxes,(top,base)in zip(cells,bands):
            c=boxes[j]
            if prev is None or c!=prev:
                if not eq(c[1],top) or (prev is not None and not eq(prev[3],top)):return False
                prev=c
        if not eq(prev[3],bottom):return False
    return True
def record_header(cols):
    if len(set(map(tight,cols)))!=len(cols):return False
    return all(numeric.regular(c) and re.fullmatch(r'[가-힣a-zA-Z0-9/·()\[\] ,㎡%~._\-\n]{1,30}',c) and not re.search(r'연락|참조|비고|서명|주민번호|전화|개인정보|본문|참고|안내문',c)for c in cols)
def ordered(passage,rows,pivot,boxes):
    # The numeric fields are a verbatim suffix of each printed record;
    # a second, independent reader must have them in the same order.
    stream=[clean(x).split()for x in passage if tight(x)]
    last=-1;indices=[]
    for row in rows:
        suffix=[tight(v) for v in row[pivot:] if tight(v)]
        if not suffix:return False
        i=next((idx for idx in range(last+1,len(stream)) if stream[idx][-len(suffix):]==suffix),None)
        if i is None:return False
        last=i;indices.append(i)
        stream[i]=stream[i][:-len(suffix)]
    # The independent text stream can print a multi-line label at the
    # middle of a vertical merge, possibly between two numeric records.
    # Account for every character once, inside that rectangle's row band.
    spans=defaultdict(list)
    for i,row in enumerate(boxes):
        for j,c in enumerate(row[:pivot]):spans[(j,tuple(c))].append(i)
    words=[''.join(ls)for ls in stream]
    requests=[]
    for (j,c),ii in spans.items():
        lo=indices[ii[0]-1]+1 if ii[0] else 0
        hi=indices[ii[-1]+1] if ii[-1]+1<len(rows) else len(words)
        v=rows[ii[0]][j]
        requests.append((hi-lo,-len(tight(v)),j,lo,hi,v))
    for _,__,j,lo,hi,label in sorted(requests):
        for s in label.splitlines():
            token=tight(s)
            if not token:continue
            pos=next((k for k in range(lo,hi) if token in words[k]),None)
            if pos is None:return False
            words[pos]=words[pos].replace(token,'#',1)
            lo=pos
    return not any(w.strip('#')for w in words)
def plan(p,table,passages):
    if table.get('method') not in ('merged_cell_rectangles_and_header_paths','pdf_coordinates_and_full_width_row_boundaries'):return
    cols=table.get('columns',[]);rows=table.get('rows',[])
    if not 3<=len(cols)<=10 or not 3<=len(rows)<=160 or not record_header(cols):return
    if any(len(r)!=len(cols) or any(not isinstance(v,str)for v in r)for r in rows):return
    pivot=measure_edge(rows)
    if not pivot or not 1<=pivot<=4 or len(cols)-pivot<2:return
    # Statistical lookup: allow names and codes, not narrative / rules.
    if not any(re.search(r'수$|명$|금$|요금|금액|비용|인원|정원|규모|가격|비율|률|율|면적|평균|일수|점수|달성|합계|실적|참여|건수|현황|세대|부담|입장|가구|원$|인구|배정|공급|연도|[0-9]년|[0-9]월',tight(h)) for h in cols[pivot:]):return
    keys=set()
    for r in rows:
        levels=tuple(map(tight,r[:pivot]))
        if levels in keys or any(not v or len(v)>52 or not re.search('[가-힣A-Za-z0-9]',v) or re.search('[#]|위반|다만|경우|불가|예외|[※*†①-⑳]|해당하|한함|제외|미만|이상|초과|포함|해야|제출|기재|입니다|할수|우선순위',v) for v in levels):return
        if not any(re.search('[가-힣a-zA-Z]',v)for v in levels):return
        if not any(numeric.one_value(v)for v in r[pivot:]):return
        keys.add(levels)
    if not closed_grid(table,pivot):return
    siblings=[q for q in passages.values() if q.get('page')==p.get('page') and q.get('column')==p.get('column')]
    if any(q.get(k) for q in siblings for k in RISK):return
    lines=[line for q in siblings for line in q.get('text','').splitlines()]
    hit=physical_row_span(table,lines)
    if not hit or not ordered(lines[hit[0]+1:hit[1]],rows,pivot,table["cell_boxes"]):return
    # Do not replace a chronologically ordered list with a single rate.
    labels=[clean(h)for h in cols]
    return [dict(kind='matrix',heading=labels[0]+'별 현황',fields=[(h,clean(v)or '빈칸') for h,v in zip(labels,r)],paths=[[h]for h in labels],key_columns=pivot,projection='ordered_measures')for r in rows]
