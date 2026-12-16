"""Prove physical print spreads when one side is all cells or contacts.

Complement the paragraph test in panel_flow. The gap must be empty in each
independent extractor. A folded handout's middle may carry only contact
details. A double spread needs independently titled grids or an article
and one ruled table. No splitting of an aligned comparison or a single
matrix. Keep headers inside the same panel as their own cells.
"""
import hashlib,re

def digest(s):
    return hashlib.sha256(''.join(sorted(re.sub(r'[\s\x00-\x1f]','',s))).encode()).hexdigest()

def lanes(chars,width,n):
    occupied=sorted((c['x0'],c['x1']) for c in chars)
    last=-100000
    gaps=[]
    for a,b in occupied:
        if a-last>=max(15,width*.021) and last>0:gaps.append((last,a))
        last=max(last,b)
    cuts=[]
    for i in range(1,n):
        x=i*width/n
        options=[(a,b)for a,b in gaps if (a<=x<=b or abs((a+b)/2-x)<=width*.045)]
        if len(options)!=1:return
        a,b=options[0]
        cuts.append((a+b)/2)
    if cuts!=sorted(set(cuts)):return
    return [0,*cuts,width]

def folding_frame(table,w,h):
    # Some leaflets have crop marks above/below the three full-height
    # paper panels. They are rectangles, but not rows or columns of data.
    rects=[c for r in table.rows for c in r.cells if c and c[3]>.01*h and c[1]<.99*h]
    if len(rects)!=3:return False
    return all(abs(a-j*w/3)<.018*w and abs(r-(j+1)*w/3)<.018*w
            and abs(b)<.01*h and abs(d-h)<.01*h for j,(a,b,r,d) in enumerate(sorted(rects)))

def frame_box(table,w,h):
    """Recognise a full-height stroke masquerading as a multi-row table.
    It must contain exactly one interior rectangle. Every other rectangle
    lies on its outer rim. A real cell within the interior rules it out.
    """
    a,b,c,d=table.bbox
    if c-a<.34*w or d-b<.74*h:return
    rects=[cell for row in table.rows for cell in row.cells if cell]
    center=[q for q in rects if q[2]-q[0]>.32*w and q[3]-q[1]>.71*h]
    if len(center)!=1 or len(rects)<4:return
    l,t,r,end=center[0]
    if not all(0<=delta<=min(12,.024*h)for delta in (l-a,c-r,t-b,d-end)):return
    for rect in rects:
        if rect==center[0]:continue
        x,y,z,v=rect
        if min(z,r)-max(x,l)>.25 and min(end,v)-max(t,y)>.25:return
    return list(table.bbox)

def coincident(chars):
    # Some cover designs draw the same glyph at precisely the same
    # rectangle twice. Only a uniform second paint of the entire run
    # can supply an alternative, separately checked fingerprint.
    from collections import Counter
    if not 8<=len(chars)<=360 or len(chars)%2:return
    keys=Counter((v['text'],*(round(v[k],4)for k in ('x0','x1','top','bottom')))for v in chars)
    if not keys or set(keys.values())!={2}:return
    if len({k[1:]for k in keys})!=len(keys):return
    return digest(''.join(k[0]for k in keys))

def decorative(t,w,h,chars):
    if len(t.rows)!=2 or any(len(a.cells)!=1 or not a.cells[0] for a in t.rows):return False
    a,b=(v.cells[0] for v in t.rows)
    if abs(a[0]-b[0])>1 or abs(a[2]-b[2])>1 or abs(a[3]-b[1])>1:return False
    if a[1]>.01*h or b[3]<.99*h or a[3]<.83*h or not .25*w<a[2]-a[0]<.4*w:return False
    return not any(b[1]<(v['top']+v['bottom'])/2 and b[0]<(v['x0']+v['x1'])/2<b[2] for v in chars)

