"""Reconcile a vertical band of fees or aid with numbered programmes.

Only literal PDF paint and text are used. A page with free-standing numeric
icons, pictures, ambiguous baselines, broken list ownership, or no paired
horizontal rules cannot qualify. We never assign a price by proximity.
"""
from __future__ import annotations
import re
from collections import Counter, defaultdict

_STEPS=('①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳','❶❷❸❹❺❻❼❽❾❿','➊➋➌➍➎➏➐➑➒➓')
_HEAD=re.compile('^(['+''.join(_STEPS)+r'])\s*([가-힣A-Za-z0-9 &/·ㆍ()\-]{2,40})$')
_RATE=re.compile(r'((?:1)?[가-힣]{1,6}당)최대([1-9][\d,]{0,8}(?:[.]\d+)?)(천|만|백만|천만|억)?원(한도|이내|지원)?')
def flat(x):return ''.join(x.split())
def clean(x):return ' '.join(x.split())
def panel_shapes(page,lines):
    # A column only counts if two or more distinct boxes share its edges.
    h=float(page.height);w=float(page.width)
    if not 7<=len(lines)<=110 or not any(_HEAD.fullmatch(s['text']) for s in lines):return
    if len(getattr(page,'images',[]))>0:return
    borders=[x for x in page.edges if x['orientation']=='h' and x['x1']-x['x0']>.34*w]
    if not 2<=len(borders)<=110:return
    rects=[(a['x0'],a['top'],a['x1'],a['bottom'])for a in [*page.rects,*page.curves]
        if a.get('fill') and a['x0']>=0 and a['x1']<.41*w and .08*w<a['x1']-a['x0']<.36*w and a['bottom']-a['top']>.078*h]
    if not 2<=len(rects)<=10:return
    rects.sort(key=lambda r:r[1])
    x,_,edge,_=rects[0]
    if any(abs(l-x)>.004*w or abs(r-edge)>.004*w for l,y,r,b in rects):return
    if any(a[3]>b[1]for a,b in zip(rects,rects[1:])):return
    series=[];order=[];key=None;outputs=[];taken=0
    for l,y,r,b in rects:
        num=[];labels=[];body=[]
        for seg in lines:
            bx,by,ex,ey=seg['bbox']
            if ey<y or by>b:continue
            if by<y-.001*h or ey>b+.001*h:return
            if bx>=l and ex<=r:
                num.append(seg);continue
            if bx<=r+.008*w:return
            if m:=_HEAD.fullmatch(seg['text']):
                token=m[1];letter=next(s for s in _STEPS if token in s)
                if key and key!=letter:return
                key=letter;order.append(letter.index(token))
                if not .008*w<bx-r<.125*w:return
                if not any(r<e['x0'] and abs(e['x0']-bx)<=.024*w and ex<=e['x1']+.005*w and -.002*h<=by-e['top']<=.045*h for e in borders):return
                if re.search(r'예시|예외|추가|초과|제외|필수|대상자|입력|[0-9]원',flat(m[2])):return
                labels.append(seg)
            body.append(seg)
        if not labels or min(q['bbox'][1]for q in body)!=labels[0]['bbox'][1]:return
        if any(abs(q['bbox'][0]-labels[0]['bbox'][0])>.012*w for q in labels):return
        if labels[0]['bbox'][1]-y>.064*h or not 2<=len(num)<=8:return
        num.sort(key=lambda o:(o['bbox'][1],o['bbox'][0]))
        band=flat(''.join(q['text']for q in num));match=_RATE.fullmatch(band)
        if not match:return
        currency=match[2]+(match[3]or '')+'원'
        if ','in currency and not re.fullmatch(r'\d{1,3}(?:,\d{3})+(?:\.\d+)?',match[2]):return
        series.append(match[1]);taken+=len(num)+len(body)
        outputs.append(dict(rate=band,scale=match[1],amount=currency,left=num,box=[l,y,r,b],heads=[q['text']for q in labels],body=body))
    if (taken!=len(lines) or order!=list(range(len(order)))or len(set(series))!=1 or
        len({x['amount']for x in outputs})!=len(outputs) or len(order)<=len(outputs)):return
    if len(set(flat(_HEAD.fullmatch(q)[2])for r in outputs for q in r['heads']))!=len(order):return
    return outputs

