"""Keep a printed k-of-n predicate and the options that it quantifies together.

Project only physically nested, numbered rows with a second, identical
transcription inside the containing cell. An unproved, truncated, conflicting
or discontiguous set must never be converted into a set of eligibility rules.
"""
from collections import defaultdict
from math import isfinite
import re

def compact(t):return ''.join(t.split())
def clean(t):return ' '.join(t.split())

_COUNT=re.compile(r'(?P<when>.{0,72}?)(?:다음|아래|하기)(?:의)?\s*(?:(?P<n>[1-9]\d?)\s*(?:가지|개|개\s*항목)(?:의)?\s*)?(?:조건|항목|기준|요건|사항)\s*(?:중|가운데)(?:에서)?\s*(?P<k>[1-9]\d?|한|두|세|네|다섯)\s*(?:가지|개|항목|개\s*항목)\s*이상(?:을|에)?\s*(?:만족|충족|해당)(?:해야\s*(?:함|합니다)|할\s*것|하여야\s*(?:함|합니다))?[.]?')
_FORBID=re.compile('제외|예외|불가|해당없|하지않|선택불가|가점|추가점|우대|최대|아래와같|경우|일때|할시|또는|하나만|안되|아닐|안될|예시|미충족|이하|미만|초과|[^가-힣]미달')
def parse(cell,columns,rows):
    """Require the exact ordered cell stream including every value, sign and unit."""
    parts=[clean(t)for t in cell.splitlines()if t.strip()]
    topic=''
    if parts and re.fullmatch(r'<[^<>]{1,24}>|\[[^\[\]]{1,24}\]',parts[0]):
        topic=parts.pop(0)[1:-1].strip()
    if not parts:return
    head=_COUNT.fullmatch(parts.pop(0))
    if not head or _FORBID.search(compact(head[0]+topic)):return
    n=int(head['n']or len(rows))
    k=int(head['k']) if head['k'].isdigit() else 1+('한','두','세','네','다섯').index(head['k'])
    when=head['when'].strip()
    if when and not re.search(r'기준(?:으로)?$|에\s*따라$|에서$',when):return
    if not 1<=k<=n==len(rows)<=20 or n<2:return
    if compact(''.join(parts))!=compact(''.join(columns)+''.join(''.join(r)for r in rows)):return
    return topic,when,k

def contains(a,b):
    if any(not isinstance(v,(list,tuple)) or len(v)!=4 or not all(type(f)in(int,float)and isfinite(f)for f in v) for v in [a,b]):return False
    return a[0]<b[0]<b[2]<a[2]and a[1]<b[1]<b[3]<a[3]

def collect(units,passages):
    by_page=defaultdict(list)
    for key,u in units.items():
        if u.get('kind')!='table_row' or any(u.get(x)for x in('ocr','source_quality','parent_id','unresolved_columns','matrix_heading')):continue
        ref=u.get('source')
        p=passages.get(ref) or {}
        if not p.get('page') or u.get('page')!=p['page'] or any(p.get(x)for x in('ocr','unreadable_page','unresolved_columns','incomplete_extraction','extraction_warnings','ambiguous_panel')):continue
        m=re.fullmatch(re.escape(ref)+r':t(\d+)r(\d+)',key)
        if not m:continue
        i,j=map(int,m.groups())
        tables=p.get('table_context',[])
        if i>=len(tables):continue
        t=tables[i]
        if t.get('page')!=p['page']or j>=len(t.get('rows',[])) or not t.get('bbox'):continue
        cell=u.get('table_cells')or{}
        if t['rows'][j]!=cell.get('cells') or t.get('columns')!=cell.get('columns'):continue
        if len(t['columns'])!=len(t['rows'][j])or not all(isinstance(z,str)for z in t['columns']+t['rows'][j]):continue
        if compact(''.join(a+':'+b for a,b in zip(t['columns'],t['rows'][j])))!=compact(u['text']):continue
        by_page[u['page']].append((key,t,j))
    groups=[]
    for entries in by_page.values():
        index={key for key,_,_ in entries}
        for first,child,r in entries:
            if r or child.get('method')!='pdf_coordinates_and_full_width_row_boundaries':continue
            cols=child['columns'];rows=child['rows']
            if not 2<=len(rows)<=20 or len(cols)!=3 or compact(cols[0])not in('순번','연번','번호','No','No.','NO','NO.'):continue
            if not all(re.fullmatch(r'(?:구분|항목|요건|기준|조건|내용|세부내용|심사항목|지표|지표명|항목명|기준값|분류|평가항목|점검항목|해당여부|세부기준|인정기준)',compact(z))for z in cols[1:]):continue
            child_ids=[first[:-1]+str(j)for j in range(len(rows))]
            if not set(child_ids)<=index or not all(units[k]['source']==units[first]['source']for k in child_ids):continue
            if any(compact(row[0])!=str(j+1)or any(not clean(z)or len(clean(z))>105 or re.search(r'\[표시 없음\]|동일|이상\s*(?:만족|충족)|이하\s*(?:만족|충족)|〃|위와 같',z)for z in row[1:])for j,row in enumerate(rows)):continue
            owners=[]
            for parent,t,j in entries:
                if not contains(t['bbox'],child['bbox']):continue
                for z in t['rows'][j]:
                    if found:=parse(z,cols,rows):owners.append((parent,found))
            if len(owners)==1:
                root,(topic,when,k)=owners[0]
                groups.append(dict(root=root,children=child_ids,minimum=k,topic=topic,when=when,
                   rows=[[clean(x),clean(y)]for _,x,y in rows],columns=[clean(x)for x in cols[1:]]))
    return groups

