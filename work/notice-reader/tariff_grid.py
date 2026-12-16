"""An exact, searchable document view for complete, ruled fee schedules.

A short summary of a lookup table cannot preserve the price of every
combination. Build a lookup only if the physical grid, the words located
by a second text engine and the entire original page agree. A blank mark
is not a denial. Neither missing units nor unlisted charges are inferred.
"""
import re,subprocess,math
from collections import Counter,defaultdict
def tight(t):return re.sub(r'[\s\x00\x01]','',t)
def clean(t):return ' '.join(t.split())
def digits(t):return re.findall(r'\d+',t)
def label(t):
    s=clean(t)
    if '\n' in t and all(len(x)==1 for x in t.split()):return tight(t)
    if re.fullmatch(r'[가-힣](?: [가-힣]){1,9}',s):return tight(s)
    return s
def price(z):
    return bool(re.fullmatch(r'(?:0|[1-9]\d{0,2}(?:,\d{3}){1,4}|[1-9]\d{2,11})원?',tight(z)))
CLOCK=r'(?:[01]?\d|2[0-3]):[0-5]\d'
RANGE=re.compile('('+CLOCK+')[~∼～ㅡ–-]('+CLOCK+'|24:00)')
DAYS=re.compile(r'(?:평일|주중|공휴일|휴일|토요일|주말|토|일요일|일|법정공휴일)(?:(?:[·,/ㆍ]|과|및)?(?:일|토요일|일요일|휴일|공휴일|법정공휴일|주말))*(?:[（(]원[）)])?$')
NAME=re.compile(r'(?:시설명|시설구분|시설|대관시설|공간명|장소|공간|이용시설|대상시설|구분|용도|면적|종류|실명|품목|내용)$')
LENGTH=re.compile(r'(?:사용|이용|대관|운영)?(?:기준)?(?:시간대?|시각|구분)$')
MONEY=re.compile(r'(?:대여료|사용료|이용료|대관료|요금|금액|가격|비용|단가)(?:[（(]원[）)])?$')
BANNED=re.compile(r'^\s*[=+@]|https?://|(?:[\d]{2,3}-)?\d{3,4}-\d{4}|휴대전화|주민번호|계좌번호|전화번호|납부기한')
def classify(t):
    head=list(map(tight,t['columns']));data=t['rows'];rects=t['cell_boxes']
    if not 3<=len(head)<=22 or not 3<=len(data)<=125 or len(rects)!=len(data):return
    if len({tight(x) for x in head})<3:return
    for row,boxes in zip(data,rects):
        if not len(row)==len(boxes)==len(head):return
        if any(len(v)>145 or BANNED.search(v)for v in row):return
    import tariff_bands
    if bands:=tariff_bands.classify(head,data,rects,price):return bands
    days=[i for i,h in enumerate(head) if DAYS.fullmatch(h)]
    if (1<=len(days)<=5 and days==list(range(days[0],len(head))) and len({head[i]for i in days})==len(days)
        and all(price(row[j])for row in data for j in days)):
        if not all(NAME.fullmatch(q)or LENGTH.fullmatch(q)for q in head[:days[0]]):return
        times=[j for j in range(days[0])if LENGTH.fullmatch(head[j]) and all(RANGE.fullmatch(tight(v[j]))for v in data)]
        if len(times)!=1 or not any(NAME.fullmatch(q)for q in head[:times[0]]):return
        time=times[0]
        names=[j for j in range(days[0])if j!=time and not (LENGTH.fullmatch(head[j]) and
                 all(tight(v[j])in {'오전','오후','야간','오전반','오후반','저녁','주간','심야','새벽','낮','밤'}for v in data))]
        if not names or not all(v[j].strip()and len(v[j])<80 for v in data for j in names):return
        if any(len(set(tuple(z[j])for j in days))!=len(days)for z in rects):return
        if len({tuple(map(tight,v[:days[0]]))for v in data})!=len(data):return
        for v in data:
            start,end=RANGE.fullmatch(tight(v[time])).groups()
            if int(start.replace(':',''))>=int(end.replace(':','')):return
        return dict(kind='rates',identity=names,when=[j for j in range(days[0])if j not in names],charge=days)
    ids=[i for i,x in enumerate(head)if MONEY.fullmatch(x)]
    base=[i for i,x in enumerate(head)if re.fullmatch('사용단위|단위|이용단위|기준|이용기준|사용기준|산정기준|수량',x)]
    if len(ids)!=1 or len(base)!=1 or ids[0]!=base[0]+1 or base[0] not in (1,2,3):return
    if not all(re.fullmatch('분류|구분|품목|품명|설비명|종류|시설명|장비명|장비|시설|항목|물품명|시설구분|이용시설|세부항목',h)for h in head[:base[0]]):return
    a=ids[0];i=base[0];end=len(head)-int(head[-1]in ('비고','참고','참고사항','특이사항','유의사항','기타'))
    cols=list(range(a+1,end));markers=set()
    if not 2<=len(cols)<=17 or len({head[j]for j in cols})!=len(cols):return
    for v,cc in zip(data,rects):
        if any(not z.strip() for z in v[:a+1]) or not(price(v[a])or tight(v[a])in ('별도','시설별','실비','협의','상담','무료','시간당')):return
        if not re.fullmatch(r'[\d가-힣./()×㎡~∼·]{1,28}',tight(v[i])):return
        if len({tuple(cc[j])for j in cols})==1:
            if not re.search('시설|보유|기준|문의|수량|협의|별도|별|전부|전체|공통',v[cols[0]]):return
            continue
        if len({tuple(cc[j])for j in cols})!=len(cols):return
        if any(tight(v[j])not in ('','●','◎','○','■','✓','✔') for j in cols):return
        markers.update(tight(v[j])for j in cols if v[j].strip())
    if len(markers)!=1 or not any(price(x[a])for x in data):return
    # A variant can be named in the last column. If that is the only
    # discriminator it must be visible with the product, never collapsed.
    keys=[tuple(map(tight,v[:a])) for v in data]
    dup={k for k,n in Counter(keys).items() if n>1}
    variants=[j for j,q in enumerate(keys) if q in dup]
    if dup:
        if end==len(head) or not all(0<len(tight(data[j][end]))<=35 for j in variants):return
        if len({(keys[j],tight(data[j][end])) for j in variants})!=len(variants):return
    return dict(kind='marked',identity=list(range(i)),when=[i],charge=[a],columns=cols,
                note=end if end<len(head) else None,mark=next(iter(markers)),variants=variants)

