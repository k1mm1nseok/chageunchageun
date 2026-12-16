"""Find distinct articles on the same physical page.

The physical words and printed lines must reconstruct *every* non-space
character of the original, one line at a time. Only then can a wide blank
gutter separate independently readable panels. Normal tables and comparison
grids retain their original order. Never take an issuer, date or threshold
from a different column by matching its height on the page.
"""
from collections import Counter,defaultdict
from statistics import median
import re,math,subprocess
from bisect import bisect
def compact(s):return re.sub(r'[\s\x00-\x1f]','',s)
def lines_from_tsv(content):
    data=defaultdict(dict);sizes={}
    for line in content.decode().split('\n'):
        if not line.startswith(('1\t','5\t')):continue
        kind,n,par,b,r,j,x,y,w,h,_,token=line.split('\t',11)
        n=int(n);x,y,w,h=map(float,(x,y,w,h))
        if not all(map(math.isfinite,(x,y,w,h))):raise ValueError()
        if kind=='1':
            if w<1 or h<1 or n in sizes:raise ValueError()
            sizes[n]=(w,h);continue
        token=re.sub(r'[\x00-\x1f]','',token).strip()
        if not token:continue
        data[n].setdefault((par,b,r),[]).append((x,y,x+w,y+h,token))
    for n,chunks in data.items():
        if n not in sizes:continue
        w,h=sizes[n];rows=[]
        for group in chunks.values():
            x,y,l,d,_=zip(*group)
            if (min(x)<-3 or min(y)<-2 or max(l)>w+2 or max(d)>h+2 or
                    any(b[0]<a[0]-1 for a,b in zip(group,group[1:]))):
                rows=[];break
            rows.append(dict(text=' '.join(t[-1]for t in group),
                bbox=[min(x),min(y),max(l),max(d)],parallel_segments=False,reading_order_inferred=False))
        if rows:yield n,w,h,rows

def match(rows,source,verbatim=False):
    """Prove that each printed block reconstructs on its original band.
    Never sort points into a text block to make a match."""
    if len(rows)>1750 or len(source)>40000:return False
    q=[compact(v['text']) for v in rows]
    if not all(q) or sum(map(len,q))!=len(compact(source)):return False
    starts=defaultdict(list)
    for i,a in enumerate(q):starts[a[0]].append(i)
    # Identical short words can appear twice in the same printed band.
    # Only consume a prefix if there is also an exact path to its end.
    used=set()
    for line in source.split('\n'):
        rem=compact(line)
        if not rem:continue
        queue=[(rem,-2,None,None,())];steps=0
        while queue:
            tail,x,y,bottom,path=queue.pop();steps+=1
            if not tail:break
            if steps>520 or len(path)>120:return False
            possible=[]
            for i in starts.get(tail[0],()):
                if i in used or i in path or not tail.startswith(q[i]):continue
                a,b,c,d=rows[i]['bbox']
                if a<x-2:continue
                if y is not None and abs((b+d)/2-y)>max(6,.82*(bottom+d-b)):continue
                possible.append(((round(b/1.25),a) if y is None else (-len(q[i]),round(abs((b+d)/2-y),1)),a,-len(q[i]),i))
            for *_,i in reversed(sorted(possible)[:16]):
                a,b,c,d=rows[i]['bbox']
                queue.append((tail[len(q[i]):],c,(b+d)/2 if y is None else y,
                              d-b if y is None else bottom,(*path,i)))
        else:return False
        if verbatim:
            visible=[j for j,c in enumerate(line)if compact(c)]
            pos=0
            for i in path:
                end=pos+len(q[i])
                rows[i]['text']=line[visible[pos]:visible[end-1]+1]
                pos=end
        used.update(path)
    return len(used)==len(rows)
