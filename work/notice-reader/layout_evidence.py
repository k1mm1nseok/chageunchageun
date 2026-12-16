"""Map native PDF words to original-page coordinates without guessed headings."""
import re


def compact(s):return re.sub(r'\s+','',s)


def word_lines(words,width):
    bands=[]
    for w in sorted(words,key=lambda w:(w['top'],w['x0'])):
        if not w.get('text','').strip():continue
        band=next((b for b in reversed(bands[-3:]) if abs(b['top']-w['top'])<=3),None)
        if band is None:band={'top':w['top'],'words':[]};bands.append(band)
        band['words'].append(w)
    result=[]
    for b in bands:
        ws=sorted(b['words'],key=lambda w:w['x0']);segments=[];current=[]
        for w in ws:
            if current and w['x0']-current[-1]['x1']>max(36,width*.10):segments.append(current);current=[]
            current.append(w)
        if current:segments.append(current)
        for seg in segments:
            result.append({'text':' '.join(w['text'] for w in seg),
                'bbox':[min(w['x0'] for w in seg),min(w['top'] for w in seg),max(w['x1'] for w in seg),max(w['bottom'] for w in seg)],
                'parallel_segments':len(segments)>1,'reading_order_inferred':False})
    return result


def attach(passages,records):
    for record in records:
        if record.get('kind')!='layout_lines':continue
        for p in passages.values():
            if p['page']!=record['page']:continue
            text=compact(p['text'])
            p['page_geometry']={'width':record['width'],'height':record['height'],'coordinate_system':'original_pdf_points_top_left'}
            matches=[line for line in record['lines'] if len(compact(line['text']))>=2 and compact(line['text']) in text]
            cp=record.get('column_plan') or {}
            if cp.get('fold_count'):
                matches=[line for line in matches if line.get('panel_number')==p.get('column')]
                if p.get('parallel_caption'):
                    rectangles=p['parallel_caption']
                    matches=[v for v in record['lines'] if v.get('panel_number')==p.get('column')
                             and v['bbox'] in rectangles and compact(v['text']) in text]
                if p.get('print_span'):
                    a,b=p['print_span']
                    matches=[v for v in matches if a<=v['bbox'][1] and v['bbox'][3]<=b]
            elif p.get('column') and record.get('column_plan'):
                split=record['column_plan']['split']
                matches=[line for line in matches if (line['bbox'][0]>split)==(p['column']==2)]
            for line in p.get('ocr_lines',[]):
                box=line.get('box',[])
                if len(box)!=4 or not all(isinstance(v,(int,float)) for v in box):continue
                x,y,w,h=box
                if not (0<=x<x+w<=1.001 and 0<=y<y+h<=1.001):continue
                if compact(line['text']) not in text:continue
                width,height=record['width'],record['height']
                matches.append({'text':line['text'],'bbox':[x*width,y*height,(x+w)*width,(y+h)*height],
                    'origin':'ocr_normalized_render_box','transform':'render_scale_only_no_deskew',
                    'parallel_segments':False,'reading_order_inferred':False})
            if matches:p['layout_evidence']=matches
            if not cp.get('fold_count') and not p.get('column') and record.get('column_plan'):
                if record['column_plan'].get('booklet') and not p.get('ocr'):
                    # A failed alignment invalidates assignment of unlabelled
                    # fragments too. A row without digits can still be an exception.
                    p['ambiguous_panel']=True
                # Incomplete round-trip. Do not make a clock or price from
                # one side evidence for a sentence in the other.
                split=record['column_plan']['split']
                for line in p['text'].splitlines():
                    fragments=[v for panel in record['column_plan']['panels'] for v in panel
                               if len(compact(v['text']))>=2 and compact(v['text']) in compact(line)]
                    if {int(v['bbox'][0]>split) for v in fragments}=={0,1} and re.search(r'\d',line):
                        p.setdefault('unresolved_columns',[]).append(line.strip())
            if any(l['parallel_segments'] for l in matches):p['layout_quality']={'parallel_text_regions':True,'reading_order_verified':False}
    return passages

