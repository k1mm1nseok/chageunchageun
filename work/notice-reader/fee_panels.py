"""Narrow a dense schedule into verifiable, self-contained fee columns.

Read a complete *vertical* cell, not lines running through neighbouring
sessions. Two PDF engines must recover every word and the same order at the
same coordinates. A fee column with multiple duties, a different programme
on either side or a missing unit is not a general tariff for the whole page.
"""
import re,math,subprocess
from collections import defaultdict
from tariff_grid import ordered,tight,label,clean
from functools import lru_cache
PRICE=r'(?:0|[1-9]\d{0,2}(?:,\d{3}){1,4}|[1-9]\d{2,11})\s*(?:만|천)?원'
AMOUNT=re.compile(r'(?<![\d,.])'+PRICE+r'(?![\d])')
FEE=re.compile(r'(?:(?:1일|1회|하루|월|주|연|성인|일반|어린이|청소년|현장|온라인|방문|일일|단체|개인|정기|회원|할인|비회원|기본|추가|주말|평일|주간|야간|대관|입장|이용|매월|시간당){0,3}(?:요금|입장료|수강료|이용료|사용료|수수료|대관료|이용금액|회비|대여료|이용안내|참가비)(?:안내)?(?:[（(][^()（）]{1,14}[）)])?)')
IGNORE=re.compile(r'변경전|정정전|비교안|개정안|자료출처|단위[:：]|산출예시|예시|적용예|가상의|선택사항예|참고용|금액추정|인상전|기존요금|검토안|종전|정정공고|예정가|가정하여')
# Only exact monetary amounts, with exact selectors. A dash inside a
# price (range), a waiver or a discounted subtotal must survive verbatim.
PAIR=re.compile(r'(?:[-ㆍ•·*▪◆◦] *)?([가-힣A-Za-z0-9][가-힣A-Za-z0-9 /ㆍ·,~()~∼%]{0,29}?)\s*(?:(?:[:：])\s*|\s+)('+PRICE+r'(?:/(?:월|일|시간|개|1회|1일|회))?)$')
BAND=re.compile(r'(?:[-ㆍ•·▪◆◦]\s*)?([가-힣A-Za-z0-9][가-힣A-Za-z0-9 /ㆍ·,~()~∼%]{0,31}?)(?:\s*[:：])?')
TAG=re.compile(r'[\[<（(【]([^\[\]<>【】（）()]{1,32})[\]>）)】]')
def simple(t):return re.sub(r'^(?:[-ㆍ•·▪◆◦]\s*)','',clean(t))
def roundtrips(rows,t):
    a=''.join(re.sub(r'^\s*[-ㆍ•·▪◆◦:：\[\]<>()（）【】]','',s.strip()) for s in t.splitlines())
    def plain(z):return re.sub(r'[\s<>【】\[\]（）():：]','',z)
    return plain(''.join(z for i,row in enumerate(rows)for j,z in enumerate(row)if j!=0 or i==0 or rows[i-1][0]!=z))==plain(a)
def parse(t):
    if not 2<=len(AMOUNT.findall(t))<=14 or IGNORE.search(tight(t)):return
    lines=[clean(x)for x in t.splitlines()if x.strip()]
    if len(lines)>46:return
    block='';cur=[];rows=[]
    for z in lines:
        if h:=TAG.fullmatch(z):
            if cur or block and (not rows or rows[-1][0]!=block):return
            block=h[1];continue
        if not AMOUNT.search(z):
            if cur or not BAND.fullmatch(z)or len(flat:=tight(z))>26:return
            if re.search(r'면제|무료|이하|주의|인상|별도|미만|할인|문의|추가|이외|옵션|미정|예정|이상시|검토|예외|적용시|제외|아래|당초|기존',flat):return
            if re.fullmatch(r'주[1-7]회[(（].{1,14}[）)]',tight(z)):
                if block and(not rows or rows[-1][0]!=block):return
                block=z;continue
            cur.append(z);continue
        if cur and not re.fullmatch(PRICE+r'(?:/(?:월|일|시간|개|1회|1일|회))?',z):return
        if not (m:=PAIR.fullmatch(' '.join(cur+[z]))):return
        name=label(m[1]);value=tight(m[2])
        if len(name)>30 or not re.search('[가-힣]',name) or re.search(r'\d[.,]\d|부터|^약$|[0-9]원|전액|합계|요금계|이상일|경우|지급|예산',name):return
        cur=[]
        rows.append([block,name,value])
    if cur or not rows or block!=rows[-1][0] or len(rows)!=len(AMOUNT.findall(t)):return
    if len({(tight(b),tight(c))for b,c,x in rows})!=len(rows):return
    if not roundtrips(rows,t):return
    return rows

