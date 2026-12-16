"""Reconstruct an open outer edge when the PDF contains matching end points.

Only two exterior lines may be virtual. Every inside split, heading and
value must come from the physical file. A single unmatched horizontal rule,
a pair of underlines or adjacent columns of page text are not a table.
"""
def bounds(horizontal):
    # Coalesce adjoining horizontal segments drawn one cell at a time.
    lines=[]
    for e in sorted(horizontal,key=lambda x:(x['top'],x['x0'])):
        y=e['top']
        if not lines or y-lines[-1][0]>1.6:lines.append((y,[]))
        lines[-1][1].append((e['x0'],e['x1']))
    for y,spans in lines:
        edges=[]
        for left,right in sorted(spans):
            if edges and left-edges[-1][1]<1.7:
                edges[-1]=(edges[-1][0],max(edges[-1][1],right))
            else:edges.append((left,right))
        for x,r in edges:
            if r-x>68:yield x,y,r

def open_header_sides(table):
    # A shaded header can include two vertical edges that stop at its
    # base. A complete header alone is not a complete rectangular grid.
    rows=table.rows
    if len(rows)==3:
        # Only consider short grids with one unsplit period and a
        # different, independently divided, interior column.
        n=len(rows[0].cells)
        if n<4 or any(len(row.cells)!=n for row in rows):return ()
        if not (any(a and not b and abs(a[3]-table.bbox[3])<2 for a,b in zip(rows[1].cells[1:-1],rows[2].cells[1:-1])) and
                any(a and b and abs(a[3]-b[1])<1 for a,b in zip(rows[1].cells[1:-1],rows[2].cells[1:-1]))):return ()
    if not 3<=len(rows)<=100 or not 3<=len(rows[0].cells)<=12:return ()
    if not all(rows[0].cells) or any(len(r.cells)!=len(rows[0].cells)for r in rows[1:]):return ()
    return tuple(j for j in [0,len(rows[0].cells)-1] if all(not v.cells[j]for v in rows[1:]))
def proven_flanks(page,old,new):
    """Allow the projection only when it explains previously unboxed ink.
    Preserve every observed internal rectangle, account for every printed
    character and require a real rule crossing both ends of each new cell.
    """
    sides=open_header_sides(old)
    if not sides or len(old.rows)!=len(new.rows)or len(new.rows[0].cells)!=len(old.rows[0].cells):return False
    # Splitting a paragraph solely because its two exterior labels span
    # the paragraph separates a condition from its sanction. Expand only
    # to recover a real, nested interior split under the same side label.
    if not any(1<sum(r.cells[j] is not None for r in old.rows[1:])<len(old.rows)-1
               for j in range(1,len(old.rows[0].cells)-1)) and not shared_window(page,new):return False
    if not getattr(page,'chars',None):return False
    from collections import Counter
    def compact(s):return ''.join(s.split())
    hs=list(bounds(e for e in page.edges if e.get('orientation')=='h' and e['x1']-e['x0']>5))
    raw=new.extract();initial=old.extract();slabs=set();data=0
    if not raw or len(raw)!=len(new.rows):return False
    for i,(a,b)in enumerate(zip(old.rows,new.rows)):
        if len(a.cells)!=len(b.cells)or len(raw[i])!=len(a.cells):return False
        for j,(oldcell,newcell) in enumerate(zip(a.cells,b.cells)):
            if oldcell:
                if not newcell or any(abs(q-r)>2 for q,r in zip(oldcell,newcell)):return False
                if compact(initial[i][j]or'')!=compact(raw[i][j]or''):return False
            elif newcell:
                if j not in sides:return False
                x,y,r,w=newcell
                if not all(any(L<=x+2 and R>=r-2 and abs(t-Y)<2 for L,t,R in hs)for Y in (y,w)):return False
                if max(abs(x-new.rows[0].cells[j][0]),abs(r-new.rows[0].cells[j][2]))>1:return False
                if (raw[i][j] or '').strip():data+=1
            if newcell:slabs.add(newcell)
    if not data:return False
    # Counters over the actual glyphs detect a clipped digit or a piece of
    # text captured on both edges even when extraction appeared to succeed.
    l,y,r,b=new.bbox
    owned=''.join(c['text']for c in page.chars if l<=(c['x0']+c['x1'])/2<r and y<=(c['top']+c['bottom'])/2<b)
    text=''.join((x or '')for row in raw for x in row)
    if not text.strip()or Counter(compact(text))!=Counter(compact(owned)):return False
    chars=''.join((page.crop(c).extract_text()or'')for c in slabs)
    if Counter(compact(chars))!=Counter(compact(owned)):return False
    from pdf_tables import merged_grid
    grid=merged_grid(page,new)
    return bool(grid and len(grid['rows'])==len(new.rows)-1 and all(v[0].strip() for v in grid['rows']))

