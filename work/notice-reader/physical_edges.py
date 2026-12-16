"""Restore physically delimited open tables before the header is interpreted.

Some exports draw outer borders as dots, or use separate coloured rectangles
for the labels. A full rectangle starting at the first data record is not
proof that it is the header. Likewise a missing exterior border is not
permission to cut a single, tall cell at every interior row.
"""
import re
from statistics import median
from horizontal_span import continuous

def text(page,box):
    return (page.crop(box).extract_text() or '').strip()

def join(page,table,cells,mark):
    from pdfplumber.table import Table
    new=Table(page,list(dict.fromkeys(table.cells+cells)))
    for k,v in vars(table).items():
        if k not in ('page','rows','cells','bbox','columns'):setattr(new,k,v)
    setattr(new,mark,True)
    return new

def coverage(edges,x0,x1,y):
    # Segments may be drawn separately for adjoining cells.
    spans=[(max(x0,e['x0']),min(x1,e['x1'])) for e in edges if e['orientation']=='h'
           and abs(e['top']-y)<1.14 and e['x0']<x1 and e['x1']>x0]
    if continuous(spans,x0,x1):return 2
    if any(b-a>1 for a,b in spans) or sum(max(0,b-a) for a,b in spans)>1.8:return 1
    return 0

def full_stem(edges,x,y,b):
    return continuous([(e['top'],e['bottom']) for e in edges if e['orientation']=='v'
         and abs(e['x0']-x)<1 and e['bottom']>y and e['top']<b],y,b)

def inscription(page,c,header=False):
    x,y,r,b=c
    if x<0 or y<0 or r>page.width or b>page.height:return False
    v=page.crop(c)
    a=[t for t in v.chars if t['text'].strip()]
    if not a or len(a)>(28 if header else 164):return False
    if any(not t.get('upright',True) or t['x0']<x+.15 or t['x1']>r-.15 or
           t['top']<y+.04 or t['bottom']>b-.04 for t in a):return False
    if header:
        s=''.join(text(page,c).split())
        if not re.search('[가-힣A-Za-z]',s) or re.search(r'\d{2}|[.?!。]$|[□▢]',s):return False
        left=min(q['x0']for q in a)-x;right=r-max(q['x1']for q in a)
        if abs(left-right)>max(5,(r-x)*.23):return False
    return True

def restore_header(page,t,edges):
    """All interior stems must extend from exactly the same edge above
    the current grid. One compact label per column and no clipped letters.
    """
    rs=t.rows
    if not 2<=len(rs)<=120:return
    first=rs[0].cells
    if not 3<=len(first)<=12 or not all(first):return
    x,y,r,b=t.bbox
    if not all(abs(c[1]-y)<.3 and abs(c[3]-first[0][3])<.3 for c in first):return
    if any(not all(row.cells) for row in rs[1:]):return
    old=[]
    for c in first:
        val=''.join(text(page,c).split())
        if not val:return
        old.append(val)
    # Multi-tier labels composed of years must not become body records.
    def value(v):return bool(re.search(r'\d(?:[,.:/-]\d|\d*(?:원|분|시|%|명|건|회|개월|일|번|배))',v))
    typed=[j for j,z in enumerate(old)if value(z)]
    if len(typed)<2 or sum(value(''.join(text(page,rs[1].cells[j]).split()))for j in typed)<2:return
    ends=[]
    for col in first[1:]:
        tops=[e['top'] for e in edges if e['orientation']=='v' and abs(e['x0']-col[0])<.9 and
              y-55<e['top']<=y-5 and e['bottom']>=y-.7]
        if not tops:return
        ends.append(min(tops))
    if max(ends)-min(ends)>1.05:return
    h=median(ends)
    if h<0 or not .43<=(y-h)/(first[0][3]-y)<=2.4:return
    if coverage(edges,x,r,y)!=2:return
    if any(e['orientation']=='h' and h+1.2<e['top']<y-1.2
           and min(r,e['x1'])-max(x,e['x0'])>4 for e in edges):return
    caps=[(a,h,c,y)for a,_t,c,_b in first]
    if not all(inscription(page,c,True)for c in caps):return
    if len({''.join(text(page,c).split())for c in caps})!=len(caps):return
    new=join(page,t,caps,'outside_label_band')
    if len(new.rows)==len(rs)+1:return new

def restore_sides(page,t,edges):
    """Fill absent side geometry only with two printed end rules and a
    continuous vertical divider. A shared field must cross a real row cut.
    """
    rs=t.rows
    if not 3<=len(rs)<=100:return
    cs=rs[0].cells
    if not 3<=len(cs)<=12 or not all(cs):return
    if any(abs(c[3]-cs[0][3])>.6 or abs(c[1]-cs[0][1])>.6 for c in cs):return
    open_sides=[i for i in (0,len(cs)-1)if all(row.cells[i] is None for row in rs[1:])]
    if not open_sides or any(None in row.cells[1:-1]for row in rs[1:]):return
    if not all(text(page,c)for c in cs):return
    cuts=[row.cells[1][1]for row in rs[1:]]+[t.bbox[3]]
    if min(b-a for a,b in zip(cuts,cuts[1:]))<5:return
    made=[];has_joint=False
    for i in open_sides:
        l,_,r,_=cs[i];inner=r if i==0 else l
        if not full_stem(edges,inner,cuts[0],cuts[-1]):return
        levels=[coverage(edges,l,r,y)for y in cuts]
        if 1 in levels or levels[0]!=2 or levels[-1]!=2:return
        boundaries=[j for j,m in enumerate(levels)if m==2]
        for a,b in zip(boundaries,boundaries[1:]):
            box=(l,cuts[a],r,cuts[b])
            if not inscription(page,box):return
            if b-a>1:
                # A single missing divider isn't enough. The print must
                # also reach through at least one of the inter-row cuts.
                patch=page.crop(box)
                glyphs=[q for q in patch.chars if q['text'].strip()]
                if not any(q['top']+.75<cut<q['bottom']-.75 for q in glyphs for cut in cuts[a+1:b]):return
                if abs((min(q['top']for q in glyphs)+max(q['bottom']for q in glyphs)-box[1]-box[3])/2)>(box[3]-box[1])*.19:return
                has_joint=True
            made.append(box)
    if not has_joint:return
    new=join(page,t,made,'shared_open_column')
    if len(new.rows)!=len(rs):return
    import pdf_tables
    proof=pdf_tables.merged_grid(page,new)
    if proof and len(proof['rows'])==len(rs)-1 and all(r[0].strip()for r in proof['rows']):return new

def repair(page,tables):
    out=[]
    if not hasattr(page,'edges'):return tables
    for t in tables:
        try:
            new=restore_sides(page,t,page.edges) or restore_header(page,t,page.edges)
            if new and new.bbox[1]<t.bbox[1] and any(o is not t and
               o.bbox[1]<t.bbox[1]-.4 and o.bbox[3]>new.bbox[1]+.4 and
               min(o.bbox[2],t.bbox[2])-max(o.bbox[0],t.bbox[0])>2 for o in tables):
                new=None
            out.append(new or t)
        except (ArithmeticError,ValueError,TypeError,KeyError,IndexError,AttributeError):
            out.append(t)
    return out
