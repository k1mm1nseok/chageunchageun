"""Numbered conditions and the *different subsets* required by a later grid.
Trace both the definition and the reference. Similar column names,
an adjacent table, or the same numerals on their own are not a link.
"""
from collections import defaultdict,Counter
import re
_NUM='①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
_ID=re.compile('['+_NUM+']')
_CONDITION=re.compile('자격|구비|서류|요건|조건|기준|준비|갖출|항목')
_RANGE=re.compile('(['+_NUM+'])[~∼～―–-](['+_NUM+'])')
def flat(t):return ''.join(t.split())
def parse(t):
    def expand(m):
        i=_NUM.index(m[1]);j=_NUM.index(m[2])
        return _NUM[i:j+1] if j>i else '?'
    head=re.split(r'(?:(?:이상|모두|전부)?충족|만족|구비|제출|해당|필요|요구|\n)',t,1)[0]
    s=_RANGE.sub(expand,flat(head))
    if not re.fullmatch('['+_NUM+'및과와+ㆍ·,，/]+(?:모두|전부)?',s):return ''
    nums=''.join(_ID.findall(s))
    if len(set(nums))!=len(nums):return ''
    return nums

def unpack(s):
    ms=list(_ID.finditer(s))
    if not 2<=len(ms)<=16 or ''.join(m[0]for m in ms)!=_NUM[:len(ms)]or s[:ms[0].start()].strip():return {}
    fields={m[0]:' '.join(s[m.end():ms[j+1].start()if j+1<len(ms)else None].split())for j,m in enumerate(ms)}
    return fields if all(2<=len(flat(x))<=135 and re.search('[가-힣]',x)for x in fields.values())else {}

def scan(page,ink):
    # A definition list without any reference grid is just a list.
    if len(_ID.findall(ink))<5 or not _CONDITION.search(ink) or not re.search('[①-⑳]\\s*[,，~∼～·+ㆍ-]\\s*[①-⑳]',ink):return []
    if len(page.edges)>9000:return []
    defs=[];uses=[]
    for table in page.find_tables():
        if not 3<=len(table.rows)<=35 or not 2<=len(table.rows[0].cells)<=10:continue
        x,y,w,b=table.bbox
        if x<0 or y<0 or w>page.width or b>page.height:continue
        grid=table.extract()
        inked=lambda i,j:grid[i][j]or''
        def cell(i,j):
            box=table.rows[i].cells[j]
            if not box or not inked(i,j):return
            return dict(box=list(box),text=inked(i,j))
        for j in range(1,len(grid[0])):
            if not cell(0,j):continue
            for i in range(1,len(grid)):
                if not cell(i,0)or not cell(i,j)or not _CONDITION.search(flat(inked(i,0))):continue
                marks=unpack(inked(i,j))
                name=re.sub('[(（][^()（）]{1,30}[)）]$','',flat(inked(0,j)))
                if not marks or len(name)<3:continue
                defs.append(dict(table=list(table.bbox),subject=name,header=flat(inked(i,0)),items=marks,proof=[cell(0,j),cell(i,0),cell(i,j)]))
            if not _CONDITION.search(flat(inked(0,j))):continue
            body=[];edges=[]
            for i in range(1,len(grid)):
                tag=cell(i,j-1);content=cell(i,j)
                if not tag or not content or not (nums:=parse(content['text'])):break
                if len(flat(tag['text']))>41 or not re.search('[가-힣]',tag['text']):break
                if any(abs(tag['box'][a]-content['box'][a])>1.3 for a in (1,3)):break
                if body and abs(body[-1]['bounds'][1]-content['box'][1])>1.3:break
                body.append(dict(name=' '.join(tag['text'].split()),nums=nums,condition=' '.join(content['text'].split()),bounds=content['box'][1::2]))
                edges.extend([tag,content])
            if len(body)!=len(grid)-1 or len(set(u['nums']for u in body))<2 or len(set(u['name']for u in body))!=len(body):continue
            if j>1 and cell(1,j-2) and cell(1,j-2)['box'][3]>=body[-1]['bounds'][1]-1:
                shared=flat(cell(1,j-2)['text']);edges.append(cell(1,j-2))
            else:shared=''
            uses.append(dict(table=list(table.bbox),header=flat(inked(0,j)),shared=shared,rows=body,proof=[cell(0,j)]+edges))
    return align(defs,uses)

