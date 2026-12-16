"""Lossless numeric matrices with repeated, multi-level header bands.

Only native PDF grids. A route through this module must agree with a second
PDF parser on *every* header character and *every* row in order. Source
coordinates, empty fields, printed numbering and units are not converted.
"""
import re
from collections import Counter
def compact(x):return ''.join(x.split())
def clean(x):return ' '.join(x.split())
def one_value(t):
    return re.fullmatch(r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d{1,15})(?:[.]\d{1,6})?(?:원|명|%|점|개|건|석|회|시간|분|만원|천원|인|일|대|㎞|km|㎡)?',compact(t))
# A dash is a printed symbol, not a zero, a sign, or a blank inferred
# from the adjoining household. Keep the original glyph all the way to the UI.
PRINTED_MARKS=frozenset(('-', '–', '—', '−', '―', '－'))
def value_or_mark(v):
    return not v.strip() or v.strip() in PRINTED_MARKS or bool(one_value(v))

def record_like(cells):
    # Reject a possible record even if a footnote, unknown glyph, or a unit
    # suffix prevented exact parsing. Never promote such a row into every
    # column heading of the rows below it.
    vals=[compact(x or '') for x in cells[1:] if compact(x or '')]
    if len(vals)<2:return False
    numeric=sum(bool(re.fullmatch(r'(?:[+−-]?\d[\d,.]*(?:[가-힣%]{0,3})?[※*†‡¹²³⁺]?|[-–—−―－])',v)) for v in vals)
    return numeric>=2 and numeric*2>=len(vals)
def regular(s):
    if len(s)>46 or not re.search(r'[A-Za-z가-힣%]',s):return False
    return not re.search(r'이상|이하|초과|미만|제외|한함|유의|방법|조건|해당|제출|기간|부터|까지|다만|따라|하는|되며|신청할|예외|할인된|※|[＊*]',s)
def panel(rows,values,start,stop,number):
    # An entire run of non-empty physical rows, not a sample.
    # Allow blank margin columns only if no header or row has any text.
    active=[j for j in range(len(values[start])) if any(compact(r[j] or '')for r in values[start:stop])]
    if not 3<=len(active)<=10 or active!=list(range(active[0],active[-1]+1)):return
    def is_data(i):
        line=[values[i][j]or '' for j in active]
        return (all(rows[i].cells[j]for j in active) and 1<=len(compact(line[0]))<=18 and
                re.fullmatch(r'[가-힣0-9A-Za-z ().%/+~\-]{1,32}',clean(line[0]))and
                not re.search(r'제외|단,|주석|(?:등|이상|이하|미만|초과)인 경우',line[0])and
                sum(bool(one_value(v)) for v in line[1:])>=2 and all(value_or_mark(v)for v in line[1:]))
    middle=next((i for i in range(start,stop) if is_data(i)),stop)
    if not (1<=middle-start<=3 and 4<=stop-middle<=200):return
    if any(record_like([values[i][j] for j in active])for i in range(start,middle)):return
    if not all(is_data(i) for i in range(middle,stop)):return
    # A row of column headers such as (구분 | 1인 | 2인 | 3인) is
    # not a data record. Defer it to the general physical grid parser.
    if compact(values[middle][active[0]]) in {'구분','분류','항목','유형','항목명','분야','대상','단위','인원','가구원수','인원수'}:return
    table=[];boxes=[];ids=set()
    for i in range(middle,stop):
        placed=[list(rows[i].cells[j])for j in active]
        row=[clean(values[i][j] or '') for j in active]
        key=compact(row[0])
        if key in ids:return
        ids.add(key)
        if any(abs(a[2]-b[0])>.35 for a,b in zip(placed,placed[1:])):return
        if any(abs(c[1]-placed[0][1])>.35 or abs(c[3]-placed[0][3])>.35 for c in placed):return
        if boxes:
            if any(abs(a[0]-b[0])>.35 or abs(a[2]-b[2])>.35 or abs(a[3]-b[1])>.35 for a,b in zip(boxes[-1],placed)):return
        table.append(row);boxes.append(placed)
    if not all(any(row[j] for row in table) for j in range(len(active))):return
    left,right=boxes[0][0][0],boxes[0][-1][2]
    head=[]
    for i in range(start,middle):
        for j in active:
            c=rows[i].cells[j];v=clean(values[i][j] or '')
            if not c:
                if v:return
                continue
            if c[0]<left-.35 or c[2]>right+.35 or c[3]>boxes[0][0][1]+.35:return
            head.append(dict(text=v,box=list(c)))
    if not head:return
    top=min(z['box'][1] for z in head)
    vertical=[c[0]for c in boxes[0]]+[right]
    if any(min(abs(h['box'][i]-x)for x in vertical)>.4 for h in head for i in (0,2)):return
    headers=[];used=set();paths=[]
    for l,y,r,b in boxes[0]:
        seq=sorted([i for i,h in enumerate(head)if h['box'][0]<=l+.35 and h['box'][2]>=r-.35],key=lambda i:head[i]['box'][1])
        if not seq or abs(head[seq[0]]['box'][1]-top)>.35 or abs(head[seq[-1]]['box'][3]-y)>.35:return
        if any(abs(head[a]['box'][3]-head[b]['box'][1])>.35 for a,b in zip(seq,seq[1:])):return
        used.update(seq)
        segments=[head[j]['text']for j in seq if head[j]['text']]
        if len(seq)!=len(segments) and (len(segments)!=1 or head[seq[0]]['text']!=segments[0] or
             any(abs(head[h]['box'][0]-l)>.35 or abs(head[h]['box'][2]-r)>.35 for h in seq)):return
        label=' / '.join(segments)
        if not regular(label):return
        headers.append(label);paths.append(segments)
    if len(used)!=len(head) or len(set(map(compact,headers)))!=len(headers):return
    return dict(page=number,bbox=[left,top,right,boxes[-1][-1][3]],method='physical_numeric_bands',
                columns=headers,rows=table,cell_boxes=boxes,header_paths=paths,
                header_boxes=[a['box']for a in head],physical_headers=[a['text']for a in head],
                physical_text=[a['text']for a in head]+[c for row in table for c in row])