KEY=r'(?:이용|사용|운영|참여|입장|신청|등록|모집|대여|수강|예약|수용|관람|참가|체험|접수|준비|대관)?(?:요일|시간|일시|기간|일|장소|방법|대상|요금|비용|금액|정원|인원|준비물|제한|인원수|일자|수강료|사용료|가능인원|참가비|준비사항|인원제한)'
def structured(t):
    # A price in a column that has its own actor, period and procedure,
    # e.g. a separate day pass. No schedule values from the neighbouring rows.
    if not 4<=len(t.splitlines())<=34 or len(AMOUNT.findall(t))!=1 or IGNORE.search(tight(t)):return
    if len(t)>435:return
    nodes=re.split(r'(?m)^[ 　]*[◆□•※◦▪▶▸●★][ \t]*',t)
    if nodes[0].strip() or len(nodes)<5:return
    out=[]
    for z in nodes[1:]:
        z=z.strip()
        if not z:return
        m=re.match('('+KEY+r')(?:\s*[:：]\s*|[ \t]*\n\s*)',z)
        if not m:
            if not out or len(z)<3 or not re.search('제한|불가|준수|제외|금지|필수|필요|유의|주의|경우|반드시|준비|해야|주세요|이용|대상',tight(z)):return
            out[-1][1]+='\n※ '+z;continue
        val=z[m.end():].strip()
        if not val or not re.search('[0-9가-힣]',val):return
        out.append([m[1],val])
    keys=' '.join(k for k,v in out)
    if len(set(k for k,v in out))!=len(out) or not all(re.search(rx,keys)for rx in ('요일|시간|일시|기간','대상','인원|정원|접수|방법','요금|사용료|참가비|비용|수강료|금액')):return
    if not any(re.search('요금|사용료|참가비|비용|수강료|금액',k) and AMOUNT.fullmatch(tight(v))for k,v in out):return
    if re.sub(r'[\s:：◆□•※◦▪▶▸●★]','',t)!=re.sub(r'[\s:：◆□•※◦▪▶▸●★]','',''.join(k+v for k,v in out)):return
    return out
def safe_box(box,w,h):
    return len(box)==4 and all(math.isfinite(n)for n in box) and 0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h
def candidate(page,tables):
    """No clipping of text outside the printable sheet. Never infer a
    cell from an unruled column or copy a neighbour into a blank one."""
    if len(tables)>60 or page.rotation:return []
    if not any('원' in c.get('text','') for c in page.chars):return []
    found=[];seen=set()
    for table in tables:
        cells=list(dict.fromkeys(c for r in table.rows for c in r.cells if c))
        if not 4<=len(cells)<=1600:continue
        left,top,right,bottom=table.bbox
        headers=sorted(c for c in cells if abs(c[1]-top)<.15)
        if not 2<=len(headers)<=20:continue
        end=max(c[3]for c in headers)
        for h in headers:
            if not safe_box(h,page.width,page.height):continue
            if h[2]-h[0]<18 or h[3]-h[1]>60:continue
            name=(page.crop(h).extract_text()or'').strip()
            if not 2<=len(tight(name))<=26:continue
            if re.search('금지|유의사항|구분|시간|정원|준비물|기간|요일|수당|인원|시간표|모집|비고|내역|평가|항목|종목|대상|장소|기준일|산정|대출|예시',tight(name)):continue
            if not(FEE.fullmatch(tight(name)) or re.match(r'(?:일일|주말|자유|[가-힣]{2,8}(?:이용|전용|입장|요금|체험|할인|대여|비용|대관|부대시설|예약|참가|관람))',tight(name))):continue
            if abs(h[3]-end)>.12:continue
            col=[c for c in cells if abs(c[0]-h[0])<=.12 and abs(c[2]-h[2])<=.12 and abs(c[1]-h[3])<=.12 and abs(c[3]-bottom)<=.12]
            if len(col)!=1:continue
            box=col[0]
            if box[3]-box[1]<11 or not safe_box(box,page.width,page.height)or box in seen:continue
            if any(min(rect[2],box[2])-max(rect[0],box[0])>1 and min(rect[3],box[3])-max(rect[1],box[1]) > 1 for rect in cells if rect!=box):continue
            data=(page.crop(box).extract_text()or'').strip()
            if not 10<=len(data)<=450:continue
            if not (structured(data)or (FEE.fullmatch(tight(name)) and parse(data))):continue
            seen.add(box)
            found.append(dict(head=name,text=data,header=list(h),bbox=list(box),table=list(table.bbox)))
    return found if len(found)<=32 else []

