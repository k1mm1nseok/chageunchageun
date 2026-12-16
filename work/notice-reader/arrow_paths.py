"""Native box diagrams. A printed arrow, never horizontal text order,
links two facing boxes. Detect only fully certified single paths. Nothing
here infers a sequence from a number, a topic or proximity alone.
"""
from collections import Counter,defaultdict
import re,subprocess
DIRECTION={'▶':(1,0),'→':(1,0),'⇒':(1,0),'➜':(1,0),'➡':(1,0),
           '◀':(-1,0),'←':(-1,0),'⇐':(-1,0),'▼':(0,1),'↓':(0,1),'⇩':(0,1),
           '▲':(0,-1),'↑':(0,-1),'⇧':(0,-1)}
def flat(t):return ''.join(t.split())
def detect(page,text):
    if sum(text.count(x)for x in DIRECTION)<2 or len(page.edges)>7200:return []
    if not re.search('단계|신청|절차|접수|일정|과정|순서|진행|이용|처리|방법|요령|참여|선정|제출',flat(text)):return []
    # find_tables drops the single-cell boxes that often make up a diagram.
    finder=page.debug_tablefinder({'horizontal_strategy':'lines_strict','vertical_strategy':'lines_strict'})
    cells=finder.cells
    if not 3<=len(cells)<=500:return []
    arrows=[(v['text'],(v['x0']+v['x1'])/2,(v['top']+v['bottom'])/2)
            for v in page.chars if v['text']in DIRECTION]
    if not 2<=len(arrows)<=60:return []
    boxes=[c for c in cells if 25<c[2]-c[0]<page.width*.96 and 13<c[3]-c[1]<page.height*.51]
    if not 3<=len(boxes)<=300:return []
    return connect(boxes,arrows,lambda b:page.crop(b).extract_text() or '')
def first(boxes,x,y,dx,dy):
    candidates=[]
    for i,(a,b,c,d)in enumerate(boxes):
        if a<=x<=c and b<=y<=d:return
        if dx and b<y<d:
            distance=a-x if dx==1 else x-c
            center=abs(2*y-b-d)/(d-b)
        elif dy and a<x<c:
            distance=b-y if dy==1 else y-d
            center=abs(2*x-a-c)/(c-a)
        else:continue
        if 0<distance<=70 and center<.64:candidates.append((distance,i))
    candidates.sort()
    if not candidates or (len(candidates)>1 and candidates[0][0]+1.5>=candidates[1][0]):return
    return candidates[0][1]
def connect(boxes,arrows,crop):
    incoming=defaultdict(list);outgoing=defaultdict(list);edges=[]
    for label,x,y in arrows:
        if label not in DIRECTION:return []
        dx,dy=DIRECTION[label]
        before=first(boxes,x,y,-dx,-dy);after=first(boxes,x,y,dx,dy)
        if before is None or after is None or before==after:continue
        left,right=boxes[before],boxes[after]
        if dx and not (abs(left[1]-right[1])<4 and abs(left[3]-right[3])<4):continue
        if dy and not (abs(left[0]-right[0])<4 and abs(left[2]-right[2])<4):continue
        incoming[after].append(before);outgoing[before].append(after)
        edges.append((before,after,label,x,y))
    found=[]
    for root in sorted(set(outgoing)-set(incoming)):
        current=root;order=[]
        while current not in order and len(order)<20 and len(incoming.get(current,[]))<2 and len(outgoing.get(current,[]))<2:
            order.append(current)
            if current not in outgoing:break
            current=outgoing[current][0]
        if len(order)<3 or current in outgoing or order[-1]!=current:continue
        selected=[boxes[i]for i in order]
        x=min(b[0]for b in selected);y=min(b[1]for b in selected)
        a=max(b[2]for b in selected);b=max(b[3]for b in selected)
        inside=lambda j,k:x<=j<=a and y<=k<=b
        if any(inside((l+r)/2,(t+d)/2) for i,(l,t,r,d)in enumerate(boxes) if i not in order):continue
        if sum(inside(j,k)for _,j,k in arrows)!=len(order)-1:continue
        cells=[dict(box=list(q),text=crop(q).strip())for q in selected]
        if any(not 2<=len(flat(c['text']))<=105 or not re.search('[가-힣]',c['text'])or
               any(ch in c['text']for ch in DIRECTION) for c in cells):continue
        if len(set(flat(c['text'])for c in cells))!=len(cells):continue
        arrow=[next([s,i,k]for h,t,s,i,k in edges if h==u and t==v) for u,v in zip(order,order[1:])]
        found.append(dict(bounds=[x,y,a,b],cells=cells,arrows=arrow))
    return found
