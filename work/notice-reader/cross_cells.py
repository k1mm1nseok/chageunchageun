"""Two-axis reading of dates and charges.

A caption and a physical cell, not its neighbour's paragraph, own each
value. Corroborate PDF geometry with a second extractor before placing
anything on the public page. Preserve blanks, notes and all subheaders.
No extra model call or reliance on the applicant's original file name.
"""
import re,math,datetime,subprocess
from collections import Counter
from tariff_grid import tight,clean,label
from fee_panels import get_tokens,check_zone,safe_box
_MONTH=re.compile(r'(?:0?[1-9]|1[0-2])월')
_DAY=re.compile(r'(?:0?[1-9]|[12]\d|3[01])일?')
_PRICE=re.compile(r'(?:0|[1-9]\d{0,2}(?:,\d{3}){1,3}|[1-9]\d{2,9})원?')
_TAG=re.compile(r'(?:\(단위[:：]?원\)|원|\(원\))')
_DENY=re.compile('변경전|기존|예시|적용예|예제|가정할때|모의|폐지|비교예|종전|검토안|개정안|인상전|추정|예산안|취소된|과거|설문|참고용|사례|합계|달성률|실적|총계|건수|통계|예시용|전년도')
_GOOD=re.compile(r'(?:요금|비용|사용료|수수료|이용료|관람료|수강료|참가비|임대료|대관료|대여료|대여비|이용비|주차료|입장료|대관비|냉난방비|기본료|임차료|숙박비|활동비|식비|교육비|참가료|대여금액|운임|납부액)')
_DATE_TITLE=re.compile(r'(?:신청|교육|접수|운영|이용|사용|예약|휴관|휴무|모집|대관|휴일|대여|강의|수업|대출|체험|휴장|공연|관람|전시|추첨|방문|수거|배출|휴진|검사|활동|개장|진료|운행|일정)')
_OLD_UNITS=re.compile('백원|천원|만원|천만|백만|달러|개소|단위[:：]?(?:명|건|회|%|대|개|가구|인|세대|수|석|통)')
def heading(lines,box):
    # Never cross a text line to find a convenient heading.
    raw=[]
    for z in lines:
        b=[z[k]for k in ('x0','top','x1','bottom')]
        if not 0 <= box[1]-b[3] <= 44 or b[0]>box[2]+3 or b[2]<box[0]-16:continue
        raw.append((b,clean(z['text'])))
    match=sorted(raw,key=lambda z:z[0][3],reverse=True)
    if not match or box[1]-match[0][0][3]>20:return
    tags=[]
    if re.fullmatch(r'\(?단위[:：]?원\)?',tight(match[0][1])):tags.append(match.pop(0))
    if not match:return
    bbox,text=match[0]
    if tags and tags[0][0][1]-bbox[3]>19:return
    title=re.sub(r'^[●◯○□◎■•▣◆❍◇▶*▸◦\- ]+','',text)
    if not 2<=len(title)<=46 or _DENY.search(tight(title)) or _OLD_UNITS.search(tight(title)):return
    if not re.search('[가-힣]',title):return
    if any(a[0][3]>bbox[1]+2 for a in match[1:]):return
    return title,[(bbox,text),*tags]
def calendar(head,grid,idx):
    cols,rows=grid[0],grid[1:]
    if not 3<=len(cols)<=13 or not 1<=len(rows)<=8:return
    if not _DATE_TITLE.search(tight(head))or not re.search(r'일정|가능일|불가일|휴관일|휴무일|휴장일|운영일|이용일|신청일|모집일|휴진일|검사일|운행일|수업일|휴일|수거일|일자|배출일|날짜|출석일',tight(head)):return
    if re.search('일수|일자별인원|수량|인원|현황|수입|인건비|목표|예산|증감|횟수|일정표예|매출|추이|기준일|영업일수',tight(head)):return
    if len(tight(cols[0]))>16 or re.search(r'\d|단위|금액|인원',tight(cols[0])):return
    if any(not _MONTH.fullmatch(tight(c))for c in cols[1:]):return
    months=[int(tight(c)[:-1])for c in cols[1:]]
    if sorted(set(months))!=months:return
    if len({tight(r[0])for r in rows})!=len(rows):return
    if len(set(v for row in idx for v in row))!=sum(map(len,idx)):return
    count=0;body=[]
    for row in rows:
        name=label(row[0])
        if not name or len(name)>22 or not re.search('[가-힣]',name):return
        values=[]
        for m,c in zip(months,row[1:]):
            if not c.strip():
                values.append([]);continue
            dates=re.split('[,，、]',tight(c))
            if not all(_DAY.fullmatch(x)for x in dates):return
            ds=[int(x.removesuffix('일'))for x in dates]
            if ds!=sorted(set(ds)):return
            # February 29 needs a verified year including a leap day.
            try:
                for d in ds:datetime.date(2001,m,d)
            except ValueError:return
            count+=len(ds)
            values.append(ds)
        if not any(values):return
        body.append([name,values])
    # Single values per row can just as easily be counts.
    if not any(len(h)>1 for r,l in body for h in l)or count>180:return
    return dict(kind='calendar',months=months,data=body)