def signed_value(s):
    """Read 'not negative' as >= 0, never as > 0. No inferred currency."""
    m=re.fullmatch(r'([가-힣]{2,20})(?:이|가)\s*(?:\([-−]\)|음수|마이너스)(?:가|이)?\s*(?:아닐\s*것|아니어야\s*함)',s)
    if not m:return s
    from ko_particles import particle
    return m[1]+particle(m[1],'이')+' 0이거나 0보다 큰 경우'

def render(g):
    from ko_particles import particle
    when=g['when']
    if when.endswith('기준'):
        noun=when[:-2].rstrip()
        if noun.endswith('재무제표'):
            when=noun+'에서 재산과 빚, 수입과 지출 등을 확인해요.'
        elif noun:when=noun+particle(noun,'을')+' 기준으로'
    n=len(g['rows']);k=g['minimum']
    lead=(when+' ' if when else '')+f'아래 {n}가지 중 {k}가지 이상에 해당해야 해요.'
    if n==k:lead=(when+' ' if when else '')+f'아래 {n}가지에 모두 해당해야 해요.'
    rows=[[x,signed_value(y)]for x,y in g['rows']]
    return lead,rows

def attach(result,lines,units,keys,core):
    index={k:i for i,k in enumerate(keys,1)}
    for g in collect(units,result['passages']):
        ids=[g['root'],*g['children']]
        if not set(ids)<=index.keys():continue
        # Rebind every row through the normal quote resolver, including the parent.
        spans=core.original_spans([dict(i=index[k],q=units[k]['text']) for k in ids],keys,units)
        if [s['id']for s in spans]!=ids or not all(compact(s['quote'])==compact(units[k]['text'])for k,s in zip(ids,spans)):continue
        lead,rows=render(g)
        parts=[x+" — "+y for x,y in rows]
        head=lead
        body='. '.join(parts)+'.'
        text=head+' '+body
        record=dict(role='조건',subject=g['topic'],text=text,spans=spans,minimum=g['minimum'],
                    display_table=dict(before=head,passage=body,after='',kind='amounts',columns=g['columns'],
                                       rows=[dict(id=k,cells=r)for k,r in zip(g['children'],rows)]))

        # Replace ONLY wholly projected child claims. Do not merge cross-referenced
        # clauses, parallel options or side conditions in another column.
        def child(ls):return bool(ls)and set(ls)<=set(g['children'])
        lines[:]=[line for line in lines if not child([s['id']for s in line.get('spans',[])]) and not
                  (line.get('minimum')and [s['id']for s in line.get('spans',[])]==ids)]
        pos=next((i+1 for i in range(min(5,len(lines))-1,-1,-1)if lines[i]['role']in ('대상','조건')),min(2,len(lines)))
        lines.insert(pos,record)
        items=result.get('items',[])
        if not items:continue
        where=None
        for i,item in enumerate(items):
            kept=[]
            for c in item.get('clauses',[]):
                if child(c.get('fact_ids'))or c.get('threshold_root')==g['root']:
                    if where is None:where=i
                else:kept.append(c)
            item['clauses']=kept
        if where is None:
            where=next((i+1 for i,t in enumerate(items) if any(units[ids[0]]['source']in c.get('sources',[])for c in t.get('clauses',[]))),0)
        refs=list(dict.fromkeys(s['ref']for s in spans))
        section=dict(group='threshold-'+g['root'],heading=g['topic'] or '함께 살펴볼 조건',scope='',topic='document',icon='info')
        section['clauses']=[dict(kind='조건',text=lead,details=parts,relation='plain',sources=refs,wording_references=[],
           fact_ids=ids,context_ids=[],scope='',unit_evidence='\n'.join(s['quote']for s in spans),direct_sources=refs,
           reading_structure=dict(lead=lead,details=parts,relation='plain'),source_facts=[],state='generated',
           checks=[],reading_notes=[],language_edits=[],readability_checks=[],threshold_root=g['root'])]
        items.insert(where,section)
        result['items']=[item for item in items if item.get('clauses')]
        result.setdefault('threshold_record',[]).append(g)