# A programme can be vertically adjacent to a price only if the two cells
# span exactly the same rows. A price header may have nested subheadings.
def subcolumns(page,table):
    cells=list(dict.fromkeys(c for r in table.rows for c in r.cells if c))
    if not 5<=len(cells)<=1000:return []
    def inside(c):return safe_box(c,page.width,page.height)
    @lru_cache(None)
    def read(c):return (page.crop(c).extract_text()or'').strip() if inside(c)else''
    def eq(a,b):return abs(a-b)<.12
    def across(a,b):return eq(a[0],b[0])and eq(a[2],b[2])
    def horiz(a,b):return eq(a[1],b[1])and eq(a[3],b[3])
    def unique(c):return not any(min(c[2],o[2])-max(c[0],o[0])>1 and min(c[3],o[3])-max(c[1],o[1])>1 for o in cells if c!=o)
    root=table.bbox;hs=[c for c in cells if eq(c[1],root[1])]
    if not 2<=len(hs)<=20:return []
    end=max(c[3]for c in hs)
    found=[]
    for h in hs:
        if not inside(h)or h[2]-h[0]<18 or h[3]-h[1]>60:continue
        if not unique(h) or not FEE.fullmatch(tight(read(h))):continue
        cols=[h]
        if h[3]<end-.12:
            children=sorted(c for c in cells if c[0]>=h[0]-.1 and c[2]<=h[2]+.1 and eq(c[1],h[3])and eq(c[3],end))
            if not 2<=len(children)<=5 or not eq(children[0][0],h[0])or not eq(children[-1][2],h[2]):continue
            if any(not eq(c[2],d[0])for c,d in zip(children,children[1:])):continue
            if not all(unique(c) and 2<=len(tight(read(c)))<=20 and not IGNORE.search(tight(read(c)))for c in children):continue
            cols=children
        staged=[];unresolved=False
        for c in cols:
            data=[r for r in cells if r[1]>=end-.1 and inside(r)and across(r,c)]
            for r in data:
                if c==h and eq(r[1],end)and eq(r[3],root[3]):continue
                if not unique(r)or r[3]-r[1]<10 or r[2]-r[0]<18:continue
                if not parse(read(r)):
                    if c!=h:unresolved=True
                    continue
                extra={}
                if not(eq(r[1],end)and eq(r[3],root[3])):
                    key=[k for k in hs if eq(k[0],root[0])and k[2]<=h[0]and re.fullmatch(r'(?:프로그램|강좌|사업|품목|대상|시설|종목|대여품목|체험|교육|이용시설|구분|물품)(?:명)?',tight(read(k)))]
                    if len(key)!=1:continue
                    hits=[k for k in cells if across(k,key[0])and horiz(r,k)]
                    if len(hits)!=1:continue
                    owner=hits[0]
                    if not inside(owner)or not unique(owner)or not re.fullmatch(r'[0-9가-힣A-Za-z·ㆍ() /~]{2,30}',label(read(owner))) or IGNORE.search(tight(read(owner))):continue
                    extra.update(owner=label(read(owner)),owner_text=read(owner),owner_box=list(owner))
                if c!=h:extra.update(branch=read(c),branch_box=list(c))
                staged.append(dict(head=read(h),text=read(r),header=list(h),bbox=list(r),table=list(root),**extra))
        if not unresolved and (len(cols)==1 or len({z.get('branch')for z in staged})==len(cols)):
            found.extend(staged)
    return found