def align(qs,bands):
    """Preserve every original character. The left and right strings have
    to match Poppler as two independent sub-sequences, heading by heading.
    Even a single footnote outside the shapes cancels this projection."""
    cursor=0;changes={}
    if len(qs)!=sum(len(r['heads'])for r in bands):return
    for g in bands:
        members=qs[cursor:cursor+len(g['heads'])];cursor+=len(members)
        labels=[m[0]for m in members];column=[]
        for n,(k,u)in enumerate(members):
            if any(u.get(f)for f in ('column','unresolved_columns','ocr','extraction_warnings','incomplete_extraction','unreadable_page','layout_cells','table_context','diagram_context','article')):return
            rows=[]
            for ln in u['text'].splitlines():
                rest=ln.strip();left=flat(rest)
                if n==0 and left and len(flat(''.join(column)))<len(g['rate']):
                    # Poppler keeps physical white space between columns.
                    first=re.split(r'\s{2,}',rest,maxsplit=1)
                    txt=flat(first[0])
                    if g['rate'].startswith(flat(''.join(column))+txt):
                        column.append(first[0]);rest=first[-1]if len(first)>1 else ''
                if rest:rows.append(rest.strip())
            heading=g['heads'][n]
            if len(rows)<2 or flat(rows[0])!=flat(heading):return
            if n==0 and flat(''.join(column))!=g['rate']:return
            a=g['heads'][n];b=g['heads'][n+1]if n+1<len(g['heads'])else None
            evidence=g['body'];cuts=[j for j,q in enumerate(evidence)if q['text']in (a,b)]
            body=evidence[cuts[0]:(cuts[1]if b else None)]
            if flat(''.join(o['text']for o in body))!=flat(''.join(rows)):return
            if n==0:rows.insert(1,' '.join(column))
            text='\n'.join(rows)
            if Counter(flat(text))!=Counter(flat(u['text'])):return
            descriptor=dict(owner=labels[0],members=labels,heads=g['heads'],heading=heading,
                 scope=g['scale'],amount=g['amount'],bbox=g['box'],rate=g['rate'])
            changes[k]=dict(u,text=text,printed_order=u['text'],measure_band=descriptor,
                layout_evidence=[*(g['left'] if not n else []),*body])
    return changes
def attach_columns(passages,layout):
    by=defaultdict(list)
    for k,u in passages.items():by[u['page']].append((k,u))
    for o in layout:
        if o.get('kind')=='layout_lines' and o.get('amount_panels') and o['page']in by:
            projection=align(by[o['page']],o['amount_panels'])
            if projection:passages.update(projection)

def bind(units,passages):
    refs=defaultdict(list)
    for k,v in units.items():
        if not v.get('parent_id') and v.get('source')in passages and passages[v['source']].get('measure_band'):
            refs[v['source']].append(k)
    for ref,ids in refs.items():
        d=passages[ref]['measure_band']
        if ref!=d['owner']:continue
        matches=[i for i in ids if d['rate']in flat(units[i]['text'])]
        if len(matches)!=1:continue
        entries={};extras=[];unsafe=False
        for target,h in zip(d['members'],d['heads']):
            keys=refs.get(target,[])
            if not keys or any(units[k].get('source_quality')or units[k].get('unresolved_columns')for k in keys):
                unsafe=True;break
            head=[k for k in keys if flat(h)in flat(units[k]['text'])]
            if len(head)!=1:unsafe=True;break
            entries[head[0]]=clean(_HEAD.fullmatch(h)[2])
            for k in keys:
                u=units[k]
                if u.get('inline_amount'):extras.append(k)
                elif k not in matches and re.search(r'\d[\d,]*(?:만|천|억)?원',flat(u['text'])):unsafe=True
        if unsafe:continue
        scope=dict(owner=matches[0],titles=entries,notes=extras,rate=d['rate'],amount=d['amount'],scope=d['scope'])
        for target in d['members']:
            for k in refs[target]:units[k]['printed_scope']=scope

def guidance(units,index,active):
    out=[]
    for k,u in units.items():
        d=u.get('printed_scope')
        if not d or d['owner']!=k or not any(t in active for t in d['titles']):continue
        if not index.get(k)or any(not index.get(v)for v in [*d['titles'],*d['notes']]):continue
        out.append(dict(rate=index[k],titles=[index[j] for j in d['titles']],within=[index[j]for j in d['notes']]))
    return out

def _money(t):
    return [a.replace(',','')for a in re.findall(r'(?<![\d,])\d[\d,]*(?:[.]\d+)?(?:천|만|백만|천만|억)?원(?!서|문|본)',flat(t))]
def _stem(t):return re.sub(r'[\sㆍ·,및]', '', t)
def _sentences(t):return re.split(r'(?<=[.요다])[ \n]+(?=[가-힣A-Z])|[\n]',t)
def _named(s,titles):
    return [k for k,v in titles.items()if _stem(v)in _stem(s)]
