"""Read an entire numbered price list from the printed columns.

The inter-line space within the body may carry no horizontal rules at all.
A header grid, repeated column positions, independent PDF text, unsplit
currency tokens, continuous numbers and a complete accounting of lines are
all required. Ambiguous tables stay in the regular document reader.
"""
from __future__ import annotations
import re
from statistics import median
from collections import Counter,defaultdict

def clean(s):return ' '.join(s.split())
def tight(s):return ''.join(s.split())
_DENSITY=re.compile(r'(?<!\d)[0-9]{1,3}(?:,[0-9]{3})+(?![0-9])')
_PRICE=re.compile(r'(?:[1-9]\d{0,2}(?:,\d{3})+|0|[1-9]\d{0,8})(?:원)?')
_UNIT=re.compile(r'[\[(（]?단위[:：]?(원|천원|만원|백만원)[\])）]?')
_NUM=r'(?:순번|번호|구분|NO[.]?|연번|일련번호)'
_NAME=r'(?:품목명?|물품명|제품명|장비명|기기명|기구명|상품명|시설명|지원품목|사업명|모델명|서비스명|품명|항목|명칭|종류|프로그램명|강좌명|과정명|종목|구분|비목|검사명|자재명|대여품|도서명|체험명|과목명|도구명)'
_COST=r'(?:[가-힣]{0,9}(?:가격|부담금|요금|금액|단가|비용|원가|판매가|구입가|정가|회비|임대료|지원액|보조금|지원금|대여료|수강료|사용료|이용료|입장료|가격표|부담액)(?:[(（][^()]{1,24}[)）]?)?|일반|우대|할인|감면|성인|어른|어린이|청소년|경로)'
_SKIP=r'신청|기간중|다만|경우|한함|제외|별도|환불|취소|가능|대상자|예외|미만|이상|이하|마다|문의|증빙|연락처|전화번호|접수|선착순|착순|주민번호|메일|@|http'
def trace(page,words):
    """Small on-demand glyph projection, not a new transcription.

    PDF extraction may interleave two names when the former overruns its
    column. Keep the printing order and compare to Poppler independently.
    This private projection is discarded after building confirmed rows.
    """
    if not 20<=len(words)<=4800 or sum(bool(_DENSITY.fullmatch(t['text'])) for t in words)<4:return []
    if not hasattr(page,'chars') or len(page.chars)>25000:return []
    glyphs=[q for q in page.chars if q.get('text','').strip()]
    if not glyphs or any(not c.get('upright',True)or len(c['text'])!=1 for c in glyphs):return []
    hm=median(c['bottom']-c['top']for c in glyphs)
    if hm<=0:return []
    out=[];m={}
    for index in sorted(range(len(glyphs)),key=lambda j:glyphs[j]['top']):
        c=glyphs[index]
        if not out or c['top']-out[-1][0]>.24*hm:out.append((c['top'],[]))
        out[-1][1].append(index)
    for t,ii in out:
        seq=[glyphs[i]for i in sorted(ii)]
        x=[round(q['x0'],2)for q in seq]
        y=[round(q['x1'],2)for q in seq]
        if not all(0<=a<b<=float(page.width)+.2 for a,b in zip(x,y)):return []
        b=[min(x),round(t,2),max(y),round(max(q['bottom'] for q in seq),2)]
        m[len(m)]={'t':''.join(q['text']for q in seq),'box':b,'x':x,'end':y}
    return list(m.values())

def header_axes(p):
    groups=defaultdict(list)
    for c in p.get('layout_cells',[]):
        if not c.get('bbox')or len(c['bbox'])!=4 or not c.get('text'):continue
        x,y,r,b=c['bbox']
        if x<r and y<b and '\n'not in c['text']:groups[round(y,1),round(b,1)].append(c)
    for (y,b),row in groups.items():
        if not 3<=len(row)<=12:continue
        cells=sorted(row,key=lambda a:a['bbox'][0])
        if not re.fullmatch(_NUM,tight(cells[0]['text']),re.I):continue
        if any(abs(u['bbox'][2]-v['bbox'][0])>1 for u,v in zip(cells,cells[1:])):continue
        yield [q['bbox'][0]for q in cells]+[cells[-1]['bbox'][2]],(y,b)
def primary(lines,axes):
    for borders,(y,b) in axes:
        ix=[i for i,ln in enumerate(lines)if y-.5<=ln['box'][1] and ln['box'][3]<=b+.5]
        if len(ix)==1 and 1<=ix[0]<=6:yield ix[0],borders

