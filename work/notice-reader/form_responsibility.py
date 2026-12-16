"""Recover who does what from the printed header and each physical record.

This is a projection over a source-preserving page partition. No guessed role
from a filename, a public agency or the relative positions of two labels.
Retain repeated cells and fees on *only* the rows covered by their rectangle.
"""
import re
from collections import Counter
import cell_transcript as ct
from source_bands import safe,key
from cell_transcript import tight
APPLICANT=re.compile(r'^(?:신청|청구|신고|등록|민원|제출|이용)(?:하는사람|자|인)(?:의|이|가)?(?:직접)?(?:구비|제출|지참|첨부|준비)(?:할|하는|해야할)?(?:서류|증명서류|사항|자료)(?:등)?$')
STAFF=re.compile(r'^(?=.{5,35}$)(?=.*(?:담당|공무원|행정기관|처리기관|접수기관))(?=.*확인)(?!.*(?:신청인|미동의|예외|제출)).*(?:서류|사항|확인|정보|자료|확인란)(?:등)?$')
ROW=re.compile(r'^(?:구분|종류|유형|사무명|신청구분|신청내용|신청업무|신청사무|신청종류|신고종류|민원사무명|대상|민원명|업무명|사무구분|민원종류)$')
def span(x):return x.get('bbox')
def covers(cell,row):
    x,y,r,b=span(cell)
    _,t,_,u=span(row)
    return y<=t+.6 and b>=u-.6
def read_grid(record):
    out=record.get('bbox')
    raw=record.get('cells',[])
    if not isinstance(record.get('page'),int) or not safe(out) or not isinstance(raw,list) or not 8<=len(raw)<=125:return
    x,y,r,b=out
    if any(not isinstance(c,dict) or not safe(span(c)) or not isinstance(c.get('text'),str) or not tight(c['text'])or len(c['text'])>800 or
           span(c)[0]<x-.6 or span(c)[1]<y-.6 or span(c)[2]>r+.6 or span(c)[3]>b+.6 for c in raw):return
    if len({tuple(span(c))for c in raw})!=len(raw):return
    top=sorted((c for c in raw if abs(span(c)[1]-y)<.6),key=lambda e:span(e)[0])
    if not 3<=len(top)<=8 or abs(span(top[0])[0]-x)>.6 or abs(span(top[-1])[2]-r)>.6:return
    if any(abs(span(a)[2]-span(z)[0])>.6 or abs(span(a)[3]-span(z)[3])>.6 for a,z in zip(top,top[1:])):return
    heads=[c['text']for c in top];labels=[tight(q)for q in heads]
    if len(set(labels))<len(labels) or not ROW.fullmatch(labels[0]) or any(len(t)>35 for t in labels):return
    applicant=[i for i,t in enumerate(labels)if APPLICANT.fullmatch(t)]
    staff=[i for i,t in enumerate(labels)if STAFF.fullmatch(t)]
    if len(applicant)!=1 or len(staff)!=1:return
    ai,si=applicant[0],staff[0]
    buckets=[[]for _ in top]
    for c in raw:
        if c in top:continue
        l,t,d,u=span(c)
        mark=[j for j,h in enumerate(top)if span(h)[0]<=l+.6 and span(h)[2]>=d-.6]
        if len(mark)!=1:return
        buckets[mark[0]].append(c)
    index=sorted(buckets[0],key=lambda c:span(c)[1])
    if not 2<=len(index)<=24 or len({tight(c['text'])for c in index})!=len(index):return
    if any(len(tight(c['text']))>49 or abs(span(c)[0]-x)>.6 or abs(span(c)[2]-span(top[0])[2])>.6 for c in index):return
    edges=[span(top[0])[3]]+[span(t)[3]for t in index]
    if any(abs(span(c)[1]-t)>.6 for c,t in zip(index,edges))or abs(edges[-1]-b)>.6:return
    for cells in buckets[1:]:
        if any(not all(any(abs(z-e)<.6 for e in edges)for z in (span(c)[1],span(c)[3]))for c in cells):return
    rows=[];evidence=[];visited=set()
    for target in index:
        parts=[];boxes=[]
        for j,cells in enumerate(buckets):
            group=sorted([v for v in cells if covers(v,target)],key=lambda c:span(c)[0])
            if any(span(a)[2]>span(z)[0]+.6 for a,z in zip(group,group[1:])):return
            if len(group)>1:
                # A full-height note occupies its own narrow printed column.
                notes=[v for v in group if v['text'].lstrip().startswith(('※','*')) and all(covers(v,u)for u in index)]
                if len(group)!=2 or len(notes)!=1:return
                group=sorted(group,key=lambda a:a in notes)
            if j in (ai,0)and not group:return
            visited.update(tuple(span(c))for c in group)
            parts.append('\n'.join(v['text'] for v in group))
            boxes.append([span(c)for c in group])
        if sum(map(len,parts))>1270:return
        rows.append(parts);evidence.append(boxes)
    if len(visited)+len(top)!=len(raw)or not any(row[si].strip()for row in rows):return
    return dict(page=record['page'],method='printed_responsibility_rows',columns=heads,rows=rows,
                bbox=out,actor_columns=[ai,si],component_boxes=evidence,header_boxes=[span(v)for v in top],physical_cells=raw)
def locate(passages,table):
    expected=Counter(key(c)for c in table['physical_cells'])
    relevant=[k for k,p in passages.items()if p['page']==table['page']and any(key(c)in expected for c in p.get('layout_cells',[]))]
    if not relevant:return
    keys=list(passages);keys=keys[keys.index(relevant[0]):keys.index(relevant[-1])+1]
    part=[passages[k]for k in keys]
    if len(part)>24 or any(not ct.eligible(p)or p['page']!=table['page']or p.get('verified_reading_band')for p in part):return
    if Counter(key(c)for p in part for c in p.get('layout_cells',[]))!=expected:return
    if not ct.same(part,table['physical_cells']):return
    return keys
