"""Handle repeated side labels in ruled forms without manufacturing a header.

A filled or blank row is not a statement of eligibility. Retain the literal
text, the full first-column box and all field coordinates. Keep a running-text
copy when the printed transcription cannot be proven identical.
"""
import re
from collections import Counter
def slim(s):return ''.join(s.split())
def form_blocks(table,text):
    bounds=table.bbox
    l,y,r,b=bounds
    if len(table.rows)<4 or len(text)>220 or r-l<90:return
    side=sorted((c for c in text if abs(c[0]-l)<.6),key=lambda c:c[1])
    if not 2<=len(side)<=20 or abs(side[-1][3]-b)>.5 or abs(side[0][1]-y)>.5:return
    # Uniform side cells with at least two different field rows each.
    if not all(1<(c[2]-l)<(r-l)*.43 and abs(c[2]-side[0][2])<.75 for c in side):return
    if any(abs(c[3]-z[1])>.4 for c,z in zip(side,side[1:])):return
    captions=[slim(text[c])for c in side]
    if len(set(captions))!=len(side) or any(not v or len(v)>48 for v in captions):return
    compact=slim(''.join(text.values()))
    # Large merged groups also occur in reference lists. Do not recast them
    # as forms without multiple field labels or a counted box and fields.
    labels=re.findall('주소|성명|생년월일|전화번호|연락처|입주일자|계약일자|사업자번호|사업자등록번호|날짜|법인등록번호|용도|신청일|거주지|주민등록번호|소속|서명|연락가능|전자우편|이메일|등록일|카드번호|계좌번호|담당자',compact)
    nums=all(re.match('^[①-⑳]',x) for x in captions)
    if not (len(set(labels))>=3 or (nums and len(set(labels))>=2 and re.search('□|▢|☐|\\[\\]',compact))):return
    rows=[];boxes=[];rects=[];seen=set(side)
    for s in side:
        z=sorted((c for c in text if c[0]>=s[2]-.5 and c[1]>=s[1]-.3 and c[3]<=s[3]+.3),key=lambda c:(c[1],c[0]))
        if len({c[1] for c in z})<2 or any(c in seen for c in z):return
        if any(len(text[c])>150 for c in z):return
        values=[text[c].strip()for c in z if text[c].strip()]
        if not values or len(''.join(values))>360:return
        seen.update(z)
        rows.append([text[s],'\n'.join(values)])
        boxes.append([list(s),[s[2],s[1],r,s[3]]])
        rects.append([dict(bbox=list(c),text=text[c]) for c in z])
    if set(text)!=seen:return
    return dict(columns=['왼쪽 항목','이 항목의 칸'],rows=rows,cell_boxes=boxes,
                field_rectangles=rects,bbox=list(bounds),method='vertical_form_areas',
                header_relationships_inferred=False)

def area_span(table,lines):
    if not table.get('field_rectangles') or not table.get('physical_text') or table['method']!='vertical_form_areas':return
    printed=[slim(x) for x in table['physical_text']if x.strip()]
    chars=Counter(''.join(printed))
    body=Counter(slim(''.join(v for row in table['rows'] for v in row)))
    if chars!=body:return
    marks=[slim(part) for x in table['physical_text'] for part in x.splitlines() if part.strip()]
    flat=[slim(x)for x in lines]
    out=[]
    for i,item in enumerate(flat):
        if not item or Counter(item)-chars:continue
        t=''
        for j in range(i,len(flat)):
            t+=flat[j]
            if len(t)>sum(chars.values()):break
            if len(t)==sum(chars.values()):
                if Counter(t)==chars and all(v in t for v in marks):out.append((i,j+1))
                break
    return out[0] if len(out)==1 else None

# A key can appear in more than one position on a form. Only link a box
# name to a full, separately printed physical side heading. No fuzzy names.
def conflicting_numbers(units,keys):
    if not any('□'in units[k]['text']or'☐'in units[k]['text'] for k in keys):return []
    side={}
    for i,k in enumerate(keys,1):
        u=units[k]
        if u.get('unresolved_columns') or u.get('source_quality'):continue
        fields=u.get('table_cells',{})
        if fields.get('columns')!=['왼쪽 항목','이 항목의 칸']:continue
        caption=fields['cells'][0]
        m=re.fullmatch(r'([①-⑳])([가-힣a-zA-Z]{3,18})',slim(caption))
        if m:side.setdefault(m[2],[]).append((i,m[1],u['page'],caption))
    if len(side)<2:return []
    hits=[]
    for j,k in enumerate(keys,1):
        u=units[k]
        if u.get('table_cells') or u.get('source_quality') or u.get('unresolved_columns'):continue
        rows=re.findall(r'[□▢☐]\s*([가-힣a-zA-Z \t]{3,32}?)\s*[(（]\s*([①-⑳])\s*[)）]',u['text'])
        if len(rows)<2 or len(rows)!=len({slim(t) for t,_ in rows}) or len(rows)!=len({n for t,n in rows}):continue
        matched=[(name,num,side[slim(name)][0])for name,num in rows if len(side.get(slim(name),[]))==1 and
                 u['page']<=side[slim(name)][0][2]<=u['page']+1]
        if len(matched)<2:continue
        for name,num,(i,other,pg,cap) in matched:
            if num==other or other not in [p for _,p in rows]:continue
            hits.append(dict(ids=[j,i],name=' '.join(name.split()),choice=num,field=other,field_quote=cap))
    return hits