def sample(page,tables):
    if len(tables)!=1:return
    t=tables[0]
    if not 4<=len(t.rows)<=130 or not 3<=len(t.rows[0].cells)<=22:return
    a,b,c,d=t.bbox
    if not 0<=a<c<=page.width or not 0<b<d<=page.height:return
    if c-a<page.width*.43 or d-b<page.height*.15:return
    text=page.crop((0,0,page.width,b)).extract_text()or''
    import tariff_bands
    ordinary=re.search(r'(?:요금|대관료|사용료|이용료|대여료|비용|가격|사용금액)(?:안내|기준|표|현황|일람표)?(?:[（(](?:단위[:：]?)?원[）)])?$',tight(text))
    if len(text.splitlines())!=1 or not 4<=len(tight(text))<=48 or BANNED.search(text):return
    if not ordinary and not tariff_bands.match_title(text):return
    cc=list(dict.fromkeys(v for row in t.rows for v in row.cells if v))
    if not 9<=len(cc)<=900:return
    source={v:(page.crop(v).extract_text() or '')for v in cc}
    from pdf_tables import merged_grid
    tab=merged_grid(page,t,source,limit=22)
    if not tab or not (spec:=classify(tab)):return
    if spec['kind']=='bands':
        if not tariff_bands.match_title(text):return
    elif not ordinary:return
    first=max(z[3] for z in cc if abs(z[1]-b)<.1)
    # Every data rectangle must be surfaced, including merged notes and
    # free text. Limit numerical offsets to the printed geometry itself.
    actual={tuple(rect)for row in tab['cell_boxes']for rect in row}
    if actual!={z for z in cc if z[1]>=first-.1}:return
    if Counter(tight(text+''.join(source.values())))!=Counter(tight(''.join(ch['text'] for ch in page.chars))):return
    return dict(tab,physical=[dict(bbox=list(z),t=v)for z,v in source.items()],title=clean(text),spec=spec,
                header_bottom=first,header_boxes=[list(z)for z in cc if z[3]<=first+.1])