def prices(head,grid,idx,labels):
    # Compute exact per-column header paths, using physical overlap only.
    start=1
    if len(grid)>2 and any(idx[0][j]==idx[1][j] for j in range(len(grid[0]))):start=2
    if len(grid)-start not in range(1,17)or len(grid[0])not in range(3,8):return
    if not _GOOD.search(tight(head)):return
    paths=[]
    for j in range(len(grid[0])):
        terms=list(dict.fromkeys(label(grid[i][j])for i in range(start)))
        if any(not x or len(x)>28 for x in terms):return
        paths.append(terms)
    if len(set(tuple(tight(x)for x in p)for p in paths))!=len(paths):return
    headers=''.join(tight(z)for p in paths for z in p)
    if re.search('변경|전년|실적|합계|인원|세대|기존|산출|예산|통계|증감',headers) or _OLD_UNITS.search(headers):return
    stop=len(paths)-int(tight(paths[-1][-1])in ('비고','참고','비고란','참고사항','기타사항','유의사항','주의사항','설명'))
    if tight(paths[0][-1])not in ('구분','대상','종류','용도','시설','시설명','장소','이용구분','사용시설','분류','시간','시간대','항목','이용대상','사용구분','명칭','종목','강좌명','차종','사용시간','이용시간','접수구분','구간','품목','기준'):return
    begin=2 if tight(paths[1][-1])in ('구분','시간','사용시간','이용시간','운영시간','기준','대상','이용대상','구간','규격','단위','내용','시간대','종류','이용구분','적용기준')else 1
    if not 1<=stop-begin<=4:return
    unit=any(re.fullmatch(r'\(?단위[:：]?원\)?',tight(s))for b,s in labels)or bool(re.search(r'[(]단위[:：]?원[)]',tight(head)))
    if begin==2 and len(set(tight(z)for z in paths[1]))!=1:return
    for j in range(begin,stop):
        p=tight(''.join(paths[j]))
        if len(p)>40 or re.search(r'%|시간당\d|인원|감면율|단위[:：](?!원)',p):return
        if not(unit or re.search(r'\((?:단위[:：]?)?원\)',p)or all(tight(r[j]).endswith('원')for r in grid[start:])):return
        if not (_GOOD.search(p) or re.search('평일|주중|주말|토요일|일요일|공휴일|휴일|개인|단체|성인|학생|어린이|청소년|유아|어른|일반|아동|회원|인당|대인|소인|노인|주간|야간|오전|오후|대여|[0-9]회|장애인|비회원|[0-9]시간|청년|군인|경로|시민|주민|지역|금액',p)):return
    pairs=set();out=[];notes=[];used={}
    for i,row in enumerate(grid[start:],start):
        owner=[label(a) for a in row[:begin]]
        if any(not z or len(z)>43 for z in owner) or tuple(map(tight,owner))in pairs:return
        pairs.add(tuple(map(tight,owner)))
        amounts=[]
        for j in range(begin,stop):
            x=tight(row[j])
            if not _PRICE.fullmatch(x) and x not in ('무료','면제','없음'):return
            if idx[i][j] in used and used[idx[i][j]]!=i:return
            used[idx[i][j]]=i
            amounts.append(x if not x[-1:].isdigit()else x+'원')
        note=None
        if stop<len(paths)and row[stop].strip():
            v=clean(row[stop])
            if len(v)>173:return
            if v not in notes:notes.append(v)
            note=notes.index(v)
        out.append([owner,amounts,note])
    # A row header merged into a value is not a monetary cell.
    if any(idx[i][j] in used for i in range(len(idx))for j in range(len(idx[0])) if i<start or j<begin or j>=stop):return
    if any(idx[i][j]in [v for h in idx[:start] for v in h]for i in range(start,len(idx))for j in range(len(idx[0]))):return
    if len(out)*len(amounts)>48:return
    return dict(kind='prices',axes=paths[:begin],values=paths[begin:stop],data=out,notes=notes)