def rectangles(page,tables):
    hor=[];vert=[]
    for e in page.edges:
        if e.get('orientation')=='h' and e['x1']-e['x0']>5:hor.append(e)
        if e.get('orientation')=='v' and e['bottom']-e['top']>5:vert.append(e)
    if len(hor)+len(vert)>5400 or not vert:return []
    hs=list(bounds(hor))
    if len(hs)>380:return []
    # Prefer the existing table's own vertical extent. Otherwise require
    # a full-height interior rule with both physical ends accounted for.
    pairs=set((round(t.bbox[1],2),round(t.bbox[3],2)) for t in tables)
    pairs.update((round(e['top'],2),round(e['bottom'],2)) for e in vert if e['bottom']-e['top']>32)
    out=[]
    for a,b in sorted(pairs,key=lambda p:p[0]-p[1]):
        if b-a<31:continue
        for l,top,r in hs:
            if abs(top-a)>2:continue
            if not any(abs(x-l)<2 and abs(y-b)<2 and abs(z-r)<2 for x,y,z in hs):continue
            if not any(a+6<y<b-6 and min(z,r)-max(x,l)>.58*(r-l) for x,y,z in hs):continue
            if not any(l+8<e['x0']<r-8 and e['top']<=a+3 and e['bottom']>=b-3 for e in vert):continue
            if any(x-2<=l and r<=z+2 and y-2<=a and b<=w+2 for x,y,z,w in out):continue
            if any(abs(l-t.bbox[0])<2 and abs(r-t.bbox[2])<2 and t.bbox[1]<=a+2 and t.bbox[3]>=b-2
                   and all(c for c in t.rows[0].cells)and not open_header_sides(t) for t in tables):continue
            if not any(not any(abs(e['x0']-x)<2 and e['top']<=a+3 and e['bottom']>=b-3 for e in vert) for x in (l,r)):continue
            out.append((l,a,r,b))
    return out

def recover(page,tables):
    if not hasattr(page,'edges'):return tables
    try:
        boxes=rectangles(page,tables)
        if not boxes or len(boxes)>22:return tables
        vertical=[dict(object_type='line',x0=x,x1=x,top=y,bottom=w,
                       width=0,height=w-y,doctop=y+getattr(page,'initial_doctop',0))
                  for l,y,r,w in boxes for x in (l,r)]
        candidates=page.find_tables(dict(explicit_vertical_lines=vertical))
        kept=list(tables)
        # Double rules can be two physically adjacent box boundaries.
        # Keep the separate intervals as evidence for the second pass.
        from form_columns import aligned_form
        for t in candidates:
            if any(max(abs(x-y)for x,y in zip(t.bbox,box))<2 for box in boxes):continue
            prior=aligned_form(page,t,boxes,kept)
            if prior is None:continue
            t.matched_outer_edges=True
            kept=[v for v in kept if v not in prior]+[t]
        for box in boxes:
            match=[t for t in candidates if max(abs(x-y) for x,y in zip(t.bbox,box))<2]
            if len(match)!=1:continue
            t=match[0]
            if not (2<=len(t.rows)<=130 and 2<=len(t.rows[0].cells)<=12):continue
            raw=t.extract()
            if len([s for s in raw[0] if s and s.strip()])<2:continue
            if not any(row[0] and row[0].strip() and any(s and s.strip() for s in row[1:]) for row in raw[1:]):continue
            l,y,r,w=t.bbox
            old=[v for v in kept if min(r,v.bbox[2])-max(l,v.bbox[0])>3 and min(w,v.bbox[3])-max(y,v.bbox[1])>3]
            if len(old)>1 or any(v.bbox[0]<l-2 or v.bbox[2]>r+2 or abs(v.bbox[1]-y)>2 or abs(v.bbox[3]-w)>2 for v in old):continue
            if old and open_header_sides(old[0]) and max(abs(m-n) for m,n in zip(t.bbox,old[0].bbox))<2:
                if not proven_flanks(page,old[0],t):continue
                t.resolved_flanks=True
            if old and sum(s is not None and bool(s.strip()) for row in old[0].extract() for s in row)>=sum(s is not None and bool(s.strip()) for row in raw for s in row):continue
            t.matched_outer_edges=True
            kept=[v for v in kept if v not in old]+[t]
        return sorted(kept,key=lambda t:(t.bbox[1],t.bbox[0]))
    except (AttributeError,ValueError,IndexError,KeyError,TypeError,ArithmeticError):
        return tables