def check(g,words):
    import fee_panels
    if not words or len(words)>22000:return False
    if not all(fee_panels.check_zone(item['box'],item['text'],words)for item in g['cells']):return False
    x,y,a,b=g['bounds']
    inside=[(t,(l+r)/2,(u+v)/2)for l,u,r,v,t in words if x<=(l+r)/2<a and y<=(u+v)/2<b]
    if Counter(''.join(flat(t)for t,_,_ in inside))!=counter(g):return False
    for label,i,j in g['arrows']:
        near=[(s,c,d) for s,c,d in inside if abs(i-c)<4 and abs(j-d)<5]
        if len(near)!=1 or near[0][0]!=label:return False
    return True
def counter(g):return Counter(''.join(flat(c['text'])for c in g['cells'])+''.join(z[0]for z in g['arrows']))
def verify(path,records,ocr):
    rows=[r for r in records if r.get('kind')=='layout_lines'and r.get('arrow_paths')and r['page']not in ocr and not r.get('strike_pairs')]
    if not rows:return []
    import fee_panels
    try:
        tokens=fee_panels.get_tokens(path)
        return [(r['page'],g)for r in rows for g in r['arrow_paths']if check(g,tokens.get(r['page']))]
    except (ValueError,KeyError,TypeError,IndexError,UnicodeError,subprocess.SubprocessError,OSError):return []

def locate(raw,count):
    # Reading order differs across engines. Require a unique, contiguous
    # transcript containing every recorded character with multiplicity.
    length=sum(count.values());v=flat(raw)
    if length>len(v) or length>2900:return
    tally=Counter(v[:length]);i=0;active=sum(tally[k]>n for k,n in count.items())+sum(k not in count for k in tally)
    hits=[]
    while True:
        if not active:hits.append(i)
        if len(hits)>1:return
        if i+length==len(v):break
        left=v[i];right=v[i+length]
        if tally[left]==count[left]+1:active-=1
        tally[left]-=1;tally[right]+=1
        if tally[right]==count[right]+1:active+=1
        i+=1
    if len(hits)==1:return v[hits[0]:hits[0]+length]

def attach(passages,paths):
    for page,g in paths:
        count=counter(g)
        possible=[(k,ink) for k,v in passages.items()if v['page']==page and
           not any(v.get(z)for z in ('ocr','unresolved_columns','incomplete_extraction','extraction_warnings','ambiguous_panel')) and
           (ink:=locate(v['text'],count))]
        if len(possible)!=1:continue
        k,ink=possible[0]
        passages[k].setdefault('verified_paths',[]).append(dict(g,ink=ink))

# Nominal labels identify steps, not just nouns near a step. Require
# unique markers. A time attached to '예정일' is not itself a step.
_TAIL=re.compile('진행|입금|납부|지급|확인|접수|신청|요청|제출|작성|등록|발급|방문|제공|교부|결정|검토|실시|발표|출력|실행|전달|수령|신고')
def labels(g):
    out=[]
    for c in g['cells']:
        lines=c['text'].splitlines();parts=[]
        for line in lines:
            if re.search(r'(?:[0-9]{1,4}[년월일.]|[0-9]시|[0-9]:[0-9]|예정일|공고일|신청일|[~∼]|예정$|[0-9]단계|https?://|www\.)',flat(line)):break
            parts.append(re.sub('^[①-⑳●□◦]','',flat(line)))
        t=''.join(parts)
        if len(t)<2 or len(t)>24:return []
        out.append(t)
    if len(set(out))!=len(out):return []
    return out
def walk(text,names):
    """Which printed boxes does an ordered prose clause actually name?"""
    words=flat(text)
    out=[];occupied=set()
    for i,t in sorted(enumerate(names),key=lambda x:-len(x[1])):
        tokens=[t]
        for m in _TAIL.finditer(t):
            if m.end()==len(t)and m.start()>=3:
                base=t[:m.start()]
                if base not in names and sum(base in n for n in names)==1:
                    # A common verb can be shared by a coordinated list.
                    tokens.append(base+r'(?=(?:을|를|와|과|및|,|하고|도|부터)?[^.?!]{0,21}'+re.escape(m[0])+r')')
        for k in tokens:
            hits=[m for m in re.finditer((re.escape(t)if k==t else k)+r'(?!장|료|비|자|처|예정|기간|서|대상|일|시간|금)',words) if not set(range(*m.span()))&occupied]
            if hits:
                if len(hits)!=1:return []
                out.append((hits[0].start(),i));occupied.update(range(*hits[0].span()))
                break
    return [i for _,i in sorted(out)]
