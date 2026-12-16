"""Unweave a single form band disrupted by short labels in other columns.

The PDF, all page passages, coordinates and character order inside each
box are immutable. The application can work directly from verified cells
only after an exhaustive reconstruction of the text using those cells.
"""
import re,math
from collections import Counter
def tight(s):return ''.join(s.split())
def same(parts,cells):
    s=tight(''.join(x['text']for x in parts))
    lines=[[tight(x)for x in c['text'].splitlines()if x.strip()]for c in cells]
    if not s or len(s)>5500 or Counter(s)!=Counter(''.join(''.join(l)for l in lines)):return False
    # Reads from left to right on each baseline. Enumerate possible orders
    # only where two columns have the same prefix. Never reuse a character.
    states=[(0,(0,)*len(lines))]
    seen=set()
    while states and len(seen)<1500:
        pos,ids=states.pop()
        if pos==len(s):return True
        if (pos,ids)in seen:continue
        seen.add((pos,ids))
        for i,items in enumerate(lines):
            j=ids[i]
            if j<len(items) and s.startswith(items[j],pos):
                states.append((pos+len(items[j]),ids[:i]+(j+1,)+ids[i+1:]))
    return False

def eligible(p):
    return p.get('text','').strip() and p.get('page_geometry') and not any(p.get(k) for k in
            ('incomplete_extraction','unresolved_columns','ambiguous_panel','article','column',
             'ocr','unreadable_page','extraction_warnings','layout_role','table_context'))
def single_band(p):
    cells=p.get('layout_cells',[])
    if not 2<=len(cells)<=6 or not eligible(p):return
    if any(not c.get('text','').strip()or not c.get('bbox') or len(c['bbox'])!=4 for c in cells):return
    b=[c['bbox']for c in cells]
    w=p['page_geometry'].get('width')or 0;h=p['page_geometry'].get('height')or 0
    if w<=0 or h<=0:return
    if any(not all(isinstance(x,(int,float)) and math.isfinite(x)for x in a) or
        not 0<=a[0]<a[2]<=w or not 0<=a[1]<a[3]<=h for a in b):return
    if max(v[1]for v in b)-min(v[1]for v in b)>1:return
    if any(abs(a[2]-z[0])>1 for a,z in zip(b,b[1:])):return
    if sum(len(tight(c['text']))>40 for c in cells)!=1:return
    if any(len(tight(c['text']))>1100 for c in cells):return
    if len({tight(c['text'])for c in cells})!=len(cells):return
    if not any(re.search('제출|서류|대상|신청|확인|제한|면제|조건|유의|작성|구비|해당|수수료|자격|준비물|변경|기간|비용|기준|접수|지원',tight(c['text'])) for c in cells if len(tight(c['text']))<=40):return
    return cells
def find(passages):
    keys=list(passages)
    owners={};covered=set()
    for j,ref in enumerate(keys):
        p=passages[ref];cells=single_band(p)
        if not cells:continue
        matches=[]
        for lo in range(max(0,j-2),j+1):
            for hi in range(j+1,min(len(keys)+1,lo+4)):
                refs=keys[lo:hi]
                if any(k in covered or k!=ref and passages[k].get('layout_cells')for k in refs):continue
                parts=[passages[k]for k in refs]
                if any(q['page']!=p['page'] or not eligible(q) for q in parts):continue
                if same(parts,cells):matches.append(refs)
        if len(matches)!=1:continue
        refs=matches[0]
        if all(tight(c['text'])in tight(p['text'])for c in cells):continue
        owners[ref]=refs;covered.update(refs)
    return owners,covered