def dash_settings(page):
    """Join physical dotted PDF rules without constructing new grid lines.

    Require many fine strokes in both directions or several long internal
    dot patterns next to a printed boundary. Character boxes, fills, long
    underlines and decorative backgrounds are not evidence of a grid.
    """
    from collections import Counter
    count=Counter()
    for e in getattr(page,'edges',[]):
        orient=e.get('orientation')
        if orient not in ('h','v') or e.get('object_type')!='line':continue
        length=e['x1']-e['x0'] if orient=='h' else e['bottom']-e['top']
        if .04<=length<1:count[orient,round(e['top'] if orient=='h' else e['x0'],1)]+=1
    good=[k for k,w in count.items()if w>=12]
    if len(good)<3 or len(good)>380:return
    if sum(count[k]for k in good)<150:return
    return {'edge_min_length_prefilter':.04,'join_tolerance':1.9,'snap_tolerance':1.4,'intersection_tolerance':2.3}

def dotted(page,tables):
    """Only refine an existing grid. Preserve its perimeter and boundaries."""
    if not tables:return tables
    try:
        opts=dash_settings(page)
        if not opts:return tables
        precise=page.find_tables(opts)
        result=[]
        def contains(old,new):
            for ix in (0,1):
                earlier={b[ix] for b in old.cells}|{b[ix+2] for b in old.cells}
                later={b[ix] for b in new.cells}|{b[ix+2] for b in new.cells}
                if any(not any(abs(q-v)<=2.3 for v in later)for q in earlier):return False
            return True
        for old in tables:
            matches=[t for t in precise if max(abs(x-y)for x,y in zip(old.bbox,t.bbox))<=2.3
                     and len(old.cells)<len(t.cells)<=1800 and len(old.rows)<=len(t.rows)<=140
                     and 2<=len(t.rows[0].cells)<=12 and contains(old,t)]
            if len(matches)!=1:
                result.append(old);continue
            t=matches[0]
            # A new boundary must not run through the middle of a glyph.
            l,y,r,b=t.bbox
            chars=[c for c in getattr(page,'chars',[]) if c['text'].strip() and
                   l<(c['x0']+c['x1'])/2<r and y<(c['top']+c['bottom'])/2<b]
            if not chars:
                result.append(old);continue
            ys=sorted({box[1] for box in t.cells}|{box[3]for box in t.cells})
            lookup=[[(x0,x1)for x0,y0,x1,y1 in t.cells if y0<=a and y1>=z]for a,z in zip(ys,ys[1:])]
            import bisect
            def safe(c):
                yy=(c['top']+c['bottom'])/2;xx=(c['x0']+c['x1'])/2
                k=bisect.bisect(ys,yy)-1
                return 0<=k<len(lookup) and sum(a+.25<xx<z-.25 for a,z in lookup[k])==1
            if not all(safe(c) for c in chars):result.append(old);continue
            t.dotted_edges=True;result.append(t)
        return result
    except (AttributeError,ValueError,KeyError,TypeError,IndexError,ArithmeticError):return tables