def collect(page,tables):
    if page.rotation or not 1<=len(tables)<=48 or not any(c.get('text')=='원' for c in page.chars):return []
    if sum(len(t.cells)for t in tables)>3200:return []
    # Do not make a new interpretation of a superseded or amended price.
    if len(page.chars)>22000:return []
    direct=candidate(page,tables)
    for t in tables:direct.extend(subcolumns(page,t))
    raw=[];seen=set()
    words=None
    for entry in direct:
        key=tuple(entry['bbox'])
        if key in seen:continue
        seen.add(key)
        if entry.get('owner'):raw.append(entry);continue
        a,b,c,d=entry['table']
        if words is None:words=page.extract_words()
        # Only the nearest self-contained single-line caption. A heading
        # outside the horizontal extent is not part of this table.
        above=[w for w in words if b-26<=w['top'] and w['bottom']<=b+.8 and w['top']<b-1 and
               a-3<=w['x0'] and w['x1']<=c+3]
        if not above:continue
        stop=max(w['bottom']for w in above)
        if b-stop>14:continue
        line=sorted([w for w in above if abs(w['bottom']-stop)<2.6],key=lambda w:w['x0'])
        if not line or any(q['x0']-w['x1']>39 for w,q in zip(line,line[1:])):continue
        title=' '.join(w['text']for w in line)
        clean_name=re.sub(r'^(?:[■▪◇◆▶□○●◦◎▸]|[m○]\s)\s*','',title).strip()
        if re.search(r'\s+[（(](?:[가-힣0-9]+[:：])',clean_name):clean_name=re.split(r'\s+[（(]',clean_name)[0]
        if IGNORE.search(tight(title)) or not re.fullmatch(r'[A-Za-z가-힣0-9 \-()ㆍ·~,/]{2,34}',clean_name):continue
        if re.search(r'공통|문의|주세요|[.]$|다음|이용요금$|시행일|주문|전월|익월|기존|예정|시간표$|접수방법|불가|이후|비고',tight(clean_name)):continue
        if not re.search('[가-힣]',clean_name) or len(tight(clean_name))<2:continue
        if len(line)>1 and re.fullmatch(r'[■▪◇◆▶□○●◦◎▸m]',line[0]['text']):
            line=line[1:]
        rect=[max(0,min(w['x0']for w in line)),min(w['top']for w in line),max(w['x1']for w in line),stop]
        if not safe_box(rect,page.width,page.height):continue
        if entry.get('branch') or (len(tight(title))<44 and clean_name==title) or re.match(r'^(?:[■▪◇◆▶□○●◦◎▸]|m\s)',title):
            raw.append(dict(entry,owner=clean_name,owner_text=" ".join(w["text"]for w in line),owner_box=rect,caption=True))
    return raw if len(raw)<=26 else []

def check_zone(box,text,words):
    x0,y0,x1,y1=box
    picked=[]
    for x,y,x2,y2,s in words:
        mid=((x+x2)/2,(y+y2)/2)
        if not(x0<=mid[0]<x1 and y0<=mid[1]<y1):continue
        if x<x0-1.6 or y<y0-2.6 or x2>x1+1.6 or y2>y1+2.6:return False
        picked.append((x,y,x2,y2,s))
    return bool(picked and ordered(picked)==tight(text))
def fields(entry):
    pairs=[('owner_box','owner_text'),('header','head')]
    if entry.get('branch'):pairs.append(('branch_box','branch'))
    return pairs+[('bbox','text')]
def check_reading(entry,tokens,width,height):
    if not all(safe_box(entry[k],width,height)and check_zone(entry[k],entry[w],tokens) for k,w in fields(entry)):return False
    if tight(entry['owner'])not in tight(entry['owner_text']):return False
    if not parse(entry['text'])and not structured(entry['text']):return False
    return True

def get_tokens(path):
    raw=subprocess.run(['pdftotext','-tsv',str(path),'-'],capture_output=True,timeout=7,check=True).stdout
    if len(raw)>6000000:return {}
    tokens=defaultdict(list)
    for line in raw.decode().splitlines():
        if not line.startswith('5\t'):continue
        row=line.split('\t',11)
        x,y,w,h=map(float,row[6:10])
        if not all(math.isfinite(z)for z in (x,y,w,h))or w<0 or h<0:return {}
        if row[11].strip():tokens[int(row[1])].append((x,y,x+w,y+h,row[11].strip()))
    return tokens
def verify(path,pages,records,ocr):
    tests=[r for r in records if r.get('kind')=='layout_lines'and r.get('cell_panels')and not r.get('strike_pairs') and r['page']not in ocr]
    if not tests:return
    try:
        from collections import Counter
        proof=get_tokens(path)
        output=[]
        for r in tests:
            n=r['page'];tokens=proof.get(n)
            if not tokens or len(tokens)>21000:continue
            chars=Counter(tight(pages[n-1]))
            for entry in r['cell_panels']:
                if not check_reading(entry,tokens,r['width'],r['height']):continue
                if Counter(tight(''.join(entry[k]for _,k in fields(entry))))-chars:continue
                output.append(dict(entry,page=n,method='panel_double_reading'))
        return output
    except (subprocess.SubprocessError,UnicodeError,KeyError,TypeError,ValueError,OSError,IndexError):return

