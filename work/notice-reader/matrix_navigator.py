"""An index for repeated rectangular tables, generated from their physical
column paths, never from a model's inference about missing amounts.
No eligibility rule or default plan is inferred from the first table.
"""
from collections import defaultdict
import re
def trim(s):return ' '.join(s.split())
def tight(s):return ''.join(s.split())
def identify(units,passages,typed):
    if len(typed)<6 or not all(x['kind']=='matrix' for x in typed.values()):return
    if any(q.get('unresolved_columns') or q.get('source_quality') or q.get('parent_id') or q.get('diagram_context') for q in units.values()):return
    remaining=[k for k in units if k not in typed]
    if len(remaining)!=1 or remaining[0]!=next(iter(units)):return
    k=remaining[0];head=units[k];title=trim(head['text'])
    if (head['page']!=1 or len(title)>99 or not re.fullmatch(r'[〔【「〈\[(]?[A-Za-z0-9가-힣.,·% /()~\-\[\]]{4,88}(?:기준|기준표|기준액|부담금|비교표|금액표|요금표|조견표|금액|산정표|단가표|대조표|일람표|구분표)[〕】」〉\])]?$',title)
        or re.search('해야|이내|제외|미만|예외|대상자|공고|다만|까지|문의|이상|이하|~|신청서|용도|※',title)):return
    if any(p.get(k) for p in passages.values() for k in ('ocr','incomplete_extraction','extraction_warnings','ambiguous_panel','unreadable_page','unresolved_columns')):return
    if set(passages)!={q['source'] for q in units.values()}:return
    groups=defaultdict(list)
    for key in typed:
        m=re.fullmatch('(.+:t[0-9]+)r([0-9]+)',key)
        if not m:return
        groups[m[1]].append(key)
    if not 2<=len(groups)<=20:return
    starts=[rows[0] for rows in groups.values()]
    base=typed[starts[0]]['paths']
    if len(base)<3 or len(base[0])!=1 or len(base[1])>2 or len(base)>9:return
    if not all(1<=len(v)<=2 and not re.search('[:：]|제외|무효|조건|이전|변경|해당자|기한|종료|시작|소급|이상|이하|미만|초과',v[-1])for v in base):return
    if not all(len(v)==2 for v in base[2:]) or len({v[0] for v in base[2:]})!=1:return
    if len({tight(v[-1]) for v in base})!=len(base):return
    if len(base[0][0])>17 or len(base[2][0])>25:return
    # It is only valid to share a control if the labels and the set/order
    # of first-column keys match exactly in every physical panel.
    rowkeys=[typed[j]['fields'][0][1] for j in groups[next(iter(groups))]]
    if '빈칸'in rowkeys or len(set(rowkeys))!=len(rowkeys):return
    variable=[]
    for owner,group in groups.items():
        if [typed[j]['fields'][0][1]for j in group]!=rowkeys:return
        paths=typed[group[0]]['paths']
        if any(typed[j]['paths']!=paths for j in group) or paths[:1]+paths[2:]!=base[:1]+base[2:]:return
        if [int(j.split('r')[-1]) for j in group]!=list(range(len(group))):return
        # No programme identifiers, currencies, durations or qualifications
        # are inferred from measurements. Accept a printed percentage header.
        m=re.fullmatch(r'([^0-9%]{0,10}(?:(?:\d\d)?\d\d년)?[^0-9%]{1,23}?)\s*(\d{1,3}(?:[.]\d{1,2})?%)',trim(' '.join(paths[1])))
        if not m:return
        variable.append((m[1].strip(),m[2]))
    if len(set(v[0]for v in variable))!=1 or len(set(v[1]for v in variable))!=len(variable):return
    return dict(title_id=k,title=title,headers=base,indicator=variable[0][0],starts=starts)
def prime(units,passages):
    from typed_cells import plan
    if not any(t.get('method')=='physical_numeric_bands'for p in passages.values()for t in p.get('table_context',[])):return
    match=identify(units,passages,plan(units,passages))
    if match:units[match['title_id']]['matrix_header']=match
