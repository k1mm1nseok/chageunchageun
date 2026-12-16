"""Resolve a replacement on the same line as a visibly cancelled value.

A PDF may include both the deleted text and the new text in normal reading
order. Never infer a cancellation from two values, from colour, or from a
rule alone. The upload remains immutable. Store both readings and the boxes
behind every projection. Decline whole pages on ambiguous alignment.
"""
import re
from bisect import bisect_left,bisect_right
from collections import Counter
import math

DATE=r'(?:(?:19|20)[0-9]{2}[.년/-])?(?:0?[1-9]|1[012])[.월/-](?:[12][0-9]|3[01]|0?[1-9])[.일]?(?:[(][월화수목금토일](?:요일)?[)])?'
TIME=r'(?:(?:[01]?[0-9]|2[0-3])[:시][0-5][0-9]분?|24:00)'
SPAN=DATE+'(?:'+TIME+')?'
SPAN=SPAN+'(?:[~∼～–]'+SPAN+')?'
VALUE=re.compile(r'(?P<date>'+SPAN+r')|(?P<time>'+TIME+r')|(?P<value>(?:[0-9]{1,3}(?:,[0-9]{3}){1,4}|[0-9]{1,13})(?:[.][0-9]{1,4})?(?:만|천|억)?원|[0-9]{1,3}(?:[.][0-9]{1,3})?%)')
def compact(s):return re.sub(r'\s','',s)
def _sequence(s):
    m=VALUE.fullmatch(s)
    if not m:return None
    if m.lastgroup=='date':
        return 'date',len(re.findall('[~∼～–]',s)),len(re.findall(TIME,s))
    return (m.lastgroup, s[-1] if m.lastgroup=='value' else '')
def _colour(c):
    colour=c.get('non_stroking_color')
    if not isinstance(colour,(tuple,list)) or len(colour) not in (1,3):return None
    if not all(isinstance(k,(float,int)) and 0<=k<=1 for k in colour):return None
    return tuple(round(z,2)for z in colour)*(3 if len(colour)==1 else 1)
def _text(chars):return ''.join(c['text']for c in chars)
def _box(chars):return [chars[0]['x0'],min(c['top']for c in chars),chars[-1]['x1'],max(c['bottom']for c in chars)]
def _interpret(band,a,x,b):
    """Require the whole run to be crossed close to the centre and a
    different, clearly visible second value in one contrasting ink."""
    old=[c for c in band if a<=c['mx']<=b]
    if not 3<=len(old)<=86:return
    height=old[0]['h']
    if height<4 or height>70:return
    if abs(a-old[0]['x0'])>height*.24 or abs(b-old[-1]['x1'])>height*.24:return
    if not all(.31<=(x-c['top'])/c['h']<=.64 for c in old):return
    if any(d['x0']-c['x1']>1.25*height for c,d in zip(old,old[1:])):return
    cancelled=_text(old); shape=_sequence(cancelled)
    if not shape:return
    ink=_colour(old[0])
    if not ink or max(ink)>.65 or any(_colour(z)!=ink for z in old):return
    after=[c for c in band if c['mx']>b]
    if not after or not -.15*height<after[0]['x0']-b<=1.55*height:return
    pen=_colour(after[0])
    if not pen or max(pen)-min(pen)<.25 or min(pen)>.53 or sum(abs(u-v)for u,v in zip(ink,pen))<.40:return
    group=[]
    for c in after:
        if _colour(c)!=pen or abs(c['h']-height)>.32*height:break
        if group and c['x0']-group[-1]['x1']>1.25*height:break
        group.append(c)
    if not group or len(group)>90:return
    # A description in the replacement ink, not another value, may follow.
    whole=_text(group)
    active=re.sub(r'(?:[(](?:낮|정오|오전|오후)[)]|까지|부터|마감)$','',whole)
    if _sequence(active)!=shape or active==cancelled:return
    new=group[:len(active)]
    if _text(new)!=active:return
    return dict(cancelled=cancelled,active=active,previous_box=_box(old),current_box=_box(new),kind=shape[0])