def visible_rules(page, tables):
    """Select clean PDF line boundaries through a gradient or hatched fill.

    Sometimes hundreds of nearly touching colour rectangles are detected as
    a single separator in the *middle* of a label. A stricter parse is only
    eligible when it has more real rows, same physical column tracks and
    preserves every nonblank glyph from the outer rectangle without overlap.
    """
    if not tables or not hasattr(page,'edges'):return tables
    try:
        painted=[e for e in page.edges if e.get('object_type')=='rect_edge'
                 and e.get('orientation')=='h' and e['x1']-e['x0']>40]
        if len(painted)<60:return tables
        strict=page.find_tables({'horizontal_strategy':'lines_strict','vertical_strategy':'lines_strict'})
        def tracks(t):return sorted({round(x,1)for v in t.cells for x in (v[0],v[2])})
        def ok(old,new):
            if not (2<=len(old.rows)<len(new.rows)<=160 and len(old.cells)<len(new.cells)<=1600):return False
            x,y,z,b=old.bbox
            l,t,r,bottom=new.bbox
            if max(abs(x-l),abs(z-r),abs(b-bottom))>1.7 or not 1.5<y-t<27:return False
            if sum(1 for e in painted if t-1<=e['top']<=y+29 and l-2<e['x0']<r)>55:
                xs,ts=tracks(old),tracks(new)
                if len(xs)!=len(ts) or not 3<=len(ts)<=13 or any(abs(a-b)>1.8 for a,b in zip(xs,ts)):return False
                if any(c.bbox!=old.bbox and c.bbox[1]<y and c.bbox[3]>t+1 and c.bbox[0]<r and c.bbox[2]>l for c in tables):return False
                top=[v for v in new.rows[0].cells if v]
                if len(top)<2 or max(v[3]for v in top)-min(v[3]for v in top)>1:return False
                text=[(page.crop(v).extract_text()or'').strip()for v in top]
                if any(not s or len(s)>55 for s in text):return False
                from collections import Counter
                chars=lambda items:Counter(c['text']for c in items if c['text'].strip())
                expected=chars(page.crop(new.bbox).chars)
                if not expected:return False
                counted=Counter()
                for v in new.cells:counted.update(chars(page.crop(v).chars))
                return expected==counted
            return False
        out=[]
        for a in tables:
            hits=[b for b in strict if ok(a,b)]
            if len(hits)==1:
                hits[0].line_header=True
                out.extend(hits)
            else:out.append(a)
        return out
    except (KeyError,TypeError,IndexError,ValueError,AttributeError,ArithmeticError):
        return tables

def uncovered_scopes(page,existing):
    """Some producers paint a tiny background rectangle per glyph. A grid
    formed by actual strokes can vanish completely in the default finder.
    Never accept an extra grid crossing a recovered one, a title frame, a
    blank form, or a cell with a character that has two possible owners.
    """
    if not hasattr(page,'edges') or not hasattr(page,'find_tables'):return existing
    try:
        from collections import Counter
        imports=[e for e in page.edges if e.get('object_type')=='line' and e.get('orientation') in ('h','v')]
        if sum(e['orientation']=='v' for e in imports)<3 or sum(e['orientation']=='h' for e in imports)<5:return existing
        if len(imports)>2200 or sum(e.get('object_type')=='rect_edge' for e in page.edges)<40:return existing
        strict=page.find_tables({'horizontal_strategy':'lines_strict','vertical_strategy':'lines_strict'})
        known=list(existing)
        for tab in strict:
            left,top,right,bottom=tab.bbox
            if not(3<=len(tab.rows)<=125 and 2<=len(tab.rows[0].cells)<=12 and right-left>page.width*.32):continue
            if any(min(right,b.bbox[2])-max(left,b.bbox[0])>1 and
                   min(bottom,b.bbox[3])-max(top,b.bbox[1])>1 for b in known):continue
            labels=tab.rows[0].cells
            if not all(labels) or max(c[3] for c in labels)-min(c[3] for c in labels)>1:continue
            cells=set(tab.cells)
            if any(c[2]-c[0]<6 or c[3]-c[1]<5 for c in cells):continue
            if min(x for x in tab.bbox)<0 or max(right-page.width,bottom-page.height)>.01:continue
            text=lambda block:Counter(c['text'] for c in block.chars if c['text'].strip())
            normal=lambda cell:''.join((page.crop(cell).extract_text()or'').split())
            fields=[normal(v) for v in labels]
            if len(set(fields))!=len(fields) or any(not s or len(s)>28 for s in fields):continue
            import re
            if not any(re.search(r'구분|[자대]격|서류|내용|기간|비고|시기|연번|일시|일정|범위|기준|항목|비용|대상|시간|방법',s) for s in fields):continue
            expected=text(page.crop(tab.bbox))
            if not expected or sum(expected.values())<30:continue
            found=Counter()
            for cell in cells:found.update(text(page.crop(cell)))
            if expected!=found:continue
            # The full rectangular grid must reconstruct the same glyphs.
            from pdf_tables import merged_grid
            result=merged_grid(page,tab)
            if not result or len(result['rows'])!=len(tab.rows)-1:continue
            if any(sum(bool(v.strip())for v in row)<2 for row in result['rows']):continue
            if not any(None in row.cells for row in tab.rows[1:]):continue
            tab.physical_strokes=True
            known.append(tab)
        return known
    except (AttributeError,ValueError,TypeError,KeyError,IndexError,ArithmeticError):
        return existing