def to_guide(units,keys,core):
    if not keys:return
    nav=units[keys[0]].get('matrix_header')
    if not nav or not all(k in units and k in keys for k in nav['starts']):return
    labels=nav['headers'];title=core.title_from([dict(i=1,q=nav['title'])],keys,units)
    if not title:return
    axis=labels[0][0]
    name=nav['indicator']
    vals=[v[-1] for v in labels[2:]]
    col=re.sub(r'\s*[(](?:단위[ :：]*)?(원|천원|만원|만 원)[)]\s*$','',labels[2][0])
    if len(col)<2 or sum(map(len,vals))>72:return
    # The first anchor of each physical panel exposes its complete printed
    # header, not just a random set of sample amounts. No values are copied.
    refs=[dict(i=keys.index(k)+1,q=units[k]['text'])for k in nav['starts']]
    caption=re.sub(r'^\d{2,4}년\s*','',name)
    if not caption:return
    what={'가구원수':'가구에 몇 명이 있는지','세대원수':'세대에 몇 명이 있는지','인원수':'몇 명인지'}.get(tight(axis))
    if not what:what='어느 '+axis+'에 해당하는지'
    first=f'먼저 {what} 확인하세요. {caption} 비율이 몇 %인지에 따라 보는 표가 달라요.'
    second='표에서 '+axis+' 칸을 먼저 찾으세요. '+', '.join(vals)+' 중 본인에게 맞는 칸을 보면 같은 줄에 '+col+' 금액이 있어요.'
    if '보험료' in col and '본인부담금'in tight(col):
        second=', '.join(vals)+' 중 본인에게 맞는 칸을 보세요. 같은 줄에 적힌 '+col.split('본인')[0].strip()+' 기준 금액을 확인하세요.'
    res=[]
    for role,t in [('이용 방법',first),('비용',second)]:
        checked,errors=core.inspect(dict(role=role,t=t,support=refs),keys,units)
        if not checked or errors:return
        res.append(dict(checked,review='physical_headers',axis=axis))
    return dict(version=1,title=title,lines=res,purpose='열람',rejected=[],
                counts=dict(proposed=0,added=2,accepted=2,rejected=0),basis='printed_headers')

# A single-page comparison table. Preserve every row, label and link.
# It has already passed the reader's physical-cell and type checks. We
# independently compare this projection with the actual component cells.
_NUMERIC=re.compile(r'(?:[-+−]?(?:[0-9,]+)(?:\.[0-9]+)?(?:[백천만억]?[원명건일개월매주석개호%㎡인실장회팀대점곳]?)|[-–—−―－])')
_TAG=re.compile(r'\(\s*단위\s*[:：]\s*([백천만억]?\s*원|명|건|개|%|점|호)\s*\)|단위\s*[:：]\s*([백천만억]?\s*원|명|건|개|%|점|호)(?![가-힣,·/%])')
def reference(result,units,lines):
    # Unexpected cached table payloads keep the existing guide unchanged.
    try:return _reference(result,units,lines)
    except (AttributeError,TypeError,ValueError,IndexError,KeyError):return None