def apply(passages,records):
    for r in records:
        if r.get('kind')!='cell_grid':continue
        table=read_grid(r)
        if not table:continue
        refs=locate(passages,table)
        if not refs:continue
        parts=[passages[q]for q in refs]
        raw='\n'.join(p['text']for p in parts)
        p=dict(parts[0],text=raw,table_context=[table],printed_parts=refs,
               non_grid_text='',verified_responsibilities=True)
        p.pop('layout_cells',None)
        for label in ('coordinate_reading_lines','layout_evidence'):
            p[label]=[v for part in parts for v in part.get(label,[])]
        passages={k:p if k==refs[0] else v for k,v in passages.items()if k not in refs[1:]}
    return passages
def describe(unit,table,n):
    if table.get('method')!='printed_responsibility_rows':return
    ai,si=table['actor_columns']
    r=table['rows'][n]
    unit['responsibility']=dict(task=r[0],submit=r[ai],check=r[si],apply_title=table['columns'][ai],
                                 check_title=table['columns'][si])
    unit['layout_boxes']=table['header_boxes']+[b for part in table['component_boxes'][n]for b in part]
def hint(value,units,index,active):
    labels=[]
    for k,ids in index.items():
        u=units[k]
        d=u.get('responsibility')
        if not ids or k not in active or not d:continue
        labels.append(dict(ids=ids,업무=d['task'],본인=d['apply_title'],확인자=d['check_title']))
    if labels:value['서류담당구분']=dict(신청별근거=labels,읽는법='원문의 열에 적힌 주체를 지킨다. 첫 칸의 신청 종류별로 신청인이 낼 것, 담당자가 확인할 것, 해당하는 수수료를 구분한다. 담당자가 확인하는 정보는 신청인이 제출할 서류로 옮기지 않는다. 동의하지 않을 때의 예외가 원문에 있으면 해당 번호도 명시한다. 표시가 비어 있는 칸은 제출 면제를 뜻하지 않는다.')

# Detect an explicit obligation transferred across actors, not every mention
# of a certificate. Source and answer must BOTH support a consent exception.
OPT_OUT=re.compile(r'(?:미동의|동의(?:를)?(?:하지않|하지못|안[하할해한했]|할수없)|동의(?:가)?없|거부하)')
GIVE=re.compile(r'(?:제출|준비|지참|첨부|발급받|떼어|가져[오올와가]|챙기|챙겨|내야|내세|내면|내요|냅니다|내도록|냅시다|내주|내야|내고|내는|낼(?:것|필요|서류))')
SKIP=re.compile(r'(?:없이|필요(?:가)?없|안(?:내|해|가져|챙)|말고|마세요|면제|하지않|대신확인|않아도|내지않|않습니다|안해도|담당|공무원|확인(?:해|합|하|할|받|해요|됩)|조회(?:해|합|하|할))')
def _papers(raw):
    # Keep the actual noun including qualifiers; never match on generic 정보.
    for line in re.split(r'[()、,，;·/]|(?<![0-9])[0-9]{1,2}[.)]|(?:및|또는|혹은)',tight(raw)):
        line=re.sub(r'^(?:[^.]{0,24}?경우(?:에만|에는|는|만)?|[-:※*])+','',line)
        for m in re.finditer(r'[가-힣]{2,25}?(?:증명서|확인서|증명|정보|등록증|등본|초본|명세서|대장|내역서)',line):
            yield re.sub(r'^중(?=.{4})','',m[0])
def verify(units,text):
    rows=[q['responsibility']for q in units if q.get('responsibility')]
    if not rows:return []
    src=tight(' '.join(u.get('text','')for u in units))
    opt=OPT_OUT.search(src) and re.search(r'(?:직접|본인|신청인|신청자).{0,45}(?:제출|준비|지참|내야|첨부|제시)',src)
    alternates=[tight(d['submit'])for d in rows]+[tight(q.get('text',''))for q in units if not q.get('responsibility') and not OPT_OUT.search(tight(q.get('text','')))]
    officials={name for row in rows for name in _papers(row['check'])if not any(name in s for s in alternates)}
    for sent in re.split(r'[.?!。;\n]+',text):
        part=tight(sent)
        if re.search(r'(?:수수료|신청인제출서류|담당자확인사항|신청업무)(?:를|을)?(?:함께)?(?:적|쓰|기재|작성|채우)(?:는칸|어야|으세요|세요|하세|해주)',part):
            if all(u.get('responsibility')for u in units):return ['제출 서류를 설명한 표와 신청인이 내용을 적을 칸을 구별해 주세요.']
        if opt and OPT_OUT.search(part):continue
        for name in officials:
            for hit in re.finditer(re.escape(name),part):
                after=part[hit.end():]
                if re.search(r'(?:신청인이낼서류|준비물|제출서류|챙길서류)(?:는|로|에|:)$',part[:hit.start()]):
                    return ['담당자가 확인할 서류를 신청인이 직접 내는 것으로 바꾸지 마세요.']
                tail=re.split(r'(?:[을를은는이가]?(?:확인하고|확인하며|조회하고)|[，,]?(?:다만|하지만|단,))',after,maxsplit=1)[0]
                give=GIVE.search(tail[:33])
                if give and not SKIP.search(tail[:give.end()+14]) and not re.search(r'(?:직원|공무원|담당자)(?:이|가|은|는)$',part[:hit.start()]):
                    return ['담당자가 확인할 서류를 신청인이 직접 내는 것으로 바꾸지 마세요. 동의하지 않을 때만 내는 경우에는 그 근거도 연결해 주세요.']
    return []