def number_note(v):
    return (v['name']+'의 번호가 선택하는 곳에는 '+v['choice']+', 작성하는 곳에는 '+v['field']+
        '로 다르게 적혀 있어요. 번호만 보지 말고 항목 이름을 확인하세요.')

def unsafe_choice(claim):
    return re.search(r'(?:항목|지원|칸|신청)?\s*번호(?:를|에|만|대로|로)?\s*(?:보고|따라|확인하|맞춰|선택하|찾아|기준으로)(?!지\s*말|면\s*안|지\s*않)',claim) and not re.search('다르니|헷갈|번호만|이름을|이름으로|항목명을|항목명으로',claim)

def append_conflict(result,units,keys,guide):
    audits=[]
    for e in conflicting_numbers(units,keys):
        a,b=e['ids']
        q=[dict(i=a,q=units[keys[a-1]]['text']),dict(i=b,q=e['field_quote'])]
        line=dict(role='주의할 점',t=number_note(e),support=q)
        ok,errors=guide.inspect(line,keys,units)
        if not ok:continue
        s=slim(e['name'])
        if any(s in slim(x['text']) and '번호'in x['text'] and re.search('이름|항목명',x['text']) and
            {keys[a-1],keys[b-1]}<={p['id'] for p in x['spans']} for x in result['lines']):continue
        result['lines'].insert(min(1,len(result['lines'])),dict(ok,review='number_cross_reference'))
        audits.append(e['ids'])
    if audits:result['ordinal_differences']=audits

def layout_safe_urls(raw,position):
    """Reconnect a physically contiguous www host broken by a font switch.

    No joining across separate baselines or using a guessed web address.
    Check the native text as well as the physical boxes. No path edits.
    """
    if 'www.' not in raw or not position:return raw
    pat=r'(?<![\w.-])(www\.[A-Za-z0-9\-]{2,55})[ \t]{1,3}(\.(?:go|co|or|ac|ne|re|pe|ms|hs|es)\.kr)(?![\w./\-])'
    def repl(m):
        full=m[1]+m[2]
        for bit in position:
            box=bit.get('bbox',[])
            if not box or not bit.get('text'):continue
            l,y,r,b=box
            h=(b-y)
            if h<2:continue
            mates=[v for v in position if v.get('bbox') and v.get('text') and
                abs(sum(v['bbox'][1::2])/2-(b+y)/2)<.22*h and re.fullmatch('[A-Za-z0-9.\\-]+',v['text'])]
            mates.sort(key=lambda x:x['bbox'][0])
            if ''.join(z['text']for z in mates)!=full:continue
            if all(-.6<=q['bbox'][0]-p['bbox'][2] <= min(2,h*.15) for p,q in zip(mates,mates[1:])):
                return full
        return m[0]
    return re.sub(pat,repl,raw)

def printed_fields(table,ri,body,labels):
    """Locate complete inner rows of an existing vertical form. Keep the
    parent and the whole cell run together, including notes on subrows.
    Rows are only addresses for quoting. No value is inferred for a box."""
    if table.get('method')!='vertical_form_areas' or labels!=['왼쪽 항목','이 항목의 칸']:return
    if ri>=len(table.get('field_rectangles',[])):return
    cells=table['field_rectangles'][ri]
    if len(cells)<5:return
    left=min(c['bbox'][0] for c in cells)
    side=[c for c in cells if abs(c['bbox'][0]-left)<.5]
    if not 3<=len(side)<=24:return
    def caption(c):return slim(c['text'])
    if len(set(map(caption,side)))!=len(side):return
    if not all(re.fullmatch('[가-힣A-Za-z()（）0-9/]{2,24}',caption(c))for c in side):return
    if any(re.search('단[, ]|경우|다만|제외|이외|그외|이하|기타의|다음중|중하나|해당자|해당시|불가|필요시',caption(c)) for c in side):return
    if any(abs(c['bbox'][2]-side[0]['bbox'][2])>.5 for c in side):return
    if any(abs(c['bbox'][3]-d['bbox'][1])>.5 for c,d in zip(side,side[1:])):return
    header='왼쪽 항목: '+table['rows'][ri][0]
    seen=[];parts=[header]
    for idx,c in enumerate(side):
        y,b=c['bbox'][1::2]
        within=[k for k in cells if k['bbox'][1]>=y-.3 and k['bbox'][3]<=b+.3]
        if len(within)<2 or within[0]!=c:return
        if any(k['bbox'][0]<c['bbox'][2]-.3 for k in within[1:]):return
        values='\n'.join(k['text'].strip() for k in within if k['text'].strip())
        if re.search(r'(?:표|위|아래|각\s*항목|전체\s*항목|공통)(?:에|의|와|를|은|가|으로|사항|적용)',values):return
        parts.append(('이 항목의 칸: ' if idx==0 else '')+values)
        seen.extend(within)
    if cells!=seen or slim(''.join(parts))!=slim(body):return
    if any(slim(body).count(slim(v))!=1 for v in parts):return
    return parts