def trace(page,tables):
    w,h=float(page.width),float(page.height)
    if not 1.23<=w/h<=2.5 or not 350<=w<=2500:return
    chars=[c for c in page.chars if c['text'].strip()]
    if not 90<=len(chars)<=28000 or not all(c.get('upright',True) and
          -3<=c['x0']<=c['x1']<=w+3 and -2<=c['top']<c['bottom']<=h+2 for c in chars):return
    output=[]
    for n in (2,3):
        sep=lanes(chars,w,n)
        if not sep:continue
        boxes=[list(t.bbox)for t in tables if len(t.rows)>=2 and t.bbox[2]-t.bbox[0]>w*.13
               and not (n==3 and folding_frame(t,w,h))]
        if any(l+1<x<r-1 for l,_,r,_ in boxes for x in sep[1:-1]):continue
        if n==2:
            if not boxes:continue
            crossing=[e for e in page.edges if e['width']>w*.11 and e['height']<2
                      and .04*h<e['top']<.96*h and e['x0']+1<sep[1]<e['x1']-1]
            if crossing:continue
        panels=[]
        for i,(a,b) in enumerate(zip(sep,sep[1:])):
            part=[c for c in chars if (i==0 or a<=c['x0']) and (i==n-1 or c['x1']<=b)]
            if len(part)<9:break
            data=[rect for rect in boxes if rect[0]>=a-(3 if i==0 else 0)
                  and rect[2]<=b+(3 if i==n-1 else 0) and rect[2]-rect[0]>.19*w]
            panel=dict(fingerprint=digest(''.join(v['text'] for v in part)),tables=data)
            if n==3 and i==2:
                repeat=coincident(part)
                if repeat:panel['overprint']=repeat
                if len(data)==1 and sum(1 for t in tables if list(t.bbox)==data[0] and decorative(t,w,h,part))==1:
                    panel['empty_footer']=True
            if n==2:
                frames=[frame for t in tables if list(t.bbox)in data and (frame:=frame_box(t,w,h))]
                if len(frames)==1:panel['rim']=frames[0]
            panels.append(panel)
        if len(panels)==n:output.append(dict(cuts=sep[1:-1],panels=panels))
    return output

def edges(v):return v['bbox']
def left(v):return edges(v)[0]
def top(v):return edges(v)[1]
def headline(side):
    return re.sub(r'\s+','',''.join(v['text']for v in side[:2]))
def grid_title(side,boxes):
    boxes=sorted(boxes,key=lambda q:q[1])
    intro=[x for x in side if top(x)<boxes[0][1]-.2] if boxes else []
    if not intro or len(intro)>5:return ''
    head=headline(intro)
    if not re.search('[가-힣]{2}',head):return ''
    if re.search(r'변경전|변경후|현행|종전|개정안|대비표|신구조문|^이전|^이후|^구분|^평일|^주말',head):return ''
    return head

def recognize(parts,regions,w,h,previous):
    import panel_flow as pf
    if len(parts)==3:
        # Restricted to a contact-only centre between the Q&A and cover
        # faces. Both outer panels still need independent sentences.
        a,c,b=parts
        t=' '.join(v['text']for v in c)
        return (2<=len(c)<=6 and 12<=len(t)<150 and
                re.search(r'0?\d{2,4}[-)]\s*\d{3,4}|https?://|\w+\.\w+\.(?:kr|com)',t) and
                not re.search(r'까지|이상|이하|대상|한정|접수|원(?:$|\s)',t) and
                all(top(v)>=h*.57 for v in c) and all(pf.article(p,w) for p in [a,b])
                and (pf._title(b) or pf._title(a)))
    tables=[r['tables'] for r in regions]
    names=[grid_title(p,t)for p,t in zip(parts,tables)]
    if any(tb and not name for tb,name in zip(tables,names)):return False
    if all(names):
        if names[0]==names[1]:return False
        if min(map(len,parts))<20 or min(map(len,tables))<2:return False
        # Reject duplicated halves and before/after grids. Two *different*
        # heading sections on each side or an established continuation.
        def sections(p):
            return sum(bool(re.match(r'^\s*[■□○●◈▶◆▲※]\s*[가-힣]',v['text'])) for v in p)
        if not all(sections(p)>=2 for p in parts):return False
        if not all(pf.article(p,w)for p in parts):
            if not previous or previous.get('fold_count')!=2 or abs(previous['width']-w)>1:return False
        return any(abs(l[1]-r[1])>h*.03 for l,r in zip(sorted(tables[0]),sorted(tables[1])))
    if sum(map(bool,names))!=1:return False
    i=0 if names[0] else 1
    if not all(pf.article(p,w) for p in parts):return False
    if not (any(re.search(r'[가-힣](?:다|요|니다|세요)[.!?]',v['text']) for v in parts[1-i])
        and re.search(r'^(?:\d{1,2}[.)]|[가-힣][.)]|[■□○◈])',names[i])):return False
    return bool(re.search('서비스|기간|이용|안내|범위|일정|시행|요금|지급|운영|수칙|내용|계획|방법|신청|대상',names[i]))