def split(ln,borders,header=False,origins=None):
    t,x,r=ln['t'],ln['x'],ln['end']
    if len(x)!=len(r) or len(t)!=len(x)or len(t)<len(borders)-1:return
    h=ln['box'][3]-ln['box'][1]
    if h<=0 or min(x)<borders[0]-.35*h or max(r)>borders[-1]+.35*h:return
    starts=[0];edgecase=[]
    for n,cut in enumerate(borders[1:-1],1):
        # Authoritative cue for an overrun: printing restarts at the
        # next left margin even though the last letter extends beyond it.
        resets=[i for i in range(starts[-1]+1,len(x)) if
                x[i]<x[i-1]-.1*h and abs(x[i]-cut)<.7*h and abs(x[i-1]-cut)<h]
        if len(resets)>1:return
        sustained=None if not origins else origins.get(n)
        if not header and not resets and sustained and .02*h<sustained-cut<.50*h:
            # Two separate text objects can overlap at the column margin.
            # Require a repeated left edge from other rows, a normal
            # preceding syllable step and a single restart on this row.
            matches=[i for i in range(starts[-1]+2,len(x)) if
                abs(x[i]-sustained)<.10*h and x[i-1]<cut<r[i-1] and
                abs(x[i-1]-r[i-2])<.14*h and -.65*h<x[i]-r[i-1]<.16*h]
            if len(matches)==1:resets=matches
        if resets:
            first=resets[0]
            if sustained is None or abs(sustained-x[first])>.10*h:return
            if x[first]<x[first-1]:edgecase.append(first)
        else:
            options=[i for i in range(starts[-1]+1,len(x))if (x[i]+r[i])/2>cut]
            if not options:return
            first=options[0]
            if (r[first-1]>cut+.32*h or x[first]<cut-.20*h or
                (x[first]-r[first-1])<(.18 if header else .25)*h):return
        starts.append(first)
    starts.append(len(t))
    # All cells and all letters must be accounted for, including the
    # overprinted letter in the preceding field.
    if any(x[j]<x[j-1]-.10*h and j not in edgecase for j in range(1,len(x))):return
    if any(a>=b for a,b in zip(starts,starts[1:])):return
    return starts,edgecase

def literal(ln,raw,spans):
    if tight(raw)!=ln['t']:return
    idx=[i for i,c in enumerate(raw)if not c.isspace()]
    fields=[]
    for a,b in zip(spans[0],spans[0][1:]):
        z=raw[idx[a]:idx[b-1]+1]
        if '\n' in z or not 1<=len(clean(z))<=86:return
        fields.append(clean(z))
    for a in spans[1]:
        if '\n' not in raw[idx[a-1]:idx[a]]:return
    return fields

def groups(head):
    h=[tight(v)for v in head]
    if (len(h)<3 or len(set(h))!=len(h)or not re.fullmatch(_NUM,h[0],re.I)
        or any(len(s)>33 or re.search(_SKIP+r'|[%*※]|[~]',s)for s in h)):return
    prices=[i for i,z in enumerate(h)if re.fullmatch(_COST,z)]
    if not prices or prices!=list(range(prices[0],len(h))) or prices[0]<2 or len(prices)>6:return
    names=[i for i in range(1,prices[0])if re.fullmatch(_NAME,h[i])]
    if not names:return
    name=next((i for i in names if h[i].endswith('명')),names[-1])
    return dict(money=prices,name=name)