def column_plan(words,width,tables):
    """Only two full-height article panels with a real, empty gutter.
    Reject drawings with rotated text, crossing rules, price lists and
    ambiguous row pairs. Never sort an arbitrary table by x then y.
    """
    if not words or width<=0 or any(not w.get('upright',True) for w in words):return
    occupied=sorted((w['x0'],w['x1']) for w in words)
    right=occupied[0][1]
    gaps=[]
    for a,b in occupied[1:]:
        if a-right>=max(16,width*.035) and .31*width<(a+right)/2<.69*width:
            gaps.append((right,a))
        right=max(right,b)
    # A whitespace lane inside a ruled table cannot separate two articles.
    gaps=[g for g in gaps if not any(t.bbox[0]<sum(g)/2<t.bbox[2] for t in tables)]
    if len(gaps)!=1:return
    split=sum(gaps[0])/2
    if any(t.bbox[0]<split<t.bbox[2] for t in tables):return
    panels=[]
    for side in (0,1):
        part=[w for w in words if int(w['x0']>split)==side]
        lines=word_lines(part,width)
        if len(lines)<4:return
        long=[v for v in lines if len(re.findall('[가-힣]',v['text']))>=7]
        # One side can be a short, ruled schedule instead of an article.
        # Accept only an intact table entirely in this panel, and preserve
        # its own row labels and coordinates in the subsequent table pass.
        in_panel=[t for t in tables if int(t.bbox[0]>split)==side and
                  t.bbox[2]-t.bbox[0]>=width*.20 and len(getattr(t,'rows',[]))>=2]
        if in_panel:
            # A large gap between cells on the very same horizontal band
            # is a column divider inside this grid, not an article break.
            joined=[]
            for line in lines:
                x,y,r,b=line['bbox']
                if joined:
                    prev=joined[-1]
                    x0,y0,r0,b0=prev['bbox']
                    if (abs(y0-y)<2 and r0<=x and
                          any(t.bbox[0]-1<=x0 and r<=t.bbox[2]+1 and
                              t.bbox[1]-1<=min(y0,y) and max(b,b0)<=t.bbox[3]+1 for t in in_panel)):
                        prev.update(text=prev['text']+' '+line['text'],bbox=[x0,min(y0,y),r,max(b,b0)],parallel_segments=False)
                        continue
                joined.append(line)
            lines=joined
            if len(lines)<4:return
            panels.append(lines)
            continue
        if len(long)<2:return
        # Each article needs its own statement or several labelled fields.
        if not (any(re.search(r'(?:다|요|니다|세요)[.!?]$',v['text']) for v in long)
                or sum(bool(re.match(r'^[•○□ -]*[가-힣 ]{2,16}[:：]',v['text'])) for v in lines)>=2):return
        panels.append(lines)
    if tables and all(any(int(t.bbox[0]>split)==side for t in tables) for side in (0,1)):
        # Parallel tables may be halves of one grid. No implicit association.
        if not all(any(re.search(r'(?:다|요)[.!?]$',l['text']) for l in p) for p in panels):return
    if min(v[-1]['bbox'][3] for v in panels)<=max(v[1]['bbox'][1] for v in panels):return
    return {'split':split,'panels':panels}

def column_text(plan,original):
    """Prove order inside each original line and no omitted or duplicated
    characters before changing read order. Keep original glyphs and punctuation."""
    if not plan:return
    if plan.get("booklet"):return booklet_text(plan,original)
    aligned=paired_lines(plan,original)
    if aligned:return aligned
    # The PDF words and the native text engine may break one line
    # differently on a two-panel page. Only restore a panel if its exact
    # sequence can be read back by moving between columns in actual gaps.
    # This cannot move the digits of a clock, decimal or phone number.
    return booklet_text(plan,original,require_gutter=True)

def paired_lines(plan,original):
    left,right=plan['panels']
    labels=[[compact(line['text']) for line in panel] for panel in (left,right)]
    # Every original line is a left fragment, a right fragment, or both.
    # Round-trip to the *original*, not just an equal bag of characters.
    states={(0,0)}
    for text in original.splitlines():
        target=compact(text)
        if not target:continue
        candidates=set()
        for i,j in states:
            a=labels[0][i] if i<len(left) else ''
            b=labels[1][j] if j<len(right) else ''
            if a==target:candidates.add((i+1,j))
            if b==target:candidates.add((i,j+1))
            if a and b and a+b==target:candidates.add((i+1,j+1))
        states=candidates
        if not states or len(states)>20:return
    if (len(left),len(right)) not in states:return
    return ['\n'.join(v['text'] for v in panel) for panel in (left,right)]

ARTICLE=re.compile(r'^\d{1,2}[.)]?\s+[가-힣][^\n]{2,74}$')
FIELD=re.compile(r'^(?:대상|내용|기간|방법|장소|문의처?|구비서류|제출서류|신청(?:기간|방법|장소|기한)|지원(?:내용|금액|기간|대상|방법)|접수(?:기간|방법))')
def booklet_plan(words,width,tables):
    """Two facing sheets. Require separate titles, fields and a clear spine.
    Permit a short rotated index tab only in the outer margin."""
    if not words or width<=0:return
    split=width/2
    for w in words:
        if w['x0']<split<w['x1']:return
        if not w.get('upright',True) and (len(w['text'])>8 or re.search(r'\d',w['text']) or
                (w['x0']<.92*width and w['x1']>.08*width)):return
    if any(t.bbox[0]+1<split<t.bbox[2]-1 for t in tables):return
    parts=[[w for w in words if int(w['x0']>=split)==i] for i in (0,1)]
    if not all(parts) or min(w['x0'] for w in parts[1])-max(w['x1'] for w in parts[0])<max(18,.035*width):return
    panels=[word_lines(part,width) for part in parts]
    for panel in panels:
        if not any(ARTICLE.fullmatch(v['text']) for v in panel):return
        fields={m[0] for v in panel if (m:=FIELD.match(compact(v['text'])))}
        if len(fields)<3:return
    return dict(split=split,panels=panels,booklet=True)