# A select control can be required. Its closed-state placeholder "선택"
# does not have the semantics of "(선택 사항)" beside a field title.
_REQUIRED_LEGEND=re.compile(r"[*＊]\s*(?:표(?:시)?(?:가|된|한)?\s*)?(?:항목|부분|칸)?\s*(?:는|은|이|가)?\s*(?:모두\s*)?(?:필수\s*(?:입력|작성|기재|사항|항목)|반드시\s*(?:입력|작성|기재))")
_FIELD_END=re.compile(r'^\s*([가-힣A-Za-z]{2,10}(?:[ /][가-힣A-Za-z]{1,10}){0,2})\s*[*＊]\s*$')
def mandatory_fields(text):
    if not _REQUIRED_LEGEND.search(text):return []
    out=[]
    for line in text.splitlines():
        m=_FIELD_END.fullmatch(line)
        if m and slim(m[1]) not in {'선택','예시','선택입력','선택항목','필수항목'}:
            out.append(m[1])
    return list(dict.fromkeys(out))

def reversed_requirement(proof,sentence):
    if not re.search('선택|생략|않아도|비워|안\\s*해도|적지|필수',sentence):return []
    text=slim(sentence)
    for name in mandatory_fields(proof):
        # Require predicate attachment. A verb asking the user to select
        # one of the values or an optional adjacent field is not a waiver.
        if re.search(re.escape(slim(name))+r'(?:칸)?(?:은|는|도|을|를|의|이|가)?(?:입력|기재|작성)?(?:은|는|도|이|가)?(?:선택(?:사항|입력|항목|이고|이[며에야]|\b|입니다|이에요)|생략(?:해도|할수|가능)|필수(?:가)?아니|비워(?:도|둬도|두어도)|(?:안(?:써|적어|해|넣어)|(?:쓰지|적지|입력하지|작성하지|기재하지)않아)도)',text):
            return [name+' 칸에는 필수라고 밝힌 별표가 있어요. 값을 고르는 선택 버튼을 선택 사항으로 해석하지 마세요.']
    return []

def field_keys(book,units,keys):
    pages={}
    for n,entry in book.raw.items():
        u=units[keys[entry['i']-1]]
        if u.get('source_quality')or u.get('unresolved_columns')or u.get('table_cells'):continue
        pages.setdefault((u.get('page'),u.get('section_owner'),u.get('column')),[]).append(n)
    out=[]
    for ids in pages.values():
        legends=[n for n in ids if _REQUIRED_LEGEND.search(book.labels[n])]
        if len(legends)!=1:continue
        head=legends[0]
        for n in ids:
            if not 0<=n-head<=20:continue
            marks=mandatory_fields(book.labels[head]+'\n'+book.labels[n])
            if marks and len(marks)<=12:out.append(dict(ids=list(dict.fromkeys([head,n])),required=marks))
    if out:book.payload['starred_fields']=out

def aligned_form(page,candidate,open_boxes,kept):
    """Several consecutive printed sections can have separate inside rules.
    Only close the outside when every stacked box agrees, no characters
    change, and the physical side labels cover the complete form portion.
    """
    from collections import Counter
    l,t,r,b=candidate.bbox
    if not 4<=len(candidate.rows)<=60 or not 2<=len(candidate.rows[0].cells)<=12:return
    boxes=sorted((x,y,z,s)for x,y,z,s in open_boxes if abs(l-x)<2 and abs(r-z)<2 and y>=t-2 and s<=b+2)
    boxes.sort(key=lambda a:a[1])
    if len(boxes)<2 or abs(boxes[0][1]-t)>2 or abs(boxes[-1][3]-b)>2:return
    if any(not -1<=second[1]-first[3]<=3 for first,second in zip(boxes,boxes[1:])):return
    prior=[v for v in kept if min(r,v.bbox[2])-max(l,v.bbox[0])>3 and min(b,v.bbox[3])-max(t,v.bbox[1])>3]
    if any(v.bbox[0]<l-2 or v.bbox[2]>r+2 or v.bbox[1]<t-2 or v.bbox[3]>b+2 or
           (abs(v.bbox[0]-l)<2 and abs(v.bbox[2]-r)<2)for v in prior):return
    cells=sorted(set(c for row in candidate.rows for c in row.cells if c))
    if len(cells)>220:return
    side=sorted((c for c in cells if abs(c[0]-l)<.6),key=lambda c:c[1])
    if len(boxes)!=len(side) or any(abs(c[1]-x[1])>2 or abs(c[3]-x[3])>2 for c,x in zip(side,boxes)):return
    # Preserve real ink once, including a signature line in a blank name cell.
    text={c:page.crop(c).extract_text() or '' for c in cells}
    if not form_blocks(candidate,text):return
    painted=Counter(slim(page.crop(candidate.bbox).extract_text() or ''))
    if not painted or painted!=Counter(slim(''.join(text.values()))):return
    return prior
