"""Keep exact site-specific charges separate from prose about the scheme.

A directory can follow explanatory paragraphs. A merged column caption
describes *what to check*, not *the answer* for all locations. Require
the same characters inside every physical box from both PDF engines,
an intact introduction, identical repeated headers, a consecutive index,
no footers or omitted rows, and an explicit unit. If any check fails,
leave the full document on the ordinary reading path.
"""
from collections import Counter,defaultdict
import re,subprocess
from tariff_grid import tight,clean,ordered
from fee_panels import get_tokens,safe_box

_NUMBER=re.compile(r'^(?:연번|번호|순번|No[.]?|NO[.]?)$')
_SITE=re.compile(r'^([가-힣A-Za-z]{1,15}(?:장|시설|시설물|센터|건물|공간|기관|지점|지소|공원|사업소|회관|지|소|관|점|소재지|업소|학교|체육관|공영|단지|구간|코스|노선|품목|지역|시설구분|대상)?)(?:이름|명)$')
_ADDRESS=re.compile(r'^(?:(?:도로명|지번|소재지)?주소(?:지)?|위치|소재지)(?:\(.{1,16}\))?$')
_FEE=re.compile('요금|사용료|비용|이용료|가격|대관료|금액|정기권|입장료|회당|일최대|분마다|시간마다|일권|단가|원/|임대료')
_RATE=re.compile(r'^\d(?:[\d,]*\d)?(?:원)?$')
_SETUP=re.compile(r'(?:단위[:：]?원(?:[)）]|$)|[（(]원[)）])')
def roles(header):
    cols=[tight(c.split(' / ')[-1]) for c in header]
    names=[i for i,c in enumerate(cols) if _SITE.fullmatch(c) and not re.search('성명|담당|부서|연락처|전화|사무|대표|신청인|개인|직원|공무원|상호명|별명|설명',c)]
    addrs=[i for i,c in enumerate(cols)if _ADDRESS.fullmatch(c)]
    cash=[i for i,c in enumerate(cols) if _FEE.search(c)]
    if not 5<=len(cols)<=18 or not _NUMBER.fullmatch(cols[0]) or len(names)!=1 or len(addrs)!=1 or not cash:return
    if any(re.search(r'성명|전화|휴대|등록번호|계좌|문의처|연락처|생년월일|수신인|납세|신청인|주소록|주민번호',s)for s in cols):return
    if len(set(map(tight,header)))!=len(cols) or len({0,names[0],addrs[0],*cash})!=3+len(cash):return
    return dict(name=names[0],address=addrs[0],prices=cash)
def probe(page,tables):
    if len(tables)!=1:return
    t=tables[0]
    if not 3<=len(t.rows)<=160 or not 5<=len(t.rows[0].cells)<=18 or not 12<=len(t.cells)<=1350:return
    if not safe_box(t.bbox,page.width,page.height)or t.bbox[1]<=0:return
    # Only attempt a second full reading on pages with rate headings.
    raw=t.extract()
    if not _FEE.search(tight(''.join(s or '' for r in raw[:3]for s in r))):return
    cells={z:(txt or '')for r,vals in zip(t.rows,raw)for z,txt in zip(r.cells,vals)if z}
    if len(cells)!=len(t.cells):return
    from pdf_tables import merged_grid
    grid=merged_grid(page,t,cells,limit=18)
    if not grid or not (spec:=roles(grid['columns'])):return
    y0=max(z[3]for z in cells if abs(z[1]-t.bbox[1])<.1)
    body={tuple(r) for rects in grid['cell_boxes']for r in rects}
    if body!={z for z in cells if z[1]>=y0-.1}:return
    for line,rects in zip(grid['rows'],grid['cell_boxes']):
        if not re.fullmatch('[0-9]{1,5}',tight(line[0])):return
        if any(not 2<=len(tight(line[i]))<=88 for i in (spec['name'],spec['address'])):return
        if not any(re.search('[0-9]|무료|별도',line[j]) for j in spec['prices']):return
        if any(len(s)>154 or '\ufffd'in s or '[표시 없음]'in s for s in line):return
        if len({tuple(z)for z in rects})!=len(rects):
            # A collapsed price/remarks area is one value, not many.
            for j,z in enumerate(rects):
                if rects.count(z)>1 and j not in spec['prices']:return
    prefix=page.crop((0,0,page.width,t.bbox[1])).extract_text() or ''
    if Counter(tight(prefix+''.join(cells.values())))!=Counter(tight(''.join(c['text']for c in page.chars))):return
    return dict(grid,spec=spec,prefix=prefix,physical=[dict(box=list(a),text=b)for a,b in cells.items()])