def ordered(tokens):
    # Obtain the same complete run in physical order independent of PDF stream order.
    lines=[]
    for a,b,c,d,t in sorted(tokens,key=lambda z:((z[1]+z[3])/2,z[0])):
        if not lines or abs(lines[-1][0]-(b+d)/2)>min(2.25,(d-b)*.32):lines.append(((b+d)/2,[]))
        lines[-1][1].append((a,c,t))
    chunks=[]
    for _,line in lines:
        line.sort()
        if any(k[1]-j[0]>1.1 for k,j in zip(line,line[1:])):return None
        chunks.extend(t for a,c,t in line)
    return tight(''.join(chunks))

def proof(sheet,source,tokens):
    # Independently verify every header and cell word by position.
    rects=sheet['physical'];box=sheet['bbox']
    if not tokens or len(tokens)*len(rects)>1800000:return False
    title=[];readings=defaultdict(list)
    for w in tokens:
        a,b,c,d,t=w
        if not all(math.isfinite(x)for x in (a,b,c,d))or a>=c or b>=d:return False
        if d<=box[1]+.8:title.append(w);continue
        x,y=(a+c)/2,(b+d)/2
        hits=[i for i,q in enumerate(rects)for l,up,r,low in [q['bbox']]if l<=x<r and up<=y<low]
        if len(hits)!=1:return False
        z=hits[0];l,up,r,low=rects[z]['bbox']
        if a<l-1.5 or c>r+1.5 or b<up-2.5 or d>low+2.5:return False
        readings[z].append(w)
    if ordered(title)!=tight(sheet['title']):return False
    if not all(ordered(readings[j])==tight(q['t'])for j,q in enumerate(rects)):return False
    band=sheet.get('spec',{})
    if band.get('kind')=='bands':
        import tariff_bands
        if not tariff_bands.single_amounts(sheet,rects,readings):return False
    return counter_match(sheet,source)

def counter_match(sheet,source):
    return Counter(tight(sheet['title']+''.join(z['t']for z in sheet['physical'])))==Counter(tight(source))

def verify(path,pages,records,ocr):
    if ocr or not 1<=len(pages)<=10:return
    layouts=[v for v in records if v.get('kind')=='layout_lines']
    if len(layouts)!=len(pages) or any(v.get('column_plan')or v.get('strike_pairs')or not v.get('fee_probe')for v in layouts):return
    import panel_flow as pf
    try:
        out=subprocess.run(['pdftotext','-tsv',str(path),'-'],capture_output=True,timeout=7,check=True).stdout
        if len(out)>6000000:return
        selectors={};tokens=defaultdict(list)
        for l in out.decode().splitlines():
            if not l.startswith('5\t'):continue
            col=l.split('\t',11)
            x,y,w,h=map(float,col[6:10])
            if col[11].strip():tokens[int(col[1])].append((x,y,x+w,y+h,col[11].strip()))
        for n,w,h,rows in pf.lines_from_tsv(out):
            if n in selectors or not 1<=n<=len(pages):return
            rec=next(q for q in layouts if q['page']==n)
            sheet=rec['fee_probe']
            if abs(w-rec['width'])>1 or abs(h-rec['height'])>1:return
            if not pf.match(rows,pages[n-1])or not proof(sheet,pages[n-1],tokens[n]):return
            selectors[n]=sheet
        if set(selectors)!=set(range(1,len(pages)+1)):return
        return selectors
    except (subprocess.SubprocessError,StopIteration,UnicodeError,KeyError,TypeError,ValueError,OSError,IndexError):return

