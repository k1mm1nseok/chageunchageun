"""Separate two framed text panels between a common opening and footer.

The bands are visible enclosures, *not* white space inferred between
two columns of figures. Require two independent text readers to put
exactly the same characters in each of four regions. Full-width reading
continues above and below. Native cell grids block this conversion.
"""
import re
from statistics import median
from collections import Counter
from spread_geometry import digest

def frames(page):
    w,h=float(page.width),float(page.height)
    if not (300<=w<=2000 and .46<=w/h<=1.45):return []
    boxes=set()
    for shape in [*page.rects,*page.curves]:
        if not (h*.32<=shape['height']<=h*.875 and w*.28<=shape['width']<=w*.62):continue
        box=tuple(round(float(shape[k]),1)for k in ('x0','top','x1','bottom'))
        if box[1]<h*.065 or box[3]>h*.98 or not shape.get('fill') and not shape.get('stroke'):continue
        if shape.get('pts') and len(shape['pts'])>70:continue
        boxes.add(box)
        if len(boxes)>25:return []
    pairs=set()
    for a in boxes:
        for b in boxes:
            if not .005*w<=b[0]-a[2]<=.115*w:continue
            if abs(a[1]-b[1])>h*.014 or abs(a[3]-b[3])>h*.014:continue
            if a[0]>w*.18 or b[2]<w*.82:continue
            y=max(a[1],b[1]);end=min(a[3],b[3]);middle=(a[2]+b[0])/2
            if .32*w<middle<.68*w:pairs.add((y,end,middle))
    return sorted(pairs)

def section(x,y,r,b,top,bottom,split,margin=0):
    if b<top:return 2
    if y>bottom:return 3
    if y<top or b>bottom:return
    if r<split-margin:return 0
    if x>split+margin:return 1

def collect(page):
    boxes=frames(page)
    if len(boxes)!=1:return
    a,b,cut=boxes[0];w=float(page.width)
    parts=[[]for _ in range(4)]
    if len(page.chars)>12500:return
    for glyph in page.chars:
        if not glyph['text'].strip():continue
        if not glyph.get('upright',True):return
        slot=section(glyph['x0'],glyph['top'],glyph['x1'],glyph['bottom'],a,b,cut,w*.009)
        if slot is None:return
        parts[slot].append(glyph['text'])
    if min(map(len,parts[:2]))<65 or not parts[2]:return
    return dict(top=a,bottom=b,cut=cut,checks=list(map(lambda p:digest(''.join(p)),parts)))

def plan(rows,w,h,source,proof,obstacles):
    from panel_flow import compact,match,merge
    if not proof or not 18<=len(rows)<=420:return
    a,b,cut=[proof[k]for k in ('top','bottom','cut')]
    if not 0<a<b<h or not .32*w<cut<.68*w:return
    for item in obstacles:
        if item.get('rows'):return
        for cell in item.get('cells',[]):
            box=cell.get('bbox')
            if not box or box[3]<=a or box[1]>=b:continue
            # A frame around the entire page is not an interior table row.
            if box[0]<.04*w and box[2]>.96*w and box[1]<=a-5 and box[3]>=b+5:continue
            return
    groups=[[]for i in range(4)]
    copies=[dict(z)for z in rows]
    for v in copies:
        j=section(*v['bbox'],a,b,cut,w*.009)
        if j is None:return
        groups[j].append(v)
    if [digest(''.join(t['text'] for t in z))for z in groups]!=proof['checks']:return
    if not match(copies,source,verbatim=True):return
    panels=[merge(g,v)for g,v in zip(groups,[cut,w-cut,w,w])]
    ht=lambda z:z['bbox'][3]-z['bbox'][1]
    base=median(ht(u)for z in panels[:2] for u in z)
    if base<3:return
    for p in panels[:2]:
        if len(p)<5 or len(compact(p[0]['text']))>52 or ht(p[0])<.97*base:return
        if sum(len(compact(v['text']))>=11 and len(re.findall('[가-힣]',v['text']))>=9 for v in p[1:])<3:return
        if not re.search('[가-힣]{2}',p[0]['text']):return
        if re.search(r'(신구조문|서명란|서명또는|개정안|변경전|변경후|전후비교|개정전|개정후|구분금액|종전현행|수정안)',compact(''.join(v['text'] for v in p))):return
    if compact(panels[0][0]['text'])==compact(panels[1][0]['text']):return
    if Counter(compact(source))!=Counter(compact(''.join(x['text']for p in panels for x in p))):return
    return dict(panels=panels,split=cut,cuts=[cut],width=w,fold_count=2,
                inset_frames=True,verified_glyph_count=len(compact(source)),inset_top=a,inset_end=b)

def content(plan):
    panels=plan['panels'];out=[]
    ht=lambda z:z['bbox'][3]-z['bbox'][1]
    base=median(ht(u)for z in panels[:2] for u in z)
    for slot in [2,0,1,3]:
        p=panels[slot]
        if not p:continue
        starts=[0]
        for i,r in enumerate(p[1:],1):
            gap=r['bbox'][1]-p[i-1]['bbox'][3]
            if '   ' in r['text'] and '   ' in p[i-1]['text'] and re.match(r'^\d',r['text']):continue
            if gap>1.56*base or gap>.68*base and ht(r)>base*1.13:starts.append(i)
        for a,b in zip(starts,starts[1:]+[len(p)]):
            block=p[a:b]
            low=min(v['bbox'][1]for v in block);high=max(v['bbox'][3]for v in block)
            text='\n'.join(v['text']for v in block)
            meta=dict(column=slot+1,print_span=[low,high],reading_layout='inset_frame')
            out.append((text,meta))
    return out
