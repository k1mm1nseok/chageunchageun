"""Resolve a folded sheet with a procedure, contact panel and cover.

A conventional multi-column page is handled elsewhere. Both independent
PDF decoders must assign all its words to the same sides. Keep all text
and all original boxes, including small icon labels and the actual footer.
"""
import re,math
from statistics import median
from collections import Counter
from spread_geometry import digest
def box(v):return v['bbox']
def width(v):return box(v)[2]-box(v)[0]
def ht(v):return box(v)[3]-box(v)[1]
def compact(r):return ''.join(r.split())
def strip(rows):return ''.join(compact(v['text'])for v in rows)
def sorted_lines(rows):return sorted(rows,key=lambda v:(box(v)[1],box(v)[0]))
def cut_groups(side):
    rows=sorted_lines(side)
    typ=median(map(ht,rows))
    last=-1000
    for v in rows:
        if box(v)[1]-last>max(.85*typ,5):
            if last>-1000:yield group
            group=[]
        group.append(v);last=max(last,box(v)[3])
    yield group
def pair_sides(rows,w):
    # A whitespace lane inside a measured row, not an implicit table.
    if len(rows)<2:return
    xs=sorted(rows,key=lambda v:box(v)[0]);right=-1
    partitions=[]
    for j,x in enumerate(xs):
        gap=box(x)[0]-right
        right=max(right,box(x)[2])
        if j and gap>w*.034:
            l,r=sorted_lines(xs[:j]),sorted_lines(xs[j:])
            if not all(re.search('[가-힣A-Za-z0-9]',strip(g)) for g in [l,r]):continue
            if min(max(box(a)[3]for a in l),max(box(a)[3]for a in r))<=max(box(l[0])[1],box(r[0])[1]):continue
            if len(l)>5 or len(strip(l))>32 or len(strip(r))<4:continue
            partitions.append((l,r))
    if len(partitions)==1:return partitions[0]
def collapse(group):
    import panel_flow as pf
    return pf.merge(group,max(4,max(box(v)[2]for v in group)-min(box(v)[0]for v in group)))
def label_ok(s):
    return bool(len(s)>1 and len(s)<=26 and re.search('[가-힣]',s)and not re.search(r'http|^[①-⑳]|[?。!]|[다요][.]$',s))
def align(rows,w):
    groups=list(cut_groups(rows))
    if not 4<=len(groups)<=22:return
    pairs=[pair_sides(v,w)for v in groups]
    active=[v for v in pairs if v and label_ok(strip(v[0]))]
    if len(active)<3:return
    centers=[(min(box(a)[0]for a in l)+max(box(a)[2]for a in l))/2 for l,r in active]
    mid=median(centers)
    if mid>w*.38:return
    results=[];count=0
    for g,p in zip(groups,pairs):
        if p:
            l,r=p;cent=(min(box(a)[0]for a in l)+max(box(a)[2]for a in l))/2
            if abs(cent-mid)<w*.055 and label_ok(strip(l))and any(len(compact(v['text']))>=6 for v in r):
                if len(l)>1 and any(q['text'].strip().endswith(('다.','요.'))for q in l):return
                results.append(dict(label=l,details=collapse(r)));count+=1;continue
            # Short parallel picture labels in the same horizontal band.
            if len(g)>=4 and all(len(compact(z['text']))<10 for z in g):
                results.append(dict(labels=[l,r]));continue
        results.append(dict(lines=collapse(g)))
    if count<3:return
    return results
def members(group):
    if 'label'in group:return group['label']+group['details']
    if 'labels'in group:return sum(group['labels'],[])
    return group['lines']
def plausible(middle,face,height):
    t=' '.join(v['text']for v in middle)
    if not 2<=len(middle)<=10 or len(t)>205 or not re.search(r'\w+[.]\w+[.](?:kr|com|org)|https?://|0?\d{2,4}[-)]\s*\d{3,4}',t):return
    if re.search('신청기간|마감|대상자|기한|이상|이하|월요일|화요일|정류|신청서류|기준|면제|제외|특례|납부',t):return
    title=strip(face)
    if not 2<=len(face)<=13 or len(title)>140 or not re.search('[가-힣]{3}',title):return
    if re.search('제외|미만|이상|기준일|이전|까지|불가|[0-9]+시|[0-9]+일',title):return
    # A short repeated slogan on the reverse panel can also belong to
    # a title made from paths. Never synthesize words absent from text.
    return bool(max(map(ht,face))>height*.04 or any(len(compact(v['text']))>=5 and compact(v['text']) in title for v in middle))