def intact(t):
    # Reattach only the exact original tuple of rectangle, heading, and
    # text from the initial proof. A swapped price leaves counts unchanged.
    src={tuple(z['bbox']):z['t'] for z in t['physical']}
    if len(src)!=len(t['physical']):return False
    heights=t['header_bottom']
    seen=set()
    if len(t['cell_boxes'])!=len(t['rows']):return False
    xs=sorted({round(x,3) for c in src for x in (c[0],c[2])})
    ys=sorted({round(y,3) for c in src for y in (c[1],c[3]) if y>=heights-.1})
    if len(xs)!=len(t['columns'])+1 or len(ys)!=len(t['rows'])+1:return False
    for j,h in enumerate(t['columns']):
        x=(xs[j]+xs[j+1])*.5
        headers=sorted([z for z in src if z[0]<x<z[2] and z[3]<=heights+.1],key=lambda z:z[1])
        name=' / '.join(dict.fromkeys(clean(src[z])for z in headers if src[z].strip()))
        if tight(h)!=tight(name):return False
        seen.update(headers)
    for j,(row,rects) in enumerate(zip(t['rows'],t['cell_boxes'])):
        if len(rects)!=len(row) or len(row)!=len(t['columns']):return False
        y=(ys[j]+ys[j+1])*.5
        for i,(s,rect)in enumerate(zip(row,rects)):
            if not rect or src.get(tuple(rect))!=s:return False
            x=(xs[i]+xs[i+1])*.5
            if not (rect[0]<x<rect[2] and rect[1]<y<rect[3]):return False
            seen.add(tuple(rect))
    return seen==set(src)

def fold(passages,sheets):
    if not sheets or set(sheets)!={v['page']for v in passages.values()}:return
    if any(q.get(k) for q in passages.values() for k in ('ocr','unreadable_page','unresolved_columns','column','incomplete_extraction','ambiguous_panel','article','photo_review','printed_changes')):return
    if sum(len(x['rows'])for x in sheets.values())>260:return
    full={}
    for n,tab in sorted(sheets.items()):
        ids=[k for k,p in passages.items()if p['page']==n];first=passages[ids[0]]
        original='\n'.join(passages[k]['text'] for k in ids)
        if not counter_match(tab,original) or not tight(original).startswith(tight(tab['title'])):return
        if not first.get('page_geometry'):return
        if any(p.get('layout_cells')for p in (passages[k]for k in ids)):return
        # Keep the only recoverable structural warning in the source audit.
        # This is a full independent parse of that very header, not a
        # waiver for an error reported elsewhere in the document.
        alerts=sum((passages[k].get('extraction_warnings',[])for k in ids),[])
        if any(x!='표의 합쳐진 제목 칸을 정확하게 나누지 못했어요. 원본 표도 확인해 주세요.' for x in alerts):return
        merged=dict(page=n,page_geometry=first['page_geometry'],printed_parts=ids,
              text=original,layout_evidence=[v for k in ids for v in passages[k].get('layout_evidence',[])],
              table_context=[dict(tab,method='merged_cell_rectangles_and_header_paths',page=n,
                         physical_text=[v['t']for v in tab['physical']])],
              verified_tariff=dict(cell_count=len(tab['physical']),verified_by='pdfplumber+poppler_cell_words',
                                   initial_notes=alerts))
        full[ids[0]]=merged
    return full

def build_view(sheet,i):
    spec=sheet['spec'];h=sheet['columns'];v=sheet['rows'][i];cc=sheet['cell_boxes'][i]
    def parts(ids):
        result=[];used=set()
        for k in ids:
            if tuple(cc[k])not in used:
                result.append(label(v[k]))
                used.add(tuple(cc[k]))
        return result
    who=parts(spec['identity'])
    when=parts(spec['when'])
    fees=[[label(h[j]),clean(v[j])]for j in spec['charge']]
    if spec['kind']=='bands':
        return dict(who=who,when=list(map(tight,when)),fees=[[k,tight(v)]for k,v in fees],kind='bands')
    if spec['kind']=='rates':
        return dict(who=who,when=when,fees=fees,kind='rates')
    right=spec['columns'];note='' if spec['note'] is None else clean(v[spec['note']])
    if i in spec['variants']:
        who.append(note);note=''
    where=[];scope=''
    if len({tuple(cc[j])for j in right})==1:scope=clean(v[right[0]])
    else:
        where=[' '.join(label(l)for l in h[j].split(' / '))for j in right if tight(v[j])==spec['mark']]
    return dict(kind='marked',who=who,when=when,fees=fees,mark=spec['mark'],
                locations=where,condition=scope,note=note)