def conflicting(text,seq):
    # Inverted temporal constructions like 'A 전에 B' need a semantic
    # interpretation. Only consider explicitly forward conjunctions.
    if re.search(r'그전|전에|앞서|먼저|이전|사용할수없|위한|않거나|예외|해당|아닌|이내|반대로|아니라|동시에|따로|아직|대신|필요없|되돌|거나|또는|없이|않으|못하|특별히|변경|모집기간|[0-9%-]',flat(text)):return False
    return len(seq)>=2 and sorted(seq)!=seq and bool(re.search('한뒤|마치고|끝나면|그뒤|한다음|이후|하고|한후|이어서|진행해|일을거쳐',flat(text)))
def proposal(old,body,names):
    a=walk(old,names)
    if not conflicting(old,a):return
    parts=re.split(r'(?<=[요다][.])\s+',body)
    options=[]
    for i in range(len(parts)):
        for j in range(i+1,min(i+4,len(parts)+1)):
            candidate=' '.join(parts[i:j])
            if len(candidate)>278 or re.search(r'^(?:그때|이후|그러나|이때|다만|또는|그다음|하지만|이 경우|이어서)',candidate):continue
            if re.search('대신|이전|별개|않으|못하|제외|택일|중하나|할경우|선택|다를|필요없|현장[가-힣]{0,2}에따라',flat(candidate)):continue
            b=walk(candidate,names)
            if not b or set(a)-set(b)or b!=list(range(min(b),max(b)+1)):continue
            if min(b)<min(a)-1 or max(b)>max(a)+1:continue
            # Do not lose a printed fee, verb, channel or decision.
            if set(_TAIL.findall(old))-set(_TAIL.findall(candidate)):continue
            if not all(k in candidate for k in re.findall('온라인|방문|전화|서면|우편|문자|은행|누리집|개인|법인|사업자|본인|환불|실명|동의|보호자|자녀|단체',old)):continue
            options.append((len(candidate),candidate,b))
    if not options:return
    _,t,b=min(options)
    return t,a,b
def repair(result,valid,units,keys,core):
    """A disputed summary can use the independently validated passage
    only on its own page. Its selected sentences must follow every
    intermediate printed step and pass the same final evidence tests.
    """
    import event_edges
    changes=[];trace=[]
    sources=result.get('passages',{})
    for i,r in enumerate(valid):
        spans=r.get('spans',[])
        if len(spans)!=1 or r.get('when_needed')or r.get('subject_title')or r.get('scope_disputed'):continue
        item=spans[0];ref=item['ref'];uid=item['id']
        paths=sources.get(ref,{}).get('verified_paths',[])
        if len(paths)!=1:continue
        g=paths[0]
        if g['ink'] not in flat(item['quote']) or counter(g)!=Counter(g['ink']):continue
        if any(units[uid].get(z)for z in ['source_quality','ocr','diagram_context','table_cells']):continue
        names=labels(g)
        if not names:continue
        old=r['text']
        prior=walk(old,names)
        if not conflicting(old,prior):continue
        block=[z['text']for panel in result.get('items',[])for z in panel['clauses']
               if z.get('state')=='generated'and z.get('fact_ids')==[uid] and z.get('sources')==[ref]
               and not z.get('missing_explanation') and not z.get('meaning_uncertainty') and not z.get('details')]
        record=dict(position=i,ref=ref,order=prior,state='no_complete_reading')
        trace.append(record)
        options=[cand for b in block if (cand:=proposal(old,b,names))]
        if len(options)!=1:continue
        t,a,b=options[0]
        # A printed precondition cannot be removed when recovering order.
        guarded='선정|승인|거절|결제|합격|신청자|통보|예외|환불|연기|조건|필수|무료|취소|대리|본인|확정|소지|제외|미납'
        if any(k in flat(item['quote']) and k not in flat(t) for k in re.findall(guarded,flat(old))):continue
        if not event_edges.certify(core,units,keys,r,t):continue
        if any(t==z['text']for z in valid):continue
        changes.append((i,t,b))
        record.update(state='rebound',before=old,after=t,visible=b)
    for i,t,b in changes:
        valid[i]['text']=t
        valid[i]['path_order']=b
    return trace