def clean_gutters(rows,width,height,n):
    cuts=[width*j/n for j in range(1,n)]
    headers=[];panels=[[] for _ in range(n)]
    for line in rows:
        a,b,c,d=line['bbox']
        if any(a<z<c for z in cuts):
            if b>.065*height or d>.10*height or abs((a+c)/2-.5*width)>.15*width:return
            if len(line['text'])>64 or re.search(r'\d[:./-]\d|대비|비교|구분|기준금액|시간별',line['text']):return
            headers.append(line)
        else:panels[bisect(cuts,(a+c)/2)].append(line)
    if any(len(v)<3 for v in panels) or len(headers)>2:return
    if headers and max(u['bbox'][3]for u in headers)>min(y['bbox'][1]for v in panels for y in v):return
    for j,z in enumerate(cuts):
        left=max(v['bbox'][2] for v in panels[j]);right=min(v['bbox'][0] for v in panels[j+1])
        if right-left<max(13,width*(.018 if n==2 else .025)):return
        if left>z or right<z:return
    return headers,panels,cuts

def _title(panel):
    if not 1<=len(panel)<=10:return False
    return bool(any(len(compact(x['text']))>=4 and re.search(r'안내|공고|계획|매뉴얼|요령|지침|수칙|지원|알림|이용|절차|설명|행동',x['text'])for x in panel))
def article(panel,width):
    v=sorted(panel,key=lambda it:it['bbox'][1])
    body='\n'.join(x['text']for x in v)
    if sum(len(re.findall('[가-힣]',x['text']))>=6 for x in panel)<5:return False
    if len(re.findall(r'\d',body))>len(compact(body))*.28:return False
    independent=sum(1 for z in panel if re.search(r'(?:[가-힣](?:[다요]|세요)|준수|필수|주의)[.!?]$',z['text'].strip()))
    if independent<3 and not (re.search('신청|안전|지원|예방|안내|이용|대피|금지|관리|참여|신고|교육|변경|주의|절차|감면|혜택|제도|예정|납부|건강|거주|행동|운영|상황|방법|등록|활동|요령|조건|시행|방법|대상',body)):return False
    heading=any(2<=len(compact(z['text']))<=45 and not re.search('^구분|^번호|^일자|변경[ ]*[전후]$|종전|개정안|현행|평일|토요일|기준[ ]*금액',z['text'])for z in v[:2])
    return bool(heading and re.search(r'[가-힣](?:[다요기]\.?|세요|있음|없는|필요|지정|지급|기간|준비|상황|금지|예정|유의|신청|발령|출동|안내|운영|제도|조치|대피|확인|필수|이용|지원)',compact(body)))
def merge(rows,width,breaks=False):
    rows=sorted(rows,key=lambda v:(v['bbox'][1],v['bbox'][0]))
    result=[];centers=[];line=[]
    def commit():
        if not line:return
        line.sort(key=lambda item:item['bbox'][0])
        x,y,r,b=zip(*(v['bbox']for v in line));parts=[]
        for k,L in enumerate(line):
            if k:parts.append('   ' if x[k]-r[k-1]>max(width*.015,8) else ' ')
            parts.append(L['text'])
        result.append(dict(text=''.join(parts),bbox=[min(x),min(y),max(r),max(b)],
                           parallel_segments=False,reading_order_inferred=False))
    for v in rows:
        a,b,c,d=v['bbox'];cy=(b+d)/2
        if line and (abs(centers[0]-cy)>max(1.8,(d-b)*.28) or any(min(c,p['bbox'][2])-max(a,p['bbox'][0])>2 for p in line)):
            commit();line=[];centers=[]
        line.append(v);centers.append(cy)
    commit()
    return result
def recover(rows,width,height,source,tables,previous=None):
    if len(rows)<13 or not 300<=width<=2500:return
    for n in (3,2):
        valid=clean_gutters(rows,width,height,n)
        if not valid:continue
        heads,panels,cuts=valid
        if any(any(t[0]+1<c<t[2]-1 for c in cuts)for t in tables):continue
        same=previous and previous['fold_count']==n and abs(previous['width']-width)<1
        # A continuation may consist of two separately headed price grids.
        # Demand the same proven gutter and a bounded table on EACH side.
        continued=(same and n==2 and not heads and all(any(
            l>width*.2 and r<=cuts[0]+.5 if j==0 else l>width*.2 and x>=cuts[0]-.5
            for x,top,r,b in tables for l in [r-x]) for j in (0,1)) and all(
            len(p)>18 and any(re.search('안내|강좌|시설|프로그램|시간표|수강|강습|시간|사업|안전|연락처|요금|개요|운영',v['text']) for v in sorted(p,key=lambda a:a['bbox'][1])[:10])for p in panels))
        if not continued and sum(1 for p in panels if article(p,width))<2:continue
        if not continued and any(not article(p,width) and not(n==3 and _title(p)) for p in panels):continue
        if n==2 and not heads and not continued:
            # Reject aligned comparisons, calendars and list crosswalks.
            # Both sides must have paragraphs of their own.
            if not all(any(re.search(r'[가-힣](?:다|요|세요|니다)[.!?]',v['text'])for v in p) for p in panels):continue
        if not match(rows,source):continue
        panels=[merge(p,width/n)for p in panels]
        # Retain a full-width banner as its own section.
        if heads:panels.append(merge(heads,width))
        if Counter(compact(source))!=Counter(compact(''.join(v['text']for p in panels for v in p))):continue
        return dict(panels=panels,cuts=cuts,split=cuts[0],width=width,fold_count=n,
                    title_banner=bool(heads),verified_glyph_count=len(compact(source)))