def plain_note(t):
    a=re.fullmatch(r'([가-힣A-Za-z ]{1,19}?)\s*(?:은|는)?\s*(?:이용자|사용자|본인)\s*부담',t)
    if a and not re.search('제외|포함|일부|경우|단,|미만|이상|이하|다만|환불|면제|무료',t):
        phrase=a[1].strip()
        if not phrase.endswith(('비용','비','요금','료')):phrase+=' 비용'
        from ko_particles import particle
        return phrase+particle(phrase,'은')+' 이용하는 사람이 내요.'
    a=re.fullmatch(r'(?:이용자|사용자|본인)\s+([가-힣A-Za-z ]{1,16})\s+지참',t)
    if a and not re.search('제외|포함|경우|선택|필요시|무료',t):
        from ko_particles import particle
        obj=a[1].strip()
        return obj+particle(obj,'을')+' 직접 가져오세요.'
    a=re.fullmatch(r'([가-힣A-Za-z ]{1,18}\s*\d+\s*(?:대|개|세트|벌|장))\s*포함',t)
    if a and not re.search('제외|까지|만|미포함',t):
        from ko_particles import particle
        obj=a[1].strip()
        return obj+particle(obj,'이')+' 포함돼요.'
    return t
def describe(f):
    left=' / '.join(f['who'])
    when=' '.join(f['when'])
    prices=', '.join(a+' '+v for a,v in f['fees'])
    message=left+'   '+when+'   '+prices
    if f['kind']=='marked':
        if f['locations']:message+='\n'+f['mark']+' 표시   '+', '.join(f['locations'])
        if f['condition']:message+='\n'+f['condition']
        if f['note']:message+='\n'+plain_note(f['note'])
    return message
def typed_source(ta,ri):
    """One raw pair per physical field. A shared box is quoted once."""
    values=[];seen=set()
    for j,(label_,v,box)in enumerate(zip(ta['columns'],ta['rows'][ri],ta['cell_boxes'][ri])):
        if tuple(box)in seen:continue
        seen.add(tuple(box))
        if not v.strip():continue
        if ta['spec']['kind']=='bands' and j in ta['spec']['charge']:v=tight(v)
        values.append(label_+' '+v.strip())
    return '\n'.join(values)

def note_for_group(f):
    if f['kind']!='marked' or not f['who']:return ''
    a=re.fullmatch(r'[^*※]{1,35}\s*[*※]\s*([^*※]{2,35})',f['who'][0])
    if not a:return ''
    v=plain_note(a[1])
    if v==a[1]:return ''
    if re.match('조율비[는은]',v) and re.search('악기|피아노|바이올린',f['who'][0]):
        return v.replace('조율비는','악기의 소리를 맞추는 비용은',1)
    return v

def common_hours(table,ref,lookup,units,keys,rm):
    if table['spec']['kind']!='rates':return
    slots=defaultdict(dict);order=[]
    for idx,_ in enumerate(table['rows']):
        k=ref+':t0r'+str(idx);f=lookup[k]['fields']
        expr=[r for r in f['when'] if RANGE.fullmatch(tight(r))]
        if len(expr)!=1:return
        span=expr[0];who=tuple(f['who'])
        if span in slots[who]:return
        slots[who][span]=k
        if span not in order:order.append(span)
    if not 2<=len(order)<=4 or not all(set(a)==set(order)for a in slots.values()):return
    examples=next(iter(slots.values()))
    def clock(v):
        h,m=map(int,v.split(':'))
        if not 0<h<24:return v
        if h==12 and not m:return '낮 12시'
        return ('오전 ' if h<12 else '오후 ')+str(h-12 if h>12 else h)+'시'+(f' {m}분' if m else '')
    def span_text(span):
        m=RANGE.fullmatch(tight(span))
        return clock(m[1])+'부터 '+clock(m[2])+'까지'
    # Each slot points to a real printed value. Only common hours across
    # *every* group can be summarized as the time options of the schedule.
    opts=[span_text(v)for v in order]
    links=[dict(i=keys.index(examples[v])+1,q=v)for v in order]
    text='이용 시간은 '+', '.join(opts)+'로 나뉘어요.'
    line,issues=rm.inspect(dict(t=text,role='언제',support=links),keys,units)
    if line and not issues:return dict(line,review='common_hours')

