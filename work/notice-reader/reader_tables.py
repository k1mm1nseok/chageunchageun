"""Lossless display alternatives for long, fully cited parallel lists.

All displayed cells must be present in the cited quotes, in visual order.
A failed proof leaves the approved prose intact. Not an extraction route.
"""
import re

def squeezed(s):
    return re.sub(r'\s+','',s)

def envelope(text,start,finish,columns,rows,kind):
    before=text[:start].strip()
    if not before or not before.endswith(('.','!','?')):return None
    return dict(kind=kind,columns=columns,rows=rows,before=before,
                passage=text[start:finish],after=text[finish:].strip())

def addresses(text,spans):
    """Split an address enumeration only after every posted place maps to the full printed row."""
    for g in re.finditer(r'(?<!\S)(?:각\s*)?(?:기관별\s*|지점별\s*)?주소[는가]\s+([^.!?\n]+?)\s*(?:예요|이에요|입니다)\.(?=\s|$)',text):
        parts=re.split(', +',g[1])
        if not (3<=len(parts)<=60):continue
        for s in spans:
            lines=s['quote'].splitlines()
            for pos,line in enumerate(lines):
                if not re.search(r'주\s*소\s*$',line):continue
                rows=[]
                for j,raw in enumerate(lines[pos+1:pos+1+len(parts)]):
                    pair=re.split(r'\s{2,}',raw.strip())
                    if len(pair)!=2:break
                    label,addr=pair
                    if not 1<len(label)<=50 or not 5<len(addr)<110 or not re.search(r'\d',addr):break
                    p=squeezed(parts[j])
                    if not p.endswith(squeezed(addr)):break
                    name=p[:-len(squeezed(addr))]
                    name_full=squeezed(label)
                    if not name_full.startswith(name) or len(name)<2:break
                    rest=name_full[len(name):]
                    if rest and (not any(squeezed(part)==name for part in label.split(' ')) or rest not in squeezed(text[:g.start()])):break
                    rows.append(dict(id=s['id'],cells=[label,addr]))
                if len(rows)==len(parts) and len(set(r['cells'][0] for r in rows))==len(rows):
                    out=envelope(text,*g.span(),['받는 곳' if re.search('배부처|수령처',squeezed(line)) else '장소','주소'],rows,'addresses')
                    if out:return out

def key(s):
    return re.sub(r'(?:\s+및\s+|[·ㆍ])','·',s).replace(' ','')

def amounts(text,spans,units):
    """A quoted matrix and an exact series of subject+value rows must agree, including column order."""
    grid=[]
    for sp in spans:
        row=units.get(sp['id'],{}).get('table_cells')
        if not isinstance(row,dict):continue
        headers=row.get('columns') or []
        cells=row.get('cells') or []
        if not 3<=len(headers)==len(cells)<=5 or not all(isinstance(z,str) and 0<len(z)<44 for z in headers+cells):continue
        if len(set(map(key,headers)))<len(headers):continue
        if not all(re.fullmatch(r'[\d,]+(?:\.\d+)?\s*(?:천|만|억)?\s*원',x)for x in cells[1:]):continue
        quote=key(sp['quote'])
        if not all(key(c)+':'+key(z) in quote for c,z in zip(headers,cells)):continue
        if not grid or grid[-1][0]!=headers or grid[-1][1][-1]['id']==sp['id']:grid.append((headers,[]))
        grid[-1][1].append(dict(id=sp['id'],cells=cells))
    for columns,rows in grid:
        if not (2<=len(rows)<=18) or len(set(key(r['cells'][0]) for r in rows))!=len(rows):continue
        # Only separators and a repeated, identical dimension may be contracted.
        chunks=[];first=re.match(r'^([가-힣]{2,10})\s+(?=\d)',rows[0]['cells'][0])
        for i,r in enumerate(rows):
            label,*values=r['cells'];k=key(label)
            if i>0 and first and label.startswith(first[1]+' '):
                k='(?:'+re.escape(first[1])+')?'+re.escape(k[len(first[1]):])
            else:k=re.escape(k)
            named=','.join(re.escape(key(h))+re.escape(key(v)) for h,v in zip(columns[1:],values))
            if i:named='(?:'+named+'|각각'+','.join(map(lambda x:re.escape(key(x)),values))+')'
            chunks.append(k+'(?:은|는|의경우|라면|이면)'+named)
        pattern=r'(?:이에요\.|예요\.|이고,|이며,|입니다\.)'.join(chunks)+r'(?:이에요|예요|입니다)\.'
        for begin in re.finditer(r'(?<!\S)(?=\S)',text):
            if text[begin.start()]!=rows[0]['cells'][0][0]:continue
            m=re.match(pattern,key(text[begin.start():]))
            if not m:continue
            for end in re.finditer(r'\.(?=\s|$)',text[begin.start():]):
                if key(text[begin.start():begin.start()+end.end()])==m[0]:
                    out=envelope(text,begin.start(),begin.start()+end.end(),columns,rows,'amounts')
                    if out:return out

def attach(lines,units):
    for item in lines:
        item.pop('display_table',None)
        text=item.get('text','');spans=item.get('spans',[])
        if item.get('calendar_rows') or len(text)<52 or not spans:continue
        out=addresses(text,spans) if '주소' in text else None
        if not out and '원' in text:out=amounts(text,spans,units)
        if out:item['display_table']=out