def observe(table,lines,w,h):
    if not safe_box(list(table.bbox),w,h):return
    header=heading(lines,table.bbox)
    if not header:return
    name,labels=header
    if not (_GOOD.search(tight(name)) or _DATE_TITLE.search(tight(name))):return
    items=table.extract()
    if len(items)<2 or len(items)>18 or max(map(len,items))>13:return
    sub={};bounds=[]
    for rows,values in zip(table.rows,items):
        for b,val in zip(rows.cells,values):
            if b is None:continue
            if not safe_box(b,w,h)or b in sub:return
            sub[b]=val or ''
            bounds.append(tuple(b))
    if not sub or len(sub)>175:return
    xs=sorted({x for a,b,c,d in sub for x in (a,c)})
    ys=sorted({y for a,b,c,d in sub for y in (b,d)})
    if not (3<=len(xs)-1<=13 and 2<=len(ys)-1<=18):return
    if min([b-a for t in (xs,ys)for a,b in zip(t,t[1:])])<4:return
    matrix=[];idx=[]
    for lo,hi in zip(ys,ys[1:]):
        row=[];ids=[]
        for x,x1 in zip(xs,xs[1:]):
            r=[i for i,(a,b,c,d)in enumerate(bounds)if a<=x and x1<=c and b<=lo and hi<=d]
            if len(r)!=1:return
            row.append(sub[bounds[r[0]]]);ids.append(r[0])
        matrix.append(row);idx.append(ids)
    if sum(map(len,sub.values()))>2500 or _DENY.search(tight(''.join(sub.values()))):return
    reading=calendar(name,matrix,idx)or prices(name,matrix,idx,labels)
    if not reading:return
    return dict(title=name,heading=labels,physical=list(sub.items()),box=list(table.bbox),indexes=idx,display=reading)
def detect(page,lines):
    if page.rotation or len(page.chars)>8000:return
    whole=tight(''.join(q['text'] for q in lines))
    if not (_GOOD.search(whole)or len(re.findall(r'(?<!\d)\d{1,2}월',whole))>=2):return
    if re.search('변경전|요금비교|예시용|요금개정안|구요금|정오표|기존요금|사용료인상안|조정안|정정전',whole):return
    tbl=page.find_tables({'vertical_strategy':'lines_strict','horizontal_strategy':'lines_strict'})
    if not tbl or len(tbl)>38:return
    raw=page.extract_text_lines(return_chars=False)
    return [s for t in tbl if (s:=observe(t,raw,float(page.width),float(page.height)))]
def check(a,chunks,words,width,height):
    # Match every printed glyph and reject even one unaccounted token.
    cells=a['heading']+a['physical']; box=a['box']
    if not words or len(cells)*len(words)>1400000:return False
    if Counter(tight(''.join(v for k,v in cells)))-chunks:return False
    if any(not safe_box(b,width,height) or (v.strip() and not check_zone(b,v,words))for b,v in cells):return False
    for x,y,u,v,t in words:
        cx=(x+u)/2;cy=(y+v)/2
        if box[0]<=cx<box[2] and box[1]<=cy<box[3]:
            if sum(bool(s.strip())and i<=cx<k and j<=cy<l for (i,j,k,l),s in a['physical'])!=1:return False
    return True
def verify(path,pages,records,ocr):
    active=[r for r in records if r.get('kind')=='layout_lines' and r.get('cross_cells')and not r.get('strike_pairs') and r['page']not in ocr]
    if not active:return []
    try:
        tokens=get_tokens(path);f=[]
        for r in active:
            n=r['page'];ch=Counter(tight(pages[n-1]))
            for a in r['cross_cells']:
                if check(a,ch,tokens.get(n),r['width'],r['height']):
                    f.append(dict(a,page=n,method='explicit_cross_reading_v1'))
        return f
    except (KeyError,AttributeError,IndexError,TypeError,ValueError,ArithmeticError,subprocess.SubprocessError,OSError):return []