def eligible(r,p):
    if p.get('page')!=r['page']or any(p.get(k) for k in ('ambiguous_panel','ocr','extraction_warnings','unresolved_columns','unreadable_page','incomplete_extraction','verified_tariff','priced_index')):return False
    geom=p.get('page_geometry',{})
    if geom.get('coordinate_system')!='original_pdf_points_top_left':return False
    if not all(safe_box(r[k],geom['width'],geom['height'])for k,w in fields(r)):return False
    if not all(tight(k)in tight(p['text'])for k in (r['owner'],*AMOUNT.findall(r['text']))):return False
    a,b,c,d=r['owner_box']
    for v in p.get('layout_evidence',[]):
        if tight(r['owner'])not in tight(v['text']):continue
        l,u,w,h=v['bbox']
        if b-2.8<=(u+h)/2<=d+2.8 and l<c and a<w:return True
    return False
def attach(passages,panels):
    for r in panels or []:
        matches=[k for k,p in passages.items()if eligible(r,p)]
        if len(matches)!=1:continue
        ps=passages[matches[0]]
        ps.setdefault('price_boxes',[]).append(r)
    for ps in passages.values():
        a=ps.get('price_boxes')
        if not a:continue
        # A subcolumn is meaningless without its siblings. No projections
        # of only some rates under the same header.
        for r in a:
            if r.get('branch') and sum(v['header']==r['header']for v in a)!=sum(v['page']==r['page'] and v['header']==r['header']for v in panels):
                ps['price_boxes']=[v for v in ps['price_boxes']if v['header']!=r['header']]

def category(s):
    if w:=re.fullmatch(r'(?:주([1-7])회[(（])?([월화수목금토일](?:[·,ㆍ･][월화수목금토일]){1,6})([）)])?',tight(s)):
        days=re.split('[·ㆍ,･]',w[2])
        if bool(w[1])==bool(w[3])and len(set(days))==len(days) and (not w[1]or int(w[1])==len(days)):
            return ('한 주에 '+w[1]+'번, 'if w[1] else '')+', '.join(day+'요일'for day in days)
    # Preserve the name printed on a sign; only separate fused time
    # and audience qualifiers. This is not a guess about eligibility.
    if hit:=re.fullmatch(r'(일일|주말|평일|매일|야간)(자유|단체|개인)([가-힣]{2,9})',tight(s)):
        return ' '.join(hit.groups())
    return {'이용요금':'이용 요금','이용안내':'이용 안내','월수강료':'한 달 수강료','월정액':'한 달','1일입장':'하루 입장','일일입장':'하루 입장','월요금':'한 달 요금','일일요금':'하루 요금',
            '청소년이상':'청소년 이상','중학생이상':'중학생 이상','일반':'일반','일사용료':'하루 사용료','1개월':'한 달',
            '1회이용료':'한 번 이용할 때','1회':'한 번'}.get(tight(s),label(s))
def overlap(rows):
    names={tight(line[1])for line in rows}
    for lower,other in [('청소년','성인'),('어린이','청소년'),('초등학생','중학생'),('중학생','고등학생'),('중학생','성인'),('고등학생','성인'),('초등학생','성인'),('어린이','성인')]:
        if lower+'이상'in names and other in names:
            return '표에는 '+lower+' 이상과 '+other+' 요금이 따로 적혀 있어요. 범위가 겹치니 어느 요금을 내야 하는지 이용 전에 확인하세요.'
    return ''
def digest(r):
    return '\n'.join(r[k] for _,k in fields(r))
def convert(r):
    if r.get('method')!='panel_double_reading':return
    if rs:=parse(r['text']):
        return dict(prices=[[category(ch)if ch else '',category(w),v]for ch,w,v in rs],note=overlap(rs))
    if group:=structured(r['text']):
        return dict(details=plain(group))