def broad_spread(rows,width,height,source,obstacles):
    """Verify all fold positions simultaneously before trying two-column reading.

    Brochures printed across a horizontal strip can have several separate
    tables. A gap within one table, aligned comparison headings or a
    handful of numerical columns do not make a fold. Require full page
    word-for-word placement, isolated passages and complete interior gaps.
    Side numbers are print coordinates, not interchangeable across pages.
    """
    if not (1.42*height<=width<=2900 and 55<=len(rows)<=1750 and len(source)<=40000):return
    if any(min(a,b)<-1 or r>width+1 or z>height+1 for x in rows for a,b,r,z in [x['bbox']]):return
    typical=median(r['bbox'][3]-r['bbox'][1] for r in rows)
    if typical<2:return
    for n in (6,5,4):
        if width/n<max(150,typical*15):continue
        shape=clean_gutters(rows,width,height,n)
        if not shape:continue
        headers,panels,cuts=shape
        if headers:continue
        if any(box[0]+.5<c<box[2]-.5 for c in cuts for box in obstacles):continue
        # Do not reinterpret an open table with wide padding as articles.
        # Both the left and right margin of each interior fold must be empty.
        if any(any(row['bbox'][0]-typical*.58<cut<row['bbox'][2]+typical*.58
                for cut in cuts) for row in rows):continue
        parts=[merge(p,width/n) for p in panels]
        faces=[];cover_words=[]
        for i,r in enumerate(parts):
            if len(r)>11:continue
            tall=max(x['bbox'][3]-x['bbox'][1]for x in r)
            # The largest line identifies a cover. Include adjoining lines
            # set at the same display scale, but never a small caption.
            if tall<2.3*typical:continue
            title=[j for j,x in enumerate(r)if x['bbox'][3]-x['bbox'][1]>=max(2*typical,.6*tall)]
            if not 1<=len(title)<=6 or title!=list(range(title[0],title[-1]+1)):continue
            labels=[r[j]for j in title]
            if not _title(labels) or sum(len(compact(z['text'])) for z in labels)>84:continue
            faces.append(i);cover_words=title
        if len(faces)>1:continue
        if any((len(v)<10 or not article(panels[i],width) or
               max(x['bbox'][3]for x in v)-min(x['bbox'][1]for x in v)<height*.285)
               for i,v in enumerate(parts)if i not in faces):continue
        if not faces and sum(any(re.search('[:：]|^[①-⑳■□●❶-❿▶•▪◆]|^[0-9]+[.)]|[다요][.!]$',x['text'].strip()) for x in v)for v in parts)<n-1:continue
        if not match(rows,source):return
        if Counter(compact(source))!=Counter(compact(''.join(v['text']for p in parts for v in p))):return
        groups=[[]for _ in parts]
        for box in obstacles:groups[bisect(cuts,(box[0]+box[2])/2)].append(box)
        return dict(panels=parts,cuts=cuts,split=cuts[0],width=width,fold_count=n,title_banner=False,
            verified_glyph_count=len(compact(source)),verified_print_spread=True,grid_extents=groups,
            **(dict(primary_side=faces[0],headline_rows=cover_words) if faces else {}))