def independent_frames(sides,panels,w,h):
    # The two covers must be distinct and at different levels of the
    # hierarchy. A row-wise before/after comparison is not a brochure.
    if len(panels)!=2 or not all(v.get('rim') for v in panels):return
    from statistics import median
    level=[];remaining=[]
    for part,side in zip(panels,sides):
        if not 16<=len(side)<=450:return
        x,y,r,b=part['rim']
        if not all(x-.5<=left(v) and edges(v)[2]<=r+.5 and top(v)>=y-1 and edges(v)[3]<=b+1 for v in side):return
        height=lambda v:edges(v)[3]-edges(v)[1]
        midpoint=median(map(height,side))
        if midpoint<=0:return
        top_rows=side[:2];headline=''.join(z['text']for z in top_rows)
        words=re.sub(r'\s+','',headline)
        if re.search('변경전|변경후|개정안|현행|종전|조문대비표|시행전|시행후|개편전|개편후|비교표|당초|기존안|수정안',words):return
        if not re.search(r'[가-힣]{2}',words):return
        marked=sum(bool(re.match(r'^\s*[■□●◆▶★·◦○※]\s*[가-힣]',v['text']))for v in side)
        if marked<3:return
        body=''.join(v['text']for v in side)
        if not re.search('신청|접수|운영|절차|방법|시간|확인|사항|내용|기준|안전|참여|제출|방문|등록|기간',re.sub(r'\s+','',body)):return
        level.append(max(map(height,top_rows))/midpoint)
        remaining.append([box for box in part['tables'] if box!=part['rim']])
    if min(level)>1.55 or max(level)<1.8:return
    if not all(remaining):return
    if all(len(t)>1 for t in remaining) and all(abs(a[1]-b[1])<.025*h for a,b in zip(*remaining)):return
    return level.index(max(level)),remaining

def verify(rows,w,h,source,proof,obstacles,previous=None):
    import panel_flow as pf
    if not proof or len(rows)<18 or not pf.match(rows,source):return
    if any(left(v)<-2 and not re.match(r'^[■□▪◦◆●○※•▶v(]',v['text']) for v in rows):return
    for plan in proof:
        cuts=plan['cuts']
        if any(a+1<x<c-1 for a,b,c,d in obstacles for x in cuts):continue
        if len(cuts) not in (1,2) or any(left(r)<x<edges(r)[2]for r in rows for x in cuts):continue
        positions=[-4,*cuts,w+4];sides=[]
        for i,region in enumerate(plan['panels']):
            side=sorted([v for v in rows if positions[i]<=left(v) and edges(v)[2]<=positions[i+1]], key=lambda v:(top(v),left(v)))
            if not side or digest(''.join(v['text']for v in side))!=region['fingerprint']:break
            sides.append(side)
        if len(sides)!=len(cuts)+1 or sum(map(len,sides))!=len(rows):continue
        if any(min(map(left,b))-max(edges(v)[2]for v in a)<max(12,.017*w) for a,b in zip(sides,sides[1:])):continue
        frame=independent_frames(sides,plan['panels'],w,h)
        if not frame and not recognize(sides,plan['panels'],w,h,previous):continue
        boxes=frame[1] if frame else [r['tables']for r in plan['panels']]
        parts=[pf.merge(side,w/len(sides))for side in sides]
        if any(digest(''.join(v['text']for v in side))!=r['fingerprint']for side,r in zip(parts,plan['panels'])):continue
        return dict(panels=parts,cuts=cuts,split=cuts[0],width=w,fold_count=len(sides),title_banner=False,
                    verified_glyph_count=len(pf.compact(source)),verified_print_spread=True,grid_extents=boxes,**(dict(primary_side=frame[0])if frame else {}))

def inside(plan,idx,a,b):
    if not plan.get('grid_extents'):return False
    return any(r[1]<(a['bbox'][1]+a['bbox'][3])/2 and (b['bbox'][1]+b['bbox'][3])/2<r[3] for r in plan['grid_extents'][idx])