def grid(passages,layout):
    if not passages or len(passages)>240:return
    if any(p.get(k)for p in passages.values()for k in ('ocr','unreadable_page','extraction_warnings','incomplete_extraction','unresolved_columns','column','ambiguous_panel','table_context','image_only','diagram_context','panel_heading')):return
    ordered=defaultdict(list)
    for k,p in passages.items():
        for s in p['text'].splitlines():
            if tight(s):ordered[p['page']].append((k,s))
    if not ordered or list(ordered)!=list(range(1,len(ordered)+1)):return
    anchors={v['page']:v for v in layout if v.get('kind')=='layout_lines' and v.get('printed_rows')}
    if set(ordered)!=set(anchors)or len({(v['width'],v['height'])for v in anchors.values()})!=1:return
    first=anchors[1]['printed_rows']
    opts=list(primary(first,header_axes(next(iter(passages.values())))))
    if len(opts)!=1:return
    index,axis=opts[0];rows=[];lead=[];headers=[];col={}
    beginnings=defaultdict(Counter)
    for n,anchor in anchors.items():
        for ln in anchor['printed_rows'][(index+1 if n==1 else 0):]:
            q=split(ln,axis)
            if q:
                for j,pos in enumerate(q[0][:-1]):beginnings[j][round(ln['x'][pos],1)]+=1
    origins={k:b.most_common()[0][0]for k,b in beginnings.items()if b.most_common()[0][1]>=max(4,sum(b.values())*.8)}
    for n,sections in ordered.items():
        lines=anchors[n]['printed_rows']
        cur=0;bottom=0
        for j,line in enumerate(lines):
            if cur>=len(sections):return
            key,raw=sections[cur];cur+=1
            if n==1 and j<index:
                zs=tight(raw);t=line['t']
                if t!=zs:
                    # Some PDFs print a right-aligned unit first.
                    if (_UNIT.sub('',t)!=_UNIT.sub('',zs) or _UNIT.findall(t)!=_UNIT.findall(zs)
                        or Counter(t)!=Counter(zs)):return
                if clean(raw)=='' or len(tight(raw))>140 or re.search(_SKIP+r'|[~:%~].*[0-9]',tight(raw)):return
                lead.append(dict(ref=key,quote=raw.strip(),bbox=line['box']))
                continue
            if tight(raw)!=line['t']:
                if cur>=len(sections) or key!=sections[cur][0]:return
                raw+='\n'+sections[cur][1];cur+=1
            if tight(raw)!=line['t'] or line['box'][1]<bottom:return
            bottom=line['box'][3]
            head=(n==1 and j==index)or (j==0 and headers and line['t']==tight(headers[0]['quote']))
            apart=split(line,axis,head,origins)
            if not apart:return
            values=literal(line,raw,apart)
            if not values:return
            item=dict(ref=key,page=n,quote=raw.strip(),bbox=line['box'],fields=values)
            if head:
                if headers and headers[0]['fields']!=values:return
                col=groups(values)
                if not col:return
                headers.append(item);continue
            if not col or values[0]!=str(len(rows)+1) or re.search(_SKIP+r'|[※*%]|[≤≥]',clean(raw)):return
            if not re.search('[가-힣A-Za-z]',values[col['name']]):return
            for i in col['money']:
                s=values[i]
                if not _PRICE.fullmatch(s) or not re.search(r'(?<![\d,])'+re.escape(s)+r'(?![\d,])',raw):return
            rows.append(item)
        if cur!=len(sections):return
    if not 6<=len(rows)<=460 or not lead or not headers:return
    title=clean(lead[0]['quote'])
    if tight(title)!=first[0]['t'] or not re.search('목록|단가표|가격표|요금표|비용표|일람표|품목표|리스트|제품표|비교표|가격안내|가격현황',tight(title)):return
    if not 5<=len(title)<=85:return
    target=re.findall(r'([0-9]{1,4})(?:개|종|건|품목)',tight(title))
    if target and target!=[str(len(rows))]:return
    note=' '.join(s['quote'] for s in lead[1:])
    unit=_UNIT.findall(tight(note))
    if not unit and all(all(v['fields'][i].endswith('원')for i in col['money']) for v in rows):unit=['원']
    if len(unit)!=1 or (unit[0]!='원' and any(v['fields'][i].endswith('원')for i in col['money']for v in rows)):return
    by=Counter()
    if note:
        counts=_UNIT.sub('',tight(note)).strip('•■◦○□※▶●')
        if counts:
            countpairs=[re.fullmatch(r'([가-힣/·]{1,14})(\d{1,4})(?:개|종|건|품목)',s) for s in re.split('[,，]',counts)]
            if not all(countpairs):return
            by={z[1]:int(z[2])for z in countpairs}
            if len(by)!=len(countpairs) or sum(by.values())!=len(rows):return
            if sum(Counter(tight(q['fields'][k])for q in rows)==by for k in range(1,col['money'][0]))!=1:return
    return dict(title=title,lead=lead,headers=headers,columns=col,unit=unit[0],counts=dict(by),entries=rows)

def attach(passages,layout):
    if not any(o.get('printed_rows')for o in layout):return
    try:verified=grid(passages,layout)
    except (TypeError,IndexError,KeyError,ValueError,ArithmeticError):
        return
    if verified:
        next(iter(passages.values()))['priced_index']=verified