def prove(sheet,tokens,source,width,height):
    rects=sheet['physical'];boxes=[q['box']for q in rects]
    if not tokens or len(rects)*len(tokens)>2400000 or any(not safe_box(z,width,height)for z in boxes):return
    if Counter(tight(sheet['prefix']+''.join(q['text']for q in rects)))!=Counter(tight(source)):return
    top=sheet['bbox'][1];prefix=[];entries=defaultdict(list)
    for w in tokens:
        a,b,c,d,s=w;x=(a+c)/2;y=(b+d)/2
        if y<top:
            if d>top+1.1:return
            prefix.append(w);continue
        positions=[i for i,(l,u,r,v)in enumerate(boxes)if l<=x<r and u<=y<v]
        if len(positions)!=1:return
        i=positions[0];l,u,r,v=boxes[i]
        if a<l-1.5 or c>r+1.5 or b<u-2.5 or d>v+2.5:return
        entries[i].append(w)
    if ordered(prefix)!=tight(sheet['prefix']):return
    if any(ordered(entries[i])!=tight(q['text'])for i,q in enumerate(rects)):return
    return True

def verify(path,pages,records,ocr):
    if ocr or not 1<=len(pages)<=12:return
    recs=[u for u in records if u.get('kind')=='layout_lines']
    if any(not r.get('dir_probe')or r.get('strike_pairs')or r.get('column_plan')for r in recs):return
    if sorted(r['page']for r in recs)!=list(range(1,len(pages)+1)):return
    try:
        token=get_tokens(path)
        series=[];pos=1
        for rec in sorted(recs,key=lambda q:q['page']):
            n=rec['page'];s=rec['dir_probe']
            if n==1:
                if not 40<=len(tight(s['prefix']))<=3000 or not _SETUP.search(tight(s['prefix'])):return
                if not _FEE.search(tight(s['prefix'])):return
            elif s['prefix'].strip()or s['columns']!=series[0]['columns']:return
            if not prove(s,token[n],pages[n-1],rec['width'],rec['height']):return
            for row,boxes in zip(s['rows'],s['cell_boxes']):
                if int(tight(row[0]))!=pos:return
                pos+=1
            series.append({k:v for k,v in s.items()if k!='physical'})
        if 4<=pos-1<=420:return series
    except (OSError,ValueError,TypeError,ArithmeticError,KeyError,IndexError,subprocess.SubprocessError):
        return

def link(passages,series):
    """Bind only a completely separable narrative prefix with no orphaned text."""
    if not passages or not series:return
    intro=tight(series[0]['prefix'])
    if not intro or set(p['page']for p in passages.values())!=set(range(1,len(series)+1)):return
    before=[];text=''
    for key,p in passages.items():
        if p['page']!=1:continue
        s=tight(p['text'])
        if not intro.startswith(text+s):break
        if p.get('table_context')or p.get('source_quality')or p.get('unresolved_columns'):return
        text+=s;before.append(key)
    if not before or not re.fullmatch(r'(?:[（(]?단위[:：]?원[)）]?)?',intro[len(text):]):return
    first=passages[before[0]]
    first['dir_source']=dict(pages=series,intro=before)
    return True

def separate(passages):
    if not passages:return passages,None
    bound=next(iter(passages.values())).get('dir_source')
    if not bound:return passages,None
    prefix={k:{a:b for a,b in passages[k].items()if a!='dir_source'}for k in bound['intro']}
    annex={}
    for n,grid in enumerate(bound['pages'],1):
        geom=next((p.get('page_geometry') for p in passages.values()if p['page']==n),None)
        if not geom:return passages,None
        ref='p'+str(n)+'.rates'
        # Store the original rows, count unique physical cells only once in display.
        annex[ref]=dict(page=n,page_geometry=geom,printed_directory=grid,
          text='\n'.join('   '.join(line)for line in [grid['columns']]+grid['rows']))
    return prefix,annex

def attach(result,annex):
    if not annex:return
    result['passages'].update(annex)
    order=list(annex)
    result['rate_directory']=dict(refs=order,rows=sum(len(p['printed_directory']['rows'])for p in annex.values()),
        currency='원',proof='two_readers_cell_match')
