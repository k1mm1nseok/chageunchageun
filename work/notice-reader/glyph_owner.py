"""Reconcile duplicate text when the edge of one glyph touches two cells.

A cropped glyph can appear twice, e.g. in a weekday and a lunch row. Only
change output if the normal crop and centre paths account for every glyph,
including punctuation, and all duplicates are explained by a shallow
overlap on a shared edge. Never assign half-covered or unowned characters.
"""
from collections import Counter
import math
def count(t):return Counter(''.join(t.split()))
def text(row):return ''.join(x['text']for x in row)
def _inside(c,x,y):
    return c[0]<=x<c[2] and c[1]<=y<c[3]
def _fraction(c,v):
    return (max(0,min(c[2],v['x1'])-max(c[0],v['x0']))/(v['x1']-v['x0'])
           *max(0,min(c[3],v['bottom'])-max(c[1],v['top']))/(v['bottom']-v['top']))
def restore(page,table,current):
    if not callable(getattr(table,'extract',None)) or not hasattr(page,'chars') or not 2<=len(current)<=350:return
    box=table.bbox
    chars=[v for v in page.chars if v['text'].strip() and v['x0']<box[2] and v['x1']>box[0] and v['top']<box[3] and v['bottom']>box[1]]
    if not chars or len(chars)*len(current)>2800000:return
    total=count(text(chars))
    raw=count(''.join(current.values()))
    if raw==total or total-raw:return
    # Only reconcile surplus characters, not a missing source or a replacement.
    if sum((raw-total).values())>min(120,len(chars)*.28):return
    ink={c:[]for c in current}
    copies={c:[]for c in current}
    repeated=0
    for v in chars:
        if (not v.get('upright',True) or v['x1']<=v['x0'] or v['bottom']<=v['top']
            or not all(math.isfinite(v[z])for z in ['x0','x1','top','bottom'])):return
        x=(v['x0']+v['x1'])*.5;y=(v['top']+v['bottom'])*.5
        holders=[c for c in current if _inside(c,x,y)]
        if len(holders)!=1:return
        c=holders[0]
        ink[c].append(v)
        if _fraction(c,v)<.77:return
        for other in current:
            if other[0]>=v['x1'] or other[2]<=v['x0'] or other[1]>=v['bottom'] or other[3]<=v['top']:continue
            copies[other].append(v)
            if other!=c:
                if _fraction(other,v)>.18:return
                # Do not break continuous telephone numbers or tokens
                # across neighbouring narrow, side-by-side boxes.
                if min(abs(c[1]-other[3]),abs(c[3]-other[1]))>=.1:return
                repeated+=1
    if repeated==0 or any(count(text(copies[c]))!=count(t)for c,t in current.items()):return
    result={}
    exact=table.extract()
    if len(exact)!=len(table.rows):return
    for row,strings in zip(table.rows,exact):
        if len(row.cells)!=len(strings):return
        for c,t in zip(row.cells,strings):
            if not c:continue
            if c not in current or not isinstance(t,str) or count(t)!=count(text(ink[c])):return
            if c in result and result[c]!=t:return
            if count(t)==count(current[c]):
                if ''.join(t.split())!=''.join(current[c].split()):return
                result[c]=current[c]
            else:
                # The retained text must be a subsequence on its own.
                stream=iter(''.join(current[c].split()))
                if not all(x in stream for x in ''.join(t.split())):return
                result[c]=t
    if set(current)!=set(result) or count(''.join(result.values()))!=total:return
    return result