def prepare(passages):
    import reading_map as rm
    from progressive import row
    from general_reader import compile_result
    from typed_cells import claim
    raw=next(iter(passages.values())).get('priced_index')
    if not raw:return
    caption=raw['headers'][0];head=caption['fields']
    all_rows=raw['entries'];lead=raw['lead']
    units={};R=[];display={}
    def new(q,kind,text,**attrs):
        ref=q['ref'];k=ref+':listing'+str(len(units))
        units[k]=dict(kind=kind,source=ref,page=passages[ref]['page'],text=text,**attrs)
        return k
    if (not all(a['ref'] in passages and tight(a['quote']) in tight(passages[a['ref']]['text'])for a in lead+raw['headers']+all_rows)
        or {v['ref']for v in lead+raw['headers']+all_rows}!=set(passages)):return
    # A cover or note is never discarded in favour of the search interface.
    # Confirm all source text a second time, after document body filtering.
    for k,v in passages.items():
        if tight(v['text'])!=''.join(tight(t['quote'])for t in sorted((o for o in lead+raw['headers']+all_rows if o['ref']==k),key=lambda o:o['bbox'][1])):return
    for a in lead+raw['headers']:new(a,'section_heading',a['quote'])
    index=raw['columns'];name=head[index['name']]
    for i,a in enumerate(all_rows):
        info=dict(heading='목록에서 찾기',kind='priced_list',fields=list(map(list,zip(head,a['fields']))),position=i)
        k=new(a,'table_row',claim(info),printed_row=a['quote'],catalog_scope=caption['ref'])
        R.append(row([k],info['heading'],claim(info)))
        display[k]=info
    keys=list(units)
    title=rm.title_from([dict(i=1,q=raw['title'])],keys,units)
    if not title:return
    incoming=[]
    if raw['counts']:
        counts=', '.join(z+' '+str(v)+'개'for z,v in raw['counts'].items())
        if not all(str(v)+'개'in tight(''.join(z['quote']for z in lead))for v in raw['counts'].values()):
            counts=clean(_UNIT.sub('',tight(' '.join(z['quote']for z in lead[1:])))).strip('•■◦○□※▶●')
        incoming.append(('내용','종류별로 나누면 '+counts+'예요.'))
    yy=[tight(z)for z in head]
    what='제품 이름' if '제품명'in yy else name
    target=what+('을' if '가'<=what[-1]<='힣' and (ord(what[-1])-0xac00)%28 else '를')
    if any(re.search('개인부담금|본인부담금',z)for z in yy):
        info='먼저 '+target+' 찾으세요. 직접 내는 돈은 본인에게 해당하는 부담금 칸에 있어요.'
        if any(z in ('제품가격','물품가격','가격','상품가격','판매가격')for z in yy):
            info='먼저 '+target+' 찾으세요. 전체 가격과 내가 내는 돈을 따로 볼 수 있어요.'
        incoming.append(('이용 방법',info))
        amounts=[]
        for i in index['money']:
            cell=yy[i]
            z=re.fullmatch('(?:개인|본인)부담금[(（]([^）)]+)[)）]?',cell)
            if z:amounts.append(z[1])
        if len(amounts)>=2 and set(amounts)<=set(['일반','기초수급차상위','기초생활수급자','수급자','기초수급자','차상위','차상위계층','우대','일반인']):
            labels=[{'기초수급차상위':'기초생활수급자 또는 차상위계층'}.get(x,x)for x in amounts]
            caption_out='내가 내는 돈은 '+', '.join(labels)+' 중 어디에 해당하는지에 따라 달라요.'
            if len(labels)==2 and '일반' in labels:
                alt=next(v for v in labels if v!='일반')
                caption_out=alt+'이 낼 돈과 일반 이용자가 낼 돈이 따로 적혀 있어요.'
            incoming.append(('비용',caption_out))
    else:incoming.append(('이용 방법',name+' 칸에서 원하는 항목을 찾고 같은 줄에서 금액을 확인하세요.'))
    if '내구연한'in yy:
        incoming.append(('기간','내구연한은 물건을 얼마 동안 쓸 수 있는지 정해 놓은 기간이에요.'))
    accepted=[]
    for role,t in incoming:
        # Only the relevant count or heading, not all head matter.
        support=([dict(i=1+j,q=a['quote'])for j,a in enumerate(lead) if j>0] if role=='내용' else
             [dict(i=1+len(lead),q=('내구연한' if role=='기간' and '내구연한'in yy else caption['quote']))])
        z,errors=rm.inspect(dict(role=role,t=t,support=support),keys,units)
        if not z or errors:return
        accepted.append(dict(z,review='printed_columns'))
    guide=dict(version=1,title=title,lines=accepted,purpose='열람',rejected=[],
               counts=dict(proposed=0,added=len(accepted),accepted=len(accepted),rejected=0),basis='printed_price_columns',seconds=0)
    result=compile_result(raw['title'],R,units,passages)
    if result['unit_issues'] or result['coverage']['flagged_count']:return
    for item in result['items']:
        for c in item['clauses']:
            if len(c.get('fact_ids',[]))!=1:return
            k=c['fact_ids'][0]
            if k not in display or c['text']!=claim(display[k]):return
            c['direct_sources']=[units[k]['source']]
            c['typed_fields']=display[k]
    result['meaning_plan']=dict(purpose='열람',version='printed_price_columns',stage_seconds={},local_uses=len(R),hints=0,meaning_verified=False)
    result['semantic_review']=dict(status='mechanical_only',columns=len(head),rows=len(R),method='physical_position_and_literal')
    return units,result,guide