def booklet_text(plan,original,require_gutter=False):
    # Poppler may wrap a long field differently. Only accept an interleaving
    # of the two exact ordered strings, with at most one gutter per line.
    a,b=[''.join(compact(v['text']) for v in panel) for panel in plan['panels']]
    states={(0,0)}
    for line in original.splitlines():
        target=compact(line)
        if not target:continue
        if len(target)>800:return
        cuts=range(len(target)+1)
        if require_gutter:
            cuts={0,len(target)}
            for m in re.finditer(r'[ \t]{2,}',line):
                cuts.add(len(compact(line[:m.start()])))
        states={(x+n,y+len(target)-n) for x,y in states for n in cuts
                if a.startswith(target[:n],x) and b.startswith(target[n:],y)}
        if not states or len(states)>20:return
    if (len(a),len(b)) in states:
        return ['\n'.join(v['text'] for v in panel) for panel in plan['panels']]

def printed_line(text,boxes):
    """Return a unique, complete baseline; a word across the page with
    the same spelling is not a physical duplicate. Never use OCR as a
    second native observation and never assemble across different lines.
    """
    if not boxes or len(boxes)>120 or '\n' in text.strip():return
    wanted=compact(text)
    if not 4<=len(wanted)<=220:return
    valid={}
    for v in boxes:
        b=v.get('bbox') or []
        if len(b)!=4 or not all(isinstance(i,(float,int))for i in b) or v.get('origin'):return
        if b[2]<=b[0] or b[3]<=b[1]:return
        if compact(v.get('text','')):valid[tuple(b),compact(v['text'])]=v
    candidates=[]
    ordered=sorted(valid.values(),key=lambda a:a['bbox'][0])
    for i,v in enumerate(ordered):
        part=compact(v['text'])
        if part==wanted:candidates.append([v]);continue
        if not wanted.startswith(part):continue
        x,y,r,b=v['bbox']
        for w in ordered[i+1:]:
            a,t,c,d=w['bbox']
            if a<r-.3 or abs((y+b)-(t+d))>max(3,min(b-y,d-t)*.65):continue
            if part+compact(w['text'])==wanted:
                candidates.append([v,w])
            # Never jump over another printed item on this line.
            break
    if len(candidates)==1:return candidates[0]

def wrap_notes(passages):
    """Restore a hanging indent in a numbered note before interpreting it.
    Some PDFs leave a paragraph break in the middle of a word. Demand
    unbroken margin, baseline and letter-size evidence on the same page.
    Preserve all original characters, spaces and the source coordinates.
    """
    out={};prior=None
    def line(p):
        if not p or any(k in p for k in ('column','ocr','layout_cells','table_context','unreadable_page','extraction_warnings','ambiguous_panel','non_grid_text')):return
        if any(compact(line)!=compact(p['text']) for line in p.get('coordinate_reading_lines',[])):return
        marks=printed_line(p['text'],p.get('layout_evidence',[]))
        if not marks or len(marks)!=1 or marks[0].get('parallel_segments'):return
        return marks[0]
    for key,v in passages.items():
        before=out.get(prior)
        if before and v['page']==before['page'] and re.match(r'^\s*\d{1,2}[.)]\s+[가-힣]',before['text']) and re.search('[가-힣]$',before['text'].strip()) and re.match(r'^\s*[가-힣]',v['text']) and not re.match(r'^\s*(?:[가-하][.)]|제\s*\d+|참고|붙임|첨부|별표|별지|일시\s*[:：]|주소\s*[:：])',v['text']) and re.search(r'(?:다|요)\s*[.!]\s*$',v['text']):
            z=line(before);q=line(v)
            if z and q:
                x,y,r,b=z['bbox'];a,t,c,d=q['bbox']
                h=b-y
                width=v.get('page_geometry',{}).get('width',0)
                if (width>0 and r-x>.63*width and .82*h<d-t<1.18*h and .55*h<a-x<3.2*h
                        and c<=r+1.5*h and 0<=t-b<1.72*h and 45<=len(compact(before['text']))<=190 and len(compact(v['text']))>=8):
                    out[prior]=dict(before,text=before['text']+'\n'+v['text'],layout_evidence=[z,q],continued_source=key)
                    if 'coordinate_reading_lines' in before or 'coordinate_reading_lines' in v:
                        out[prior]['coordinate_reading_lines']=[z['text'],q['text']]
                    prior=None
                    continue
        out[key]=v;prior=key
    return out