def continuous(intervals,start,end,tol=1.8):
    """True only for a single covered span. Do not fill an empty cell."""
    last=start
    for s,e in sorted(intervals):
        if s-last>tol:break
        last=max(last,e)
        if last>=end-tol:return True
    return False

def same_header(header,body):
    if len(header.rows)!=1 or len(body.rows)<2 or len(body.rows)>100:return False
    l,t,r,b=header.bbox
    a,y,z,e=body.bbox
    if r-l<115 or not 5<=b-t<=67 or not b-1.6<=y<=b+85 or e-b<19:return False
    if a<l-1.6 or z>r+1.6 or z-a<.27*(r-l) or r-z<6 and a-l<6:return False
    cols=[cell for cell in header.rows[0].cells if cell]
    if not 2<=len(cols)<=12:return False
    return any(min(abs(c[2]-z),abs(c[2]-a))<1.25 for c in cols[:-1])

def fits(page,head,inside,tbl,hs,vs):
    """Prove a free-standing header + clipped interior as a single grid.

    Two rules must coincide: identical heading/old cell contents and
    rectangles AND a full-height inner ruling joining the two parts.
    Every printed rectangle must be accounted for, including spanned
    blank slots. The two open outer sides are the only reconstructed edges.
    """
    from collections import Counter
    flat=lambda s:''.join((s or '').split())
    if len(tbl.rows)<3 or len(tbl.rows)>108 or not 2<=len(tbl.rows[0].cells)<=12:return False
    left,top,right,bottom=tbl.bbox
    if not any(left+5<e[0]<right-5 and continuous([(y,v)for x,y,v in vs if abs(x-e[0])<=1.2],top,bottom)
               for e in [c for c in head.rows[0].cells if c]):return False
    def items(z):
        return [(c,flat(v))for row,txt in zip(z.rows,z.extract()) for c,v in zip(row.cells,txt) if c]
    raw=items(tbl)
    if not 5<=len(raw)<=650:return False
    if len([v for c,v in raw if abs(c[1]-top)<1])!=len(head.rows[0].cells):return False
    if any(not t or len(t)>37 for c,t in raw if abs(c[1]-top)<1):return False
    retained=items(head)+items(inside)
    if sum(bool(v)for _,v in raw)<sum(bool(v)for _,v in retained)+2:return False
    for c,v in retained:
        same=[t for rect,t in raw if all(abs(a-b)<=1.5 for a,b in zip(c,rect))]
        if same!=[v]:return False
    for (x,y,z,b),v in raw:
        if min(z-x,b-y)<2:return False
        if any(not continuous([(l,r)for l,i,r in hs if abs(at-i)<=1.7],x,z)for at in (y,b)):return False
        if any(not continuous([(a,b)for i,a,b in vs if abs(at-i)<=1.75],y,b)
               for at in (x,z) if left+1.6<at<right-1.6):return False
    source=[c for c in page.chars if left<=(c['x0']+c['x1'])/2<right and top<=(c['top']+c['bottom'])/2<bottom]
    if any(not u.get('upright',True) for u in source):return False
    ink=Counter(flat(''.join(v['text']for v in source)))
    if ink!=Counter(''.join(t for c,t in raw)):return False
    if ink!=Counter(flat(''.join(page.crop(c).extract_text() or ''for c,t in raw))):return False
    from pdf_tables import merged_grid
    grid=merged_grid(page,tbl)
    return bool(grid and len(grid['rows'])==len(tbl.rows)-1 and all(row[0]and row[-1] for row in grid['rows']))