def _reference(result,units,lines):
    if not lines or len(lines)>65 or any(x.get('when_needed') or x.get('subject_title')or x.get('subject')or x.get('programmes')for x in lines):return
    tables=[(ref,p,i,t)for ref,p in result.get('passages',{}).items()for i,t in enumerate(p.get('table_context',[]))]
    if len(tables)!=1:return
    ref,p,i,t=tables[0]
    if t.get('method')not in ('merged_cell_rectangles_and_header_paths','physical_numeric_bands'):return
    if any(v.get(flag) for v in result['passages'].values() for flag in ('incomplete_extraction','unresolved_columns','ocr','unreadable_page','ambiguous_panel','extraction_warnings')):return
    if any(x.get('page')!=t.get('page')or x.get('source_quality')or x.get('unresolved_columns')or x.get('diagram_context')or x.get('parent_id') for x in units.values()):return
    cols=[trim(s)for s in t.get('columns')or[]]
    rows=t.get('rows')or[]
    if not 3<=len(cols)<=7 or len(set(map(tight,cols)))!=len(cols)or any(not c or len(c)>37 for c in cols):return
    if not 3<=len(rows)<=45 or len(t.get('cell_boxes',[]))!=len(rows)or not all(len(r)==len(cols) for r in rows):return
    if not all(len(x)==len(cols)and all(len(v or [])==4 for v in x) for x in t['cell_boxes']):return
    ids=[f'{ref}:t{i}r{j}'for j in range(len(rows))]
    if any(k not in units or units[k]['source']!=ref for k in ids):return
    other=[u['text']for k,u in units.items()if k not in ids]
    if sum(map(len,other))>450 or len(other)>7 or any(u.get('table_cells')for k,u in units.items()if k not in ids):return
    def num(i):return all(_NUMERIC.fullmatch(tight(row[i]))and len(trim(row[i]))<=15 for row in rows)
    start=len(cols)
    while start>1 and num(start-1):start-=1
    if not 1<=start<=3 or not 2<=len(cols)-start<=4:return
    index={}; order=[]
    for item in result.get('items')or[]:
        for c in item.get('clauses',[]):
            facts=c.get('fact_ids')or[]
            if not set(facts).intersection(ids):continue
            if (len(facts)!=1 or c.get('state')!='generated' or c.get('checks')or c.get('context_ids')or
                 any(c.get(a)for a in ('missing_explanation','meaning_uncertainty','coverage_warning','verification_failed','linked_rule','uncertain'))):return
            k=facts[0]
            if k in index or c.get('direct_sources')!=[ref]or c.get('sources')!=[ref]:return
            typed=c.get('typed_fields') or {}
            if typed.get('kind')!='matrix':return
            index[k]=typed['fields'];order.append(k)
    if ids!=order:return
    # Each compound key identifies one complete row.
    records=[];keys=set()
    for k,row in zip(ids,rows):
        cells=[trim(x)for x in row]
        if any(not x or len(x)>49 or '표시 없음'in x for x in cells):return
        z=tuple(map(tight,cells[:start]))
        if z in keys:return
        keys.add(z)
        u=units[k];tab=u.get('table_cells')or{}
        if tab.get('cells')!=row or [trim(s) for s in tab.get('columns',[])]!=cols:return
        if [[trim(a),trim(b)]for a,b in index[k]]!=[list(pair)for pair in zip(cols,cells)]:return
        if tight(u['text'])!=tight(''.join(a+':'+b for a,b in zip(cols,cells))):return
        records.append(dict(id=k,cells=cells,quote=u['text']))
    # Only a literal transcription with one identical, complete table
    # span can be replaced in the UI. Keep explanations and qualifications.
    replace=[]
    for j,item in enumerate(lines):
        spans=item.get('spans')or[]
        if len(spans)!=1 or spans[0]['id'] not in ids or set(item)-{'text','role','spans','editor_verified','reviewed_role'}:continue
        r=records[ids.index(spans[0]['id'])]
        if (item['role']in ('내용','금액','비용','조건','대상') and tight(spans[0]['quote'])==tight(r['quote']) and
           tight(item['text'])==tight(''.join(a+b for a,b in zip(cols,r['cells'])))):replace.append(j)
    if len(lines)-len(replace)>6 or len(lines)==len(replace):return
    unit=None
    head=[(k,u['text'])for k,u in units.items()if k not in ids and u['source']==ref]
    tags=[(k,s,m[1]or m[2])for k,s in head for m in _TAG.finditer(s)]
    if len(tags)==1:
        k,s,v=tags[0]
        if (tight(s)in tight(p['text']) and len(s)<110 and not re.search('[,·/;]',s[s.find('단위'):])and
            not any(re.search(r'[가-힣%]',tight(x)) for r in rows for x in r[start:])):
            unit=dict(id=k,quote=s,label=trim(v))
    return dict(columns=cols,records=records,replace=replace,number_start=start,ref=ref,page=t['page'],unit=unit)