def compile_tariffs(passages):
    import general_reader as reader, reading_map as rm
    from progressive import row
    if not passages or not all(v.get('verified_tariff')for v in passages.values()):return
    entries={};units={};rows=[];headings=[];intro=[]
    for ref,src in passages.items():
        if len(src.get('table_context',[]))!=1:return
        t=src['table_context'][0]
        if not intact(t) or not counter_match(t,src['text']) or classify(t)!=t['spec']:return
        title=t['title'];n=src['page']
        identifier=ref+':name'
        units[identifier]=dict(text=title,source=ref,page=n,kind='section_heading',verified_fee_title=True)
        headings.append((len(units),title))
        index=ref+':tariff'
        units[index]=dict(text='\n'.join(t['columns']),source=ref,page=n,kind='section_heading')
        if t['spec']['kind']=='bands':
            import tariff_bands
            if not tariff_bands.match_title(title)or len(passages)!=1:return
            if t['spec']['start']:
                units[index]['text']+='\n'+t['rows'][0][0]
            for label_,phrase,kind in tariff_bands.lines(t):
                intro.append((label_,phrase,len(units)-int(kind=='title')))
        elif t['spec']['kind']=='rates':
            charge=', '.join({'토·공휴일':'토요일과 공휴일','토ㆍ공휴일':'토요일과 공휴일'}.get(label(t['columns'][q]),label(t['columns'][q]))for q in t['spec']['charge'])
            description='장소와 이용할 시간을 찾으세요. '+charge+'에 따라 내는 돈을 확인하세요.'
            intro.append(('비용',description,len(units)))
        else:
            # A table may contain time- and item-based rates at the same
            # time. Never tell the reader every line is a single use.
            intro.append(('이용 방법','함께 쓸 물건이나 시설도 찾아보세요. 얼마를 내고 무엇을 준비해야 하는지 같은 줄에서 확인하세요.',len(units)))
        for i in range(t['spec'].get('start',0),len(t['rows'])):
            k=f'{ref}:t0r{i}';raw=typed_source(t,i)
            fields=build_view(t,i);message=describe(fields)
            if any(tight(x)not in tight(raw)for x in fields['who']+fields['when']):return
            # Scope notes such as a tuning charge belong to the category,
            # even when they appear only once beside several rows.
            units[k]=dict(kind='table_row',source=ref,page=n,text=raw)
            entries[k]=dict(kind='fee_schedule',sheet=n,ref=ref,position=i,fields=fields,
                       note_text=plain_note(fields.get('note','')),group_note=note_for_group(fields),quote=raw,statement=message)
            rows.append(row([k],title,message))
    keys=list(units)
    unique=list(dict((t,j)for j,t in headings).items())
    title=rm.title_from([dict(i=j,q=t)for t,j in unique],keys,units)
    if not title:return
    lines=[]
    for role,m,j in intro:
        key=keys[j-1]
        entry,errors=rm.inspect(dict(t=m,role=role,support=[dict(i=j,q=units[key]['text'])]),keys,units)
        if not entry or errors:return
        lines.append(dict(entry,review='printed_columns'))
    if sum(t['table_context'][0]['spec']['kind']=='rates'for t in passages.values())==1:
        for k,t in passages.items():
            if hours:=common_hours(t['table_context'][0],k,entries,units,keys,rm):
                lines.insert(1,hours)
    guide=dict(version=1,title=title,lines=lines,purpose='열람',rejected=[],
               counts=dict(proposed=0,added=len(lines),accepted=len(lines),rejected=0),basis='printed_fee_cells',seconds=0)
    result=reader.compile_result(title['text'],rows,units,passages)
    if result['unit_issues']or result['coverage']['flagged_count']:return
    seen=set()
    for item in result['items']:
        for c in item['clauses']:
            if len(c.get('fact_ids',[]))!=1:return
            k=c['fact_ids'][0]
            if k not in entries or c['text']!=entries[k]['statement']:return
            seen.add(k)
            c['direct_sources']=[units[k]['source']]
            c['typed_fields']=entries[k]
    if seen!=set(entries):return
    result['meaning_plan']=dict(purpose='열람',version='printed_fee_cells',stage_seconds={},local_uses=len(entries),hints=0,meaning_verified=False)
    result['semantic_review']=dict(status='mechanical_only',rows=len(entries),method='printed_fee_cells')
    return units,result,guide