def reunited(page,tables):
    if not 2<=len(tables)<=55:return tables
    try:
        pairs=[(a,b)for a in tables for b in tables if same_header(a,b)]
        if not 1<=len(pairs)<=11:return tables
        from spread_geometry import frame_box
        hs=[(e['x0'],e['top'],e['x1'])for e in page.edges if e.get('orientation')=='h'and e['x1']>e['x0']+4]
        vs=[(e['x0'],e['top'],e['bottom'])for e in page.edges if e.get('orientation')=='v'and e['bottom']>e['top']+4]
        if len(hs)+len(vs)>4700:return tables
        kept=list(tables)
        for a,b in pairs:
            if a not in kept or b not in kept:continue
            x,y,z,_=a.bbox;bottom=b.bbox[3]
            if any(v not in (a,b) and min(z,v.bbox[2])-max(x,v.bbox[0])>2 and min(bottom,v.bbox[3])-max(y,v.bbox[1])>2
                   and not frame_box(v,page.width,page.height)for v in kept):continue
            box=(x,y,z,bottom)
            if any(not any(abs(q-at)<=1.5 and abs(l-x)<=1.7 and abs(r-z)<=1.7 for l,q,r in hs)for at in (y,a.bbox[3],bottom)):continue
            crop=page.crop(box)
            result=crop.find_tables({'explicit_vertical_lines':[x,z]})
            if len(result)!=1:continue
            united=result[0]
            if any(abs(p-q)>1.6 for p,q in zip(box,united.bbox)):continue
            if not fits(page,a,b,united,hs,vs):continue
            united.matched_outer_edges=True
            united.reunited=True
            kept=[v for v in kept if v not in (a,b)]+[united]
        return sorted(kept,key=lambda t:(t.bbox[1],t.bbox[0])) if kept!=tables else tables
    except (AttributeError,TypeError,KeyError,ValueError,IndexError,ArithmeticError):
        return tables

def shared_window(page,table):
    """Two or more events may have one shared interval, even at an edge.

    Require complete interval(s) in the actual tall rectangles, at least
    one independent row of dates, and a nonempty distinguishing column.
    No copying a prior label or guessing endpoints from a numeric pair.
    """
    import re
    cells=table.rows
    raw=table.extract()
    if not 3<=len(cells)<=14 or len(raw)!=len(cells):return False
    widths=len(cells[0].cells)
    if not 4<=widths<=12 or not all(cells[0].cells) or any(len(x)!=widths for x in raw):return False
    date=r'(?:(?:[12]\d{3}|\d\d)[./년-])?(?:0?[1-9]|1[012])[./월-](?:0?[1-9]|[12]\d|3[01])[.일]?(?:\([월화수목금토일](?:요일)?\))?'
    compact=lambda t:''.join((t or '').split())
    common=separate=labels=0
    y=max(a[3]for a in cells[0].cells)
    bottom=table.bbox[3]
    hs=[e for e in page.edges if e['orientation']=='h' and y+2<e['top']<bottom-2]
    for j,name in enumerate(raw[0]):
        title=compact(name)
        body=[compact(t[j])for t in raw[1:]]
        rects=[row.cells[j] for row in cells[1:]]
        if not title or not body[0] or not rects[0]or any(len(t)>67 for t in body):return False
        if any(not t for t in body[1:]):
            if any(rects[1:])or any(body[1:])or not re.search('기간|일정|기한|일자|일시',title):return False
            if not re.fullmatch(date+'[~∼〜～]'+date,body[0]):return False
            a,b,c,d=rects[0]
            if abs(b-y)>1.5 or abs(d-bottom)>1.5:return False
            if any(min(e['x1'],c)-max(e['x0'],a)>2.5 for e in hs):return False
            common+=1
        else:
            if not all(rects) or any(abs(a[3]-b[1])>1 for a,b in zip(rects,rects[1:])):return False
            if len(set(body))>1:
                if all(re.fullmatch(date,t) for t in body):separate+=1
                elif all(re.fullmatch('[가-힣A-Za-z0-9()·ㆍ]{1,24}',t) and re.search('[가-힣A-Za-z]',t) for t in body):
                    labels+=1
    return bool(common and separate and labels)