def enrich(path,texts,records,ocr):
    # A tentative first-pass gutter can be real even when the two
    # readers hyphenate a word differently. An unverified plan used to
    # suppress the second coordinate reader and then fail the last check.
    # Keep every proven plan. Allow a second proof for the other pages.
    from layout_evidence import column_text
    layouts={}
    for r in records:
        if r.get('kind')!='layout_lines':continue
        n=r['page']
        if n in ocr and not ocr[n].get('mixed_native_ocr'):continue
        if not 1<=n<=len(texts):continue
        prior=r.get('column_plan')
        if prior and (prior.get('fold_count') or column_text(prior,texts[n-1].partition('\n\n[사진에서 추가로 읽은 글자]\n')[0])):continue
        layouts[n]=r
    if not layouts or not any(len(z['lines'])>=10 for z in layouts.values()):return
    try:
        output=subprocess.run(['pdftotext','-tsv',str(path),'-'],capture_output=True,timeout=8,check=True)
        if len(output.stdout)>12000000:return
        for n,w,h,rows in lines_from_tsv(output.stdout):
            rec=layouts.get(n)
            if not rec or abs(rec['width']-w)>.8 or abs(rec['height']-h)>.8:continue
            tables=[t['bbox'] for t in records if t.get('page')==n and 'bbox'in t and t.get('rows')]
            original=texts[n-1].partition('\n\n[사진에서 추가로 읽은 글자]\n')[0]
            prior=layouts.get(n-1,{}).get('column_plan')
            # A printer's edge may clip a leading bullet. This extension
            # needs the independent character proof, never just a gutter.
            boxes=[t['bbox']for t in records if t['page']==n and t.get('bbox')and (t.get('rows')or t.get('cells'))]
            # Separate, tagged OCR notes are appended after the native text.
            # An inline reading might affect punctuation or a numeral and
            # cannot authorise re-ordering a printed fragment.
            inline=any(a.get('inline_bridge') for a in ocr.get(n,{}).get('lines',[]))
            plan=broad_spread(rows,w,h,original,boxes) if not rec.get('column_plan') and not inline else None
            if not plan:plan=None if any(v['bbox'][0]<-2 for v in rows) else recover(rows,w,h,original,tables,prior if prior and prior.get('fold_count') else None)
            if not plan and rec.get('gutter_proof'):
                import spread_geometry
                obstacles=[t['bbox'] for t in records if t.get('page')==n and t.get('bbox') and (t.get('rows') or t.get('cells'))]
                plan=spread_geometry.verify(rows,w,h,original,rec['gutter_proof'],obstacles,prior)
            if not plan and not rec.get('column_plan') and not any(z.get('inline_bridge')for z in ocr.get(n,{}).get('lines',[])):
                if rec.get('inset_proof'):
                    import inset_columns
                    plan=inset_columns.plan(rows,w,h,original,rec['inset_proof'],[q for q in records if q['page']==n and (q.get('cells') or q.get('rows'))])
            if not plan and not rec.get('column_plan') and not inline:
                import band_columns
                obstacles=[t['bbox'] for t in records if t.get('page')==n and t.get('bbox') and (t.get('rows') or t.get('cells'))]
                plan=band_columns.plan(rows,w,h,original,rec,obstacles)
            if not plan and not rec.get('column_plan') and not inline and rec.get('gutter_proof'):
                import fold_panels
                tables=[q for q in records if q.get('page')==n and (q.get('rows')or q.get('cells'))]
                plan=fold_panels.resolve(rows,w,h,original,rec['gutter_proof'],tables)
            if plan and rec.get('column_plan'):
                proposed=rec['column_plan']
                if len(proposed['panels'])!=plan['fold_count']:continue
                # Two independent readers must place the split in the
                # same empty lane, outside all tables and merged cells.
                a,b=proposed.get('split'),plan['split']
                if not isinstance(a,(int,float))or abs(a-b)>w*.085:continue
                if any(row['bbox'][0]<max(a,b) and row['bbox'][2]>min(a,b) for row in rows):continue
                if any(z['bbox'][0]+.5<b<z['bbox'][2]-.5 for z in records if z.get('page')==n and z.get('bbox') and (z.get('cells')or z.get('rows'))):continue
                plan['verified_alternate']=True
            if plan:
                for j,panel in enumerate(plan['panels'],1):
                    for item in panel:item['panel_number']=j
                rec['column_plan']=plan
    except (subprocess.SubprocessError,ValueError,IndexError,KeyError,OSError,TypeError):
        # Continue with the unmodified text if physical agreement is unknown.
        return