def read_numeric(page,table,n):
    if len(table.rows)<5 or len(table.rows)>360:return
    real=table.extract()
    if (not real or sum(map(len,real))>4000 or any(len(r)!=len(real[0])for r in real) or
         sum(bool(v and one_value(v)) for row in real for v in row)<9):return
    groups=[];left=None
    for i,line in enumerate(real+[[]]):
        if any(compact(v or '') for v in line):
            if left is None:left=i
        elif left is not None:
            hit=panel(table.rows,real,left,i,n)
            if not hit:return
            groups.append(hit);left=None
    return groups or None

def span(table,lines):
    """Match one full grid to a contiguous exact text passage. Require
    boundaries even on a page where the next grid has the same dimensions.
    """
    if not table.get('physical_headers') or not table.get('cell_boxes'):return
    wanted=[''.join(map(compact,row)) for row in table['rows']]
    source=[compact(z)for z in lines];m=len(wanted)
    heads=table['physical_headers'];amount=sum(len(compact(v))for v in heads)
    found=[]
    for i in range(1,len(lines)-m+1):
        if source[i:i+m]!=wanted:continue
        for k in range(i-1,max(i-12,-1),-1):
            top=''.join(source[k:i])
            if len(top)>amount:break
            if len(top)!=amount:continue
            if Counter(top)!=Counter(''.join(map(compact,heads))):continue
            # Header cells can wrap before other columns. Remove only
            # each exact printed token sequence, longest first.
            rest=top
            for h in sorted(map(compact,heads),key=len,reverse=True):
                if h in rest:rest=rest.replace(h,'',1);continue
                # In multi-level headers one cell may be printed on
                # separate baselines. Match its words in order only.
                if sum(v in rest for v in [h])==0:
                    chunks=re.split(r'(?<=[가-힣])(?=[0-9]+(?:[.%]|$))',h)
                    positions=[];at=0
                    for v in chunks:
                        a=rest.find(v,at)
                        if a<0:break
                        at=a+len(v);positions.append((a,at))
                    if len(positions)!=len(chunks):break
                    for a,b in positions[::-1]:rest=rest[:a]+rest[b:]
            if not rest:found.append((k,i+m))
            break
    if len(found)==1:return found[0]
def projection(table,i):
    names=table['columns'];values=table['rows'][i]
    if (not table.get('header_paths') or not table.get('physical_headers') or len(names)!=len(values)
        or len(values)!=len(table['cell_boxes'][i]) or names!=[' / '.join(path)for path in table['header_paths']]):return
    if any(not value_or_mark(c) for c in values[1:]):return
    # Recheck imported grids from older archives before projecting them.
    for level in range(1,max(len(p) for p in table['header_paths'])):
        if record_like([p[level] if len(p)>level else '' for p in table['header_paths']]):return
    if record_like(['']+[p[-1] for p in table['header_paths'][1:]]):return
    return dict(kind='matrix',fields=[(k,v or '빈칸')for k,v in zip(names,values)],heading=names[0]+'별 기준',
                paths=table['header_paths'])