def align(defs,uses):
    found=[]
    for u in uses:
        matches=[]
        for d in defs:
            if d['table'][3]>u['table'][1] or abs(d['table'][0]-u['table'][0])>4:continue
            if d['header']!=u['header'] or len(d['header'])<2:continue
            if u['shared']and (len(u['shared'])<3 or u['shared']not in d['subject']):continue
            cited={q for row in u['rows']for q in row['nums']}
            if cited!=set(d['items']):continue
            matches.append(d)
        if len(matches)==1:found.append((matches[0],u))
    return found[:6]
def verify(path,records,ocr):
    tests=[x for x in records if x.get('kind')=='layout_lines' and x.get('references_grid') and not x.get('strike_pairs')and x['page']not in ocr]
    if not tests:return []
    import fee_panels,subprocess
    try:
        tok=fee_panels.get_tokens(path)
        return [(q['page'],d,u)for q in tests for d,u in q['references_grid']if 1<=len(tok[q['page']])<=21000
                and all(fee_panels.check_zone(p['box'],p['text'],tok[q['page']])for p in d['proof']+u['proof'])]
    except (TypeError,IndexError,ValueError,KeyError,subprocess.SubprocessError,OSError,UnicodeError):return []
def locate(passages,n,obj,legend):
    x,y,r,b=obj['table'];found=[]
    for k,v in passages.items():
        if v['page']!=n or not v.get('layout_evidence')or any(v.get(flag)for flag in ('ocr','ambiguous_panel','unresolved_columns','incomplete_extraction','extraction_warnings','unreadable_page')):continue
        text=flat(v['text'])
        if not legend and obj['header']not in text:continue
        if legend and (obj['subject'] not in text or any(flat(val)not in text for val in obj['items'].values())):continue
        lines=[p for p in v['layout_evidence']if len(p.get('bbox',[]))==4 and x-2<=p['bbox'][0]and y-2<=(p['bbox'][1]+p['bbox'][3])/2<b+2]
        if not lines or any(flat(z['text'])not in text for z in lines):continue
        if Counter(flat(''.join(t['text']for t in obj['proof'])))-Counter(flat(''.join(p['text']for p in lines))):continue
        if not legend and any(Counter(flat(row['name']+row['condition']))-Counter(flat(''.join(p['text']for p in lines if row['bounds'][0]<=sum(p['bbox'][1::2])/2<=row['bounds'][1]))) for row in obj['rows']):continue
        found.append(k)
    if len(found)==1:return found[0]
def attach(passages,groups):
    for n,d,u in groups:
        above=locate(passages,n,d,True);below=locate(passages,n,u,False)
        if not above or not below or above==below:continue
        if passages[above].get('column')!=passages[below].get('column'):continue
        if d['subject']not in flat(passages[below]['text'])and not u['shared']:continue
        passages[below].setdefault('numbered_criteria',[]).append(dict(
            method='two_readers_rectangles',legend=above,subject=d['subject'],header=d['header'],
            members=d['items'],rows=u['rows'],shared=u['shared'],boxes=[x['box']for x in d['proof']+u['proof']]))
def bind(units,passages):
    for ref,p in passages.items():
        if len(p.get('numbered_criteria',[]))!=1:continue
        proof=p['numbered_criteria'][0];items=proof['members']
        def usable(k,r):
            u=units[k]
            return u['source']==r and not any(u.get(f)for f in ('ocr','unresolved_columns','source_quality','diagram_context'))
        single=[k for k,v in units.items()if usable(k,proof['legend'])and proof['subject']in flat(v['text'])
                and all(a+flat(b) in flat(v['text'])for a,b in items.items())]
        below=[k for k,v in units.items() if usable(k,ref)and v.get('kind')in ('text','section_heading')]
        if len(single)!=1 or not 1<=len(below)<=16:continue
        if flat(p['text'])!=flat(''.join(units[k]['text']for k in below)):continue
        if sum(len(units[k]['text'])for k in below)>1700:continue
        group=dict(legend=single[0],rows=below,matrix=proof['rows'],caption=proof['subject'],items=items)
        for k in single+below:units[k]['criteria_context']=group