def cards(passages,lines):
    output=[]
    for k,p in passages.items():
        for i,r in enumerate(p.get('price_boxes',[])):
            if not eligible(r,p)or not (parsed:=convert(r)):continue
            values=set(map(tight,AMOUNT.findall(r['text'])))
            if not values:continue
            # A complete, concise explanation with every price and label
            # already present needs no copy below. Partial mentions never
            # suppress an entire cell.
            if parsed.get('prices')and not parsed.get('note')and any(
                (values<={tight(n)for n in AMOUNT.findall(q['text'])} and
                 all(tight(w)in tight(q['text']) for ch,w,v in parsed['prices']) and
                 tight(r['owner'])in tight(q['text']) and
                 any(k==s['ref'] for s in q['spans']))for q in lines):continue
            item=dict(title=category(r['head']),ref=k,index=i,quote=digest(r),**parsed)
            if r.get('branch'):item['title']+=' ('+label(r['branch'])+')'
            group=next((g for g in output if g['ref']==k and g['owner']==r['owner'] and g['scope']==r['table']),None)
            if not group:
                group=dict(ref=k,owner=r['owner'],scope=r['table'],page=r['page'],rows=[])
                output.append(group)
            group['rows'].append(item)
    return output

def plain(fields):
    groups=[];multi=any(re.search(r'1부.+2부',tight(v))for k,v in fields)
    for k,v in fields:
        key={'이용요일':'이용하는 날','이용대상':'이용할 수 있는 사람','이용인원':'이용 인원',
             '이용요금':'이용 요금','접수방법':'신청 방법','신청방법':'신청 방법','신청대상':'신청할 수 있는 사람',
             '이용시간':'이용 시간','접수기간':'신청 기간','모집인원':'모집 인원','사용료':'이용 요금'}.get(k,k)
        pieces=re.split(r'\n\s*(?=\d+\s*부\s*[:：]|[-※•▪]\s*[^0-9])',v)
        out=[]
        for p in pieces:
            q=clean(p);stem=re.sub(r'^[-※•▪]\s*','',q)
            if multi and (m:=re.fullmatch(r'(?:각부별|각부|부별|부당|매회|회당)(\d+명)',tight(stem))):
                q='한 번에 '+m[1]+'씩 이용할 수 있어요.' if k=='이용인원' else '각 시간대에 '+m[1]
            elif re.fullmatch(r'(?:성인|어린이|청소년|아동|학생|중학생|고등학생) 및 (?:성인|어린이|청소년|아동|학생|중학생|고등학생)',stem):
                from ko_particles import particle
                a,b=stem.split(' 및 ')
                q=a+particle(a,'과')+' '+b
            elif re.fullmatch(r'온(?:라인)?[ㆍ·/･]오프라인선착순(?:접수|모집|신청)',tight(stem)):
                q='인터넷으로도, 인터넷을 쓰지 않고도 신청할 수 있어요. 먼저 신청한 사람부터 받아요.'
            elif re.fullmatch(r'(?:선착순접수|선착순모집|신청순)',tight(stem)):
                q='먼저 신청한 순서대로 받아요.'
            elif re.fullmatch('(?:현장|방문)접수',tight(stem)):q='직접 가서 신청해요.'
            elif re.fullmatch('온라인접수',tight(stem)):q='온라인으로 신청해요.'
            elif m:=re.fullmatch(r'(?:(?:모든\s*)?(?:이용|운영|신청)?(?:수칙|사항|규칙)(?:은|는)\s*)?([가-힣 ]{0,15}수칙)(\([^()]{1,45}\))?\s*(?:절대\s*)?준수(?:\s*필수)?(?:,\s*([가-힣 ]{2,16})\s*협조\s*필수)?',stem):
                rule=m[1].replace('운영수칙','운영 규칙').replace('이용수칙','이용 규칙')
                extra=m[2]or''
                if extra:
                    extra=re.sub(r',\s*',', ',extra)
                    extra=extra.replace('이용대상','이용 대상').replace('시간 방법','시간과 방법')
                if extra and ' 등' in extra:
                    q=extra[1:-1]+' '+rule+'을 꼭 지켜야 해요.'
                else:q=rule+extra+'을 꼭 지켜야 해요.'
                if m[3]:
                    noun=m[3].strip()
                    q+=' '+noun+'에 협조해야 해요.'
            if len(out)>0 and k.endswith('방법') and q.endswith('해야 해요.')and out[-1].endswith('받아요.'):
                groups.append([key,'\n'.join(out)])
                key='지킬 일';out=[]
            out.append(q)
        groups.append([key,'\n'.join(out)])
    return groups