def errors(ids,units,t,guide=False):
    if '원'not in t:return []
    checks={v['owner']:v for k in ids if (v:=units.get(k,{}).get('printed_scope'))}
    errors=[]
    for rate in checks.values():
        titles=rate['titles']
        if len(titles)<2:continue
        amount=rate['amount'].replace(',','')
        for s in _sentences(t):
            numbers=_money(s)
            if not numbers or not _named(s,titles):continue
            if not re.search('한도|최대|까지|지원|금액',s):continue
            if amount in numbers and rate['owner']not in ids:
                errors.append('여러 항목에 걸친 한도가 적힌 줄을 근거에 함께 연결하세요.')
            notes=[units[n].get('inline_amount')for n in rate['notes'] if n in units]
            allowed={amount}
            for note in notes:
                if note and _stem(note['target'])in _stem(s):allowed.add(note['amount'])
            # Mixed clauses may contain another programme with a different
            # sum. Do not use that other sum as evidence for this title.
            for other in checks.values():
                if other!=rate and _named(s,other['titles']):allowed.add(other['amount'].replace(',',''))
            if len(numbers)==1 and numbers[0]not in allowed:
                errors.append('이 분야에 공통인 한도와 일부 항목의 추가 한도가 달라요. 각 금액과 적용 대상을 한 문장씩 구분하세요.')
            if len(numbers)==1 and numbers[0]!=amount and len(_named(s,titles))>1:
                errors.append('특정 품목 옆에만 쓰인 금액을 여러 분야 전체의 금액으로 안내하지 마세요.')
    return list(dict.fromkeys(errors))
def pretty(m):return re.sub(r'([천만억])원$',r'\1 원',m)

def checked_offer(d,keys,units,core):
    """Only combine fully printed scope labels and complete inline notes.
    No inferred minimum, unit count or eligibility. The normal semantic
    gate checks the entire offer, even though its source is deterministic."""
    if any(k not in units or k not in keys for k in [d['owner'],*d['titles'],*d['notes']]):return
    unit=d['scope']
    if not re.fullmatch('(?:1)?(?:인|개|업체|사업자|기업|세대|가구|명|팀|건|점포|매장|작품|대|개소|곳|가정|회원|단체|기관)당',unit):return
    sign={'1인당':'한 사람당','인당':'한 사람당','업체당':'한 업체당','1개당':'한 개당','세대당':'한 세대당','팀당':'한 팀당','건당':'한 건당','가구당':'한 가구당'}.get(unit,unit)
    items=', '.join(d['titles'].values())
    if flat(d['rate'])not in flat(units[d['owner']]['text']) or len(items)>100:return
    support=[dict(i=keys.index(k)+1,q=units[k]['text'])for k in dict.fromkeys([d['owner'],*d['titles']])]
    phrase=items+'의 한도는 '+sign+' 최대 '+pretty(d['amount'])+'이에요.'
    for k in d['notes']:
        a=units[k].get('inline_amount')
        if not a or flat(a['note'])not in flat(units[k]['text']):return
        if not re.fullmatch(r'(?:※|＊|[*])최대[\d,.]+(?:백만|천만|만|천|억)?원지원',flat(a['note'])):return
        if len(a['subject'])>58:return
        phrase+=' 단, '+a['subject']+'에는 최대 '+pretty(a['amount'])+'을 지원해요.'
        support.append(dict(i=keys.index(k)+1,q=units[k]['text']))
    if len(phrase)>260:return
    verified,err=core.inspect(dict(role='지원 내용',t=phrase,support=support),keys,units)
    if not err and verified:return verified
def attach(units,keys,lines,core):
    # A common allowance spanning several titles may otherwise be read as
    # applying only to the first. Keep all separately stated restrictions.
    groups=[u['printed_scope'] for k,u in units.items()if u.get('printed_scope',{}).get('owner')==k]
    if not (groups and lines):return
    for d in groups:
        titles=d['titles']
        if len(titles)<2:continue
        positions=[i for i,l in enumerate(lines)if any(units[q['id']].get('printed_scope',{}).get('owner')==d['owner']for q in l['spans'])]
        if not positions:continue
        amount=d['amount'].replace(',','')
        shown=[s for i in positions if not lines[i].get('when_needed')for s in _sentences(lines[i]['text']) if _money(s)==[amount]]
        covered={k for s in shown for k in _named(s,titles)}
        if covered==set(titles)and all(any(any(q['id']==k for q in lines[i]['spans'])and
            units[k]['inline_amount']['amount']in _money(lines[i]['text']) and
            units[k]['inline_amount']['target']in flat(lines[i]['text'])for i in positions)for k in d['notes']):continue
        line=checked_offer(d,keys,units,core)
        if not line:continue
        line['review']='printed_amount_band'
        lines.insert(positions[0],line)