def bordered(tables,cols,w,h):
    # A table crossing folds is a veto. A decorative outer frame is
    # admissible only if it covers a complete panel as a single cell.
    for t in tables:
        if t.get('rows')or t.get('kind')!='cell_grid' or not 1<=len(t.get('cells',[]))<=3:return False
        owners=set()
        for cell in t['cells']:
            x,y,z,b=box(cell)
            if b-y<.77*h or z-x<.23*w or z-x>.39*w:return False
            hits=[i for i,c in enumerate(cols)if digest(cell['text'])==digest(strip(c))]
            if len(hits)!=1 or hits[0]in owners:return False
            for v in cols[hits[0]]:
                l,a,r,d=box(v)
                if l<x-1 or r>z+1 or a<y-1 or d>b+1:return False
            owners.add(hits[0])
    return True
def resolve(rows,w,h,source,proof,tables):
    import panel_flow as pf
    if not (20<=len(rows)<=250 and 1.15<=w/h<=1.88 and pf.match(rows,source)):return
    for spec in proof:
        cuts=spec.get('cuts',[]);regions=spec.get('panels',[])
        if len(cuts)!=2 or len(regions)!=3 or any(v['tables']for v in regions[:2]):continue
        if regions[-1]['tables']and not regions[-1].get('empty_footer'):continue
        def confirmed(i,c):
            bucket=regions[i];key=digest(strip(c))
            if key==bucket['fingerprint']:return True
            return i==2 and key==bucket.get('overprint')and digest(strip(c)*2)==bucket['fingerprint']
        if any(abs(c/w-(i+1)/3)>.06 for i,c in enumerate(cuts)):continue
        limits=[-2,*cuts,w+2]
        cols=[sorted_lines([u for u in rows if box(u)[0]>=a and box(u)[2]<=b])for a,b in zip(limits,limits[1:])]
        if sum(map(len,cols))!=len(rows)or any(not c or not confirmed(i,c)for i,c in enumerate(cols)):continue
        if any(min(box(x)[0]for x in b)-max(box(x)[2]for x in a)<.022*w for a,b in zip(cols,cols[1:])):continue
        l,mid,r=cols
        if len(l)<15 or not pf.article(l,w)or not plausible(mid,r,h)or not bordered(tables,cols,w,h):continue
        obj=align(l,w/3)
        if not obj:continue
        left=[v for g in obj for v in members(g)]
        parts=[left,collapse(mid),collapse(r)]
        if not all(confirmed(i,c)for i,c in enumerate(parts)):continue
        return dict(panels=parts,cuts=cuts,split=cuts[0],width=w,fold_count=3,exterior_parts=obj,verified_glyph_count=len(pf.compact(source)),height=h)
def parts(plan):
    records=[];l,m,r=plan['panels']
    def append(s,items,num,**extra):
        records.append((s,dict(column=num,reading_layout='independent_panels',print_span=[
          min(box(a)[1]for a in items),max(box(a)[3]for a in items)],**extra)))
    def lines(items):return '\n'.join(z['text']for z in items)
    if max(map(ht,r))>plan['height']*.04:
        append(lines(r),r,3,panel_heading=lines(r),verified_fold_face=[box(z)for z in r])
    else:append(lines(r),r,3)
    for g in plan['exterior_parts']:
        data=members(g)
        if 'label'in g:
            name=' '.join(z['text']for z in g['label'])
            s=name+'\n'+lines(g['details'])
            append(s,data,1,printed_band=name)
        elif 'labels'in g:
            # Two captions placed under separate pictures are not
            # consecutive ways of naming one subject. Each keeps its own
            # text, bounds and ID even if they have the same baseline.
            for group in g['labels']:
                append(' '.join(z['text'] for z in group),group,1,
                    parallel_caption=[box(z) for z in group])
        else:append(lines(data),data,1)
    append(lines(m),m,2)
    assert Counter(compact(''.join(p for p,_ in records)))==Counter(strip(l+m+r))
    return records