def detect(page):
    if getattr(page,'rotation',0) or len(page.chars)>28000:return []
    rules=[]
    for s in page.lines:
        if not s.get('stroke') or (s.get('linewidth')or 0)>2 or s['width']<14 or s['height']>.3:continue
        if s.get('dash')and s['dash'][0]:continue
        rules.append((s['x0'],(s['top']+s['bottom'])/2,s['x1']))
    if not rules or len(rules)>4500:return []
    chars=[]
    for c in page.chars:
        t=c['text']
        if not c.get('upright',True) or not t.strip():continue
        h=c['bottom']-c['top']
        if not 3<h<85 or c['x1']<=c['x0']:continue
        chars.append(dict(text=t,top=c['top'],bottom=c['bottom'],x0=c['x0'],x1=c['x1'],
            non_stroking_color=c.get('non_stroking_color'),h=h,mx=(c['x1']+c['x0'])/2,cy=c['top']+h/2))
    chars.sort(key=lambda z:z['cy']);ys=[z['cy']for z in chars]
    found=[];seen=set();seen_chars=0
    for a,x,b in rules:
        near=chars[bisect_left(ys,x-14):bisect_right(ys,x+14)]
        seen_chars+=len(near)
        if seen_chars>500000:return []
        band=sorted((c for c in near if abs(c['cy']-x)<.235*c['h']),key=lambda z:z['mx'])
        if not band:continue
        item=_interpret(band,a,x,b)
        if not item:continue
        l,t,r,d=item['current_box']
        if any(t+.24*(d-t)<y<d-.24*(d-t) and min(r,j)-max(l,i)>.17*(r-l) for i,y,j in rules):continue
        if any(not math.isfinite(v) for v in item['current_box']+item['previous_box']):continue
        token=tuple(item['previous_box'])
        if token not in seen:found.append(item);seen.add(token)
        if len(seen)>30:return []
    return found

def span(line,edit):
    a,b=edit['cancelled'],edit['active']
    s=compact(line); k=s.find(a+b)
    if k<0:return
    chars=[i for i,c in enumerate(line) if not c.isspace()]
    left,right=chars[k],chars[k+len(a)]
    if left and line[left-1].isdecimal():return
    return left,right

def project(page_texts,records,ocr):
    """All-or-nothing per page. Operate before column or grid assignment.
    Each cancelled+active run must be present once, on a single line,
    both in the native extraction and in the independent layout reader."""
    audit={}
    for rec in records:
        edits=rec.get('strike_pairs')
        if rec.get('kind')!='layout_lines'or not edits:continue
        p=rec['page']
        if rec.get('column_plan') or rec.get('printed_rows')or rec.get('amount_panels'):continue
        refs=[r for r in records if r.get('page')==p]
        if any(r.get('kind')not in ('layout_lines','reading_lines',None,'cell_grid') or r.get('warning')for r in refs):continue
        page,divider,supplement=page_texts[p-1].partition('\n\n[사진에서 추가로 읽은 글자]\n')
        if p in ocr and (not ocr[p].get('mixed_native_ocr') or not divider):continue
        if any(e['cancelled'] in compact(supplement)or e['active'] in compact(supplement)for e in edits):continue
        native=page.splitlines()
        if re.search('변경전.{0,16}변경후|개정전.{0,16}개정후|신구조문',compact(page)):continue
        lines=[z['text']for z in rec['lines']]
        if not all(1==sum(compact(v).count(e['cancelled']+e['active'])for v in ss)
                   and any(span(v,e)for v in ss) for ss in (native,lines) for e in edits):continue
        if len({e['cancelled']+e['active']for e in edits})!=len(edits):continue
        def revise(s):
            if isinstance(s,list):return [revise(v)for v in s]
            if isinstance(s,dict):return {k:revise(v) if k not in ('strike_pairs','bbox','cell_boxes') else v for k,v in s.items()}
            if not isinstance(s,str):return s
            revised=[]
            for raw in s.splitlines(keepends=True):
                for edit in sorted(edits,key=lambda e:-len(e['cancelled'])):
                    loc=span(raw,edit)
                    if loc:raw=raw[:loc[0]]+raw[loc[1]:]
                revised.append(raw)
            return ''.join(revised)
        new=revise(page)
        if any(compact(new).count(e['active'])<compact(page).count(e['active'])
               or compact(new).count(e['cancelled'])!=compact(page).count(e['cancelled'])-sum(e['cancelled'] in x['cancelled']for x in edits)
               for e in edits):continue
        aligned=revise(refs)
        orphan=False
        for old,row in zip(refs,aligned):
            if old is rec:continue
            for field in ('rows','physical_text','lines','cells'):
                if field not in row:continue
                def flat(v):
                    if isinstance(v,list):return ''.join(flat(t)for t in v)
                    if isinstance(v,dict):return compact(v.get('text',''))
                    return compact(str(v))
                prior,current=flat(old[field]),flat(row[field])
                if any(e['cancelled']+e['active'] in current or
                       (e['cancelled'] in prior and e['cancelled'] not in compact(new) and e['cancelled'] in current)
                       for e in edits):orphan=True
        if orphan:continue
        audit[p]=edits
        page_texts[p-1]=new+divider+supplement
        for old,row in zip(refs,aligned):old.update(row)
    return audit

def attach(passages,audit):
    for row in passages.values():
        for edit in audit.get(row['page'],()):
            if edit['active'] in compact(row['text']):
                row.setdefault('printed_revisions',[]).append(edit)