def guidance(data,units,numbers,active):
    channel=[]
    for k in units:
        ctx=units[k].get('criteria_context')
        if not ctx or ctx['legend']!=k:continue
        ids=[k]+ctx['rows']
        if not all(v in active and numbers.get(v)for v in ids):continue
        values=[dict(유형=r['name'],해당번호=r['nums'],조건=r['condition']) for r in ctx['matrix']]
        channel.append(dict(주제=ctx['caption'],정의=numbers[k],유형별표=[i for q in ctx['rows']for i in numbers[q]],번호의뜻=ctx['items'],유형별조건=values))
    if channel:data['유형별요건표']=dict(연결=channel,읽기='번호의 뜻을 정한 표와 바로 아래에서 필요한 번호를 다르게 지정한 표다. 전체 조건 목록을 모든 유형이 갖출 조건으로 설명하지 않는다. 유형별로 해당하는 번호와 추가 조건, 적용되지 않는 기준, 받을 수 있는 결과를 구분한다. 각 번호는 원문의 의미를 쉬운 말로 풀고 원문에 없는 면제를 만들지 않는다. 공통 설명과 유형별 예외를 떼어 읽어도 틀리지 않게 쓴다. 요건을 설명할 때 정의와 유형별표를 모두 인용한다.')

def aliases(row):
    s=flat(row['name'])
    names=[s]
    names.extend(re.findall(r'[(（]([가-힣0-9A-Z]{1,14}(?:형|목|유형|구분|종|군|단계))[)）]',s))
    return names

def warning(ctx,text):
    """Reject a changed explicit set, not a different way to explain it."""
    parts=re.split(r'(?<=[요다][.。])',text.strip().rstrip('.。'))
    if len(parts)>1:return list(dict.fromkeys(v for p in parts for v in warning(ctx,p)))
    s=flat(text)
    if not re.search('모두|전부|전항목|전원|충족|갖춰|갖추|갖춘|해당|필요|필수|제출|준비',s):return []
    groups=ctx['matrix']
    who=[r for r in groups if any(label in s for label in aliases(r))]
    if not who:
        if re.search(r'(?:모두|전부)(?:충족|갖추|갖춰|필요|맞아|만족|제출|해당)|빠짐없이(?:갖춰|필요|제출)',s)and not re.search(
            r'유형에따라|마다다르|따라달라|경우에만|모두.{0,8}(?:아니|않|없|필요는|예외)|다만|한해서|유형은|구분하여|갖추면|갖춘경우|갖췄다면|꼭모두|필요없|등으로나눠',s):
            if re.search('기준|요건|해당번호|조건|서류|자격|전부',s) and (
                len(set(_ID.findall(s)))>=2 or re.search('(?:[2-9]|두|세|네|다섯|여섯)(?:개|가지|항목)?(?:의)?(?:기준|조건|서류|요건)',s)):
                return ['서로 다른 유형의 요건을 모두가 갖출 요건으로 썼어요. 유형별 표의 조건과 예외를 구분해요.']
        return []
    if len(who)>1:
        names={a for r in who for a in aliases(r)}
        parts=re.split('(?=(?:'+'|'.join(re.escape(a) for a in sorted(names,key=len,reverse=True))+')(?:은|는|의|:))',s)
        if len(parts)>1:
            return list(dict.fromkeys(v for x in parts if x and len(x)<len(s) for v in warning(ctx,x)))
    if len(who)==1:
        seqs=re.findall('['+_NUM+'](?:[~∼～―–,，·+및과와ㆍ-]*['+_NUM+'])+',s)
        if len(seqs)==1 and (v:=parse(seqs[0])) and set(v)!=set(who[0]['nums'])and not re.search('불필요|아니|제외|대신|다르|않|다만',s):
            return ['해당 유형이 갖춰야 하는 조건의 번호가 원문과 달라요.']
    return []

def owner(spans,units):
    ordered={}
    for w in spans:
        pair=units[w['id']].get('criteria_context')
        if pair:ordered[pair['legend']]=pair
    if len(ordered)==1:return next(iter(ordered.values()))

def complete(spans,keys,units,core,text):
    ctx=owner(spans,units)
    if not ctx:return spans
    ids={q['id']for q in spans}
    if ctx['legend']in ids and not set(ctx['rows'])&ids and not warning(ctx,text)and not any(
        label in flat(text) for row in ctx['matrix'] for label in aliases(row)):return spans
    both=[ctx['legend']]+ctx['rows']
    if any(k not in keys for k in both):return spans
    if ctx['legend']in ids and not set(ctx['rows'])&ids and warning(ctx,text):return spans
    proof=core.original_spans([dict(i=keys.index(k)+1,q=units[k]['text']) for k in both],keys,units)
    if not proof or {a['id']for a in proof}!=set(both):return spans
    return [q for q in spans if q['id']not in both]+proof