def column_of(box,plan):
    if not box or len(box)!=4:return
    x,y,right,b=box
    if any(x+1<v<right-1 for v in plan['cuts']):return
    return bisect(plan['cuts'],(x+right)/2)+1

def height_break(v,normal):
    return (v['bbox'][3]-v['bbox'][1]>=normal*1.06 and
        bool(re.match(r'^\s*(?:[■□◆●★]\s*)?[가-힣 ]{1,26}(?:방법|기준|시행|요령|안내|절차|대상|장소|요금|필수|사항|구분|변경|감면|기간|신청|규정|시간|이용)\s*$',v['text'])))
def blocks(plan):
    if plan.get('exterior_parts'):
        import fold_panels
        return fold_panels.parts(plan)
    if plan.get('inset_frames'):
        import inset_columns
        return inset_columns.content(plan)
    """Keep broad titles in a separate block. Isolate paragraphs at real
    whitespace, not at a fixed number of characters. Return original
    column numbers; a cover or a full-width page banner may come first."""
    if plan.get('paired_band'):
        import band_columns
        return band_columns.content(plan)
    def ht(v):return v['bbox'][3]-v['bbox'][1]
    allrows=plan['panels']
    num=plan['fold_count']
    normal=median(ht(v) for r in allrows for v in r)
    order=list(range(num))
    covers=[]
    for j,p in enumerate(allrows):
        if j==num:continue
        if not 2<=len(p)<=9 or not _title(p):continue
        large=[u for u in p if ht(u)>normal*1.6]
        if large and _title(large):covers.append(j)
    if plan.get('primary_side') in order:covers=[plan['primary_side']]
    if len(covers)==1:
        i=covers[0];order.remove(i);order.insert(0,i)
    if plan.get('title_banner'):order.insert(0,num)
    rendered=[]
    for idx in order:
        panel=allrows[idx]
        def append(rows,banner=False):
            if not rows:return
            t='\n'.join(v['text']for v in rows)
            meta=dict(column=idx+1,reading_layout='independent_panels')
            if plan.get('verified_print_spread'):
                meta['print_span']=[min(x['bbox'][1] for x in rows),max(x['bbox'][3] for x in rows)]
                if banner and ('“' in t or '”' in t or '!' in t):banner=False
            if banner and 4<=len(compact(t))<=105:
                meta['panel_heading']=t
                if plan.get('headline_rows') and idx==plan.get('primary_side'):
                    meta['verified_fold_face']=[v['bbox']for v in rows]
            rendered.append((t,meta))
        if len(covers)==1 and covers[0]==idx:
            tallest=max(ht(v)for v in panel)
            large=plan.get("headline_rows") or [i for i,v in enumerate(panel)if ht(v)>max(normal*1.6,tallest*.75)]
            if large and large==list(range(large[0],large[-1]+1)):
                append(panel[large[0]:large[-1]+1],True)
                append(panel[:large[0]])
                panel=panel[large[-1]+1:]
                if 'primary_side' not in plan:
                    append(panel)
                    continue
        if idx==num:
            append(panel,True);continue
        group=[]
        for v in panel:
            if group:
                gap=v['bbox'][1]-group[-1]['bbox'][3]
                prev=group[-1]['text']
                boundary=gap>max(7,normal*.66) and (len(group)>=2 or ht(v)>normal*1.25)
                if re.search(r'(?:다만|이때|따라서|또는|그리고|변경|단[,，]|제외|예외|※)',v['text'][:4]):boundary=False
                if re.search(r'및$|하는$|위한$|또는$|때$|[,，]$|이나$|경우$',prev):boundary=False
                if plan.get('verified_print_spread') and re.match(r'^[■□○◈◆▶●]\s*[가-힣]',v['text']):
                    boundary=True
                if 'primary_side' in plan and height_break(v,normal):boundary=True
                if boundary and plan.get('grid_extents'):
                    from spread_geometry import inside
                    if inside(plan,idx,group[-1],v):boundary=False
                if boundary:append(group);group=[]
            group.append(v)
        append(group)
    return rendered
