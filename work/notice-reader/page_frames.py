"""Link enclosing frames to the paragraphs they reproduce.

A page border can look like a table cell to a PDF reader. If it is
a complete ordered copy of adjacent, separately addressable paragraphs,
keep its original cell and the mapping. Giving the same prose another
standalone claim number would mix unrelated limits and exceptions.
"""
import math,re
from collections import defaultdict,Counter
def tight(t):return re.sub(r'\s+','',t)
_BAD=('unreadable_page','unresolved_columns','incomplete_extraction','extraction_warnings','ambiguous_panel','ocr','ocr_lines','diagram_context','source_quality','parent_id','strike_pairs')
def ok(v):return not any(v.get(k)for k in _BAD)
def box(p,b):
    g=p.get('page_geometry')or{}
    if not g.get('width')or not g.get('height')or g.get('coordinate_system')!='original_pdf_points_top_left':return False
    return (len(b)==4 and all(type(x) in (float,int)and math.isfinite(x)for x in b)
       and 0<=b[0]<b[2]<=g['width']and 0<=b[1]<b[3]<=g['height'])
def corrected(v):
    """Reunite only a trailing number displaced inside the last TWO lines.
    Do not sort digits, lift a number over a list or infer an age unit.
    """
    raw=v['text'];physical=v.get('coordinate_reading_lines')or[]
    if not (v.get('kind')=='text'and ok(v)and len(physical)==1 and not v.get('column')):return raw
    alt=physical[0];parts=raw.rstrip().splitlines(keepends=True)
    if len(parts)<3 or '\n'in alt or len(alt)>165:return raw
    if not re.fullmatch(r'[1-9]\d{0,4}',parts[-1].strip()):return raw
    loose=parts[-1].strip();stem=parts[-2];before=tight(stem);after=tight(alt)
    if not re.search('[가-힣]{2}',before)or re.search(r'법제|장|지번|주소|전화|목록|별표|주석|제외|연락|예외|[;:/<>=≤≥]',after):return raw
    if re.findall(r'\d+',after)!=re.findall(r'\d+',stem+parts[-1]):return raw
    bound=list(re.finditer(r'(?<!\d)(\d{1,5})[∼~～–](\d{1,5})(?=세|개|일|시|명|년|개월|인|월|주|시간|분|만?원|회|학년|개소|팀|[%])',after))
    if len(bound)!=1:return raw
    m=bound[0]
    if m[2]!=loose or int(m[1])>int(loose) or after[:m.start(2)]+after[m.end(2):]!=before:return raw
    if Counter(after)!=Counter(tight(stem+parts[-1])):return raw
    return ''.join(parts[:-2])+alt

def stripped(value):
    return re.sub(r'[「」·]','',value)
def equivalent(cell,parts):
    src=tight(cell);raw=''.join(tight(s)for k,s in parts)
    if not src or len(src)<64:return
    if raw.count(src)==1:
        i=raw.index(src);j=i+len(src)
    else:
        stable=stripped(raw);search=stripped(src)
        if len(search)<110 or stable.count(search)!=1:return
        pos=stable.index(search)
        valid=[i for i,c in enumerate(raw)if c not in '「」·']
        i,j=valid[pos],valid[pos+len(search)-1]+1
        if Counter(raw[i:j])!=Counter(src):return
        if len(src)-len(search)>14:return
    acc=0;active=[];slices=[]
    for k,v in parts:
        z=tight(v);end=acc+len(z)
        if acc<j and end>i:
            begin=max(0,i-acc);stop=min(len(z),j-acc)
            if not z or not(0<=begin<stop<=len(z)):return
            fragment=z[begin:stop]
            slices.append(fragment)
            if len(fragment)>=5:active.append([k,begin,stop])
            elif active:active.append([k,begin,stop])
        acc=end
    if len(active)<2 or ''.join(slices)!=raw[i:j]or len(active)!=len(slices):return
    if src!=raw[i:j]:
        offset=0
        for pair,sub in zip(active,slices):
            duplicate=src[offset:offset+len(sub)]
            offset+=len(sub)
            if duplicate==sub:continue
            if not (Counter(sub)==Counter(duplicate) and stripped(sub)==stripped(duplicate)):return
            rawlines=next(v for k,v in parts if k==pair[0]).splitlines()
            moving=''.join(c for c in sub if c in '「」·')
            if not moving or not any(tight(t)==moving for t in rawlines):return
            # Quotation marks and list separators cannot license a change
            # to a number, a sign or a comparison.
            if re.search(r'\d[·「」]\d|[·「」]{2,}',duplicate):return
    if ''.join(tight(next(v for t,v in parts if t==k))[a:b]for k,a,b in active)!=raw[i:j]:return
    return active
def detect(units,passages):
    pages=defaultdict(list);frames=[]
    for k,u in units.items():
        if u.get('kind')=='layout_cell'and u.get('header_relationships_inferred')is False:
            if len(tight(u['text']))>=64:frames.append(k)
        elif not u.get('parent_id'):
            pages[u['page']].append((k,u))
    if not frames:return []
    keep=[]
    for k in frames:
        x=units[k];p=passages.get(x['source'],{});b=x.get('bbox',[])
        if (not ok(x)or not ok(p)or not box(p,b)or not 64<=len(tight(x['text']))<=4600 or
            p.get('table_context')or x.get('column')or p.get('column')):continue
        if not any(c.get('bbox')==b and tight(c['text'])==tight(x['text'])for c in p.get('layout_cells',[])):continue
        pp=pages[x['page']]
        if len(pp)<2 or len(pp)>370:continue
        seq=[(n,corrected(v))for n,v in pp]
        active=equivalent(x['text'],seq)
        if not active:continue
        ids=[n for n,a,t in active]
        if len(ids)<2 or x['source']not in [units[n]['source']for n in ids]:continue
        owners=set();whole=True
        for n in ids:
            v=units[n];q=passages.get(v['source'],{})
            if not (ok(v)and ok(q)and v.get('kind')in ('text','section_heading')and q.get('page')==x['page'] and
                    tight(v['text']) in tight(q['text']) and not v.get('column')and not q.get('table_context')):
                whole=False;break
            if v.get('article'):owners.add(v['article'])
            if v.get('section_owner'):owners.add(v['section_owner'])
        if not whole or len(owners)>1:continue
        # Keep all original words connected to the same page. If a target
        # had its own tree, do not sever a dependent.
        if any(v.get('parent_id')==k for v in units.values()):continue
        if any(corrected(units[n])!=units[n]['text']and not all(tight(z)in tight(x['text'])and
             z in passages[units[n]['source']].get('coordinate_reading_lines',[])for z in units[n]['coordinate_reading_lines'])for n in ids):continue
        keep.append(dict(cell=k,page=x['page'],box=b,links=active,ref=x['source']))
    return keep
def collect(units,passages):
    try:links=detect(units,passages)
    except (ValueError,IndexError,ArithmeticError,KeyError,TypeError,AttributeError):return units
    if not links:return units
    grouped=defaultdict(list)
    for data in links:grouped[data['ref']].append(data)
    for k,m in grouped.items():passages[k]['verified_frame_links']=m
    remove={d['cell']for d in links}
    recovery={n for row in links for n,a,b in row['links'] if corrected(units[n])!=units[n]['text']}
    return {k:(dict(u,proved_range_in_frame=True) if k in recovery else u)
            for k,u in units.items() if k not in remove}