def attach(passages,items):
    freq=Counter((e['page'],tight(e['title']))for e in items)
    for a in items:
        n=a['page'];key=tight(a['heading'][0][1])
        if freq[n,tight(a['title'])]!=1:continue
        possible=[v for v in passages.values()if v['page']==n and key in tight(v.get('text',''))and
                  not any(v.get(k)for k in ('unreadable_page','ambiguous_panel','unresolved_columns','ocr','price_boxes','tariff_schedule','source_quality'))]
        if len(possible)!=1:continue
        possible[0].setdefault('cross_readings',[]).append(a)
def compact_days(ds):
    if not ds:return ''
    runs=[]
    for d in ds:
        if not runs or d!=runs[-1][1]+1:runs.append([d,d])
        else:runs[-1][1]=d
    return ', '.join(str(i)+'일' if i==j else str(i)+'~'+str(j)+'일'for i,j in runs)
def represented(n,name,months,values,lines,units):
    # Do not repeat a date row only if all days, their order and the
    # original table cell are already there. No omission for partial text.
    desired=[(m,v)for m,v in zip(months,values)if v]
    for ln in lines:
        if ln.get('when_needed')or ln.get('scope_disputed'):continue
        src=[units.get(v['id'],{}).get('table_cells',{}) for v in ln['spans']if v['page']==n]
        row=[c for c in src if c.get('cells')and tight(c['cells'][0])==tight(name)and
             [tight(k)for k in c.get('columns',[])[1:]]==[str(m)+'월'for m in months]]
        if len(row)!=1 or len(row[0]['cells'])!=len(months)+1:continue
        if any(tight(x).replace('일','')!=','.join(map(str,nums))for x,nums in zip(row[0]['cells'][1:],values)):continue
        p=tight(ln['text'])
        if tight(name)not in p:continue
        m=list(re.finditer(r'(?<!\d)(\d{1,2})월',p))
        if not m or [int(x[1])for x in m]!=[a for a,b in desired]:continue
        if all([int(v)for v in re.findall(r'\d+',p[z.end():m[i+1].start()if i+1<len(m)else len(p)])]==
               [int(v)for v in re.findall(r'\d+',compact_days(desired[i][1]))] and
               re.sub(r'[^\d~]','',p[z.end():m[i+1].start()if i+1<len(m)else len(p)].replace('∼','~'))==re.sub(r'[^\d~]','',compact_days(desired[i][1]))
               for i,z in enumerate(m)):return True
    return False
def cards(result,lines,units):
    if not lines or result.get('reading_guide',{}).get('reference_matrix')or result.get('reading_guide',{}).get('price_views'):return []
    answer=[]
    for k,p in result['passages'].items():
        for idx,a in enumerate(p.get('cross_readings',[])):
            if a.get('method')!='explicit_cross_reading_v1' or a.get('page')!=p.get('page'):continue
            # Require every cell to be recoverable from the ordered physical
            # index map at display time. Never render supplied HTML or JSON.
            grid=[[a['physical'][i][1]for i in r]for r in a['indexes']]
            d=calendar(a['title'],grid,a['indexes'])or prices(a['title'],grid,a['indexes'],a['heading'])
            if not d or d!=a['display']:continue
            row=dict(ref=k,page=p['page'],index=idx,kind=d['kind'])
            if d['kind']=='calendar':
                r=[j for j,(name,v) in enumerate(d['data']) if not represented(p['page'],name,d['months'],v,lines,units)]
                if not r:continue
                row['which']=r
            else:
                # Already covered by a price sentence/table with all labels
                # and values on this page? Leave that projection unchanged.
                text=tight(''.join(q['text']for q in lines if any(s['page']==p['page'] for s in q['spans'])))
                if all(tight(x)in text for x in [a['title'],*d['notes']]+[x for h,v,j in d['data']for x in h+v]+[c[-1]for c in d['values']]):continue
                row['which']=list(range(len(d['data'])))
            answer.append(row)
    return answer
