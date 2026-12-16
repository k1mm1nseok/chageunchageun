"""Source partitions, checked literal fallbacks, and delivery accounting.

Unit numbers and field boundaries belong to the server. No proposed position,
neighboring value or old response supplies a missing fact.
"""
import re
from collections import Counter

# Only separate explicitly labelled, independent printed fields. Keep
# continuations, eligibility constraints and qualifications in the same scope.
HEADER=r'(?:접수|신청|등록|모집|운영|납부|교육|이용|제출|참여|행사|사용|지급|발급|수강|대여|지원|훈련|심사|결과|환불|발표|추첨)'
FIELD=re.compile(r'(?m)^[ \t]*(?:(?:[▪•▸○●◦❍◯□○◆-][ \t]*)|(?:[mo○■\uf000-\uf8ff][ \t]+))?((?:'+HEADER+r'[ \t]*(?:기간|방법|장소|금액|기한|시간|일자|일시|일정|비용|인원|대상|요건|조건|서류|절차|안내|일|처|료|비)|준비물|준비서류|구비서류|문의처|문의전화|문의|연락처|정원|참가비|수[ \t]*강[ \t]*료|전[ \t]*화[ \t]*번[ \t]*호|유의사항))[ \t]*[:：][ \t]*(?=\S)')
def partition(units):
    result={}
    parents={u['parent_id'] for u in units.values() if u.get('parent_id')}
    for k,u in units.items():
        text=u['text']
        if (k in parents or u['kind']!='text' or u.get('source_quality') or u.get('layout_quality')
            or u.get('coordinate_reading_lines') or '\n' not in text):
            result[k]=u
            continue
        marks=list(FIELD.finditer(text))
        prefix=text[:marks[0].start()].strip() if marks else ''
        if prefix and not re.fullmatch(r'[가-힣A-Za-z ]{1,28}(?:안내문?|공고|모집|일정)',prefix):
            result[k]=u
            continue
        if len(marks)<2 or len({re.sub(r'\s','',m[1]) for m in marks})!=len(marks):
            result[k]=u
            continue
        parts=[]
        if prefix:
            parts.append((k+':title',dict(u,text=prefix,kind='section_heading',
                layout_evidence=[x for x in u.get('layout_evidence',[]) if x['text'].strip()==prefix])))
        for i,m in enumerate(marks):
            end=marks[i+1].start() if i+1<len(marks) else len(text)
            value=text[m.start():end].rstrip()
            if (re.search(r'(?:다음과|아래와|위와|한하여|한해|인 경우|경우에|해당하면|인 사람만|및|또는|[,，:：])$',value)
                or value.count('(')!=value.count(')') or re.search(r'[「」“”]|다음\s*중|아래\s*모두',value)):
                parts=[];break
            entry=dict(u,text=value,field_label=m[1],source_partition=k,field_offset=[m.start(),m.start()+len(value)])
            entry['layout_evidence']=[v for v in u.get('layout_evidence',[]) if ''.join(v['text'].split()) in ''.join(value.split())]
            parts.append((k+':f'+str(i+1),entry))
        if parts and ''.join(text.split())==''.join(''.join(v['text'].split()) for _,v in parts):
            result.update(parts)
        else:result[k]=u
    return result

# Closed grammar for complete self-contained values. There is no deletion
# of unknown suffixes, neighboring exceptions, changed units or spelling.
DAY=r'(?:(?:19|20)\d{2}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일(?:\s*\([월화수목금토일]\))?'
CLOCK=r'(?:(?:[01]?\d|2[0-3]):[0-5]\d|24:00)'
POINT=rf'{DAY}(?:\s*{CLOCK})?'
RANGE=rf'{POINT}\s*[~∼～]\s*{POINT}'
AMOUNT=r'(?:\d{1,3}(?:,\d{3})+|\d+)\s*(?:만\s*)?원'
FIELDS={
 '신청기간':(RANGE,'신청할 수 있는 기간은'), '접수기간':(RANGE,'접수 기간은'),
 '교육기간':(RANGE,'교육을 받는 기간은'), '행사기간':(RANGE,'행사 기간은'),
 '제출기한':(POINT,'제출 기한은'), '납부기한':(POINT,'돈을 내는 기한은'),
 '운영시간':(CLOCK+r'\s*[~∼～]\s*'+CLOCK,'운영 시간은'),
 '수강료':(AMOUNT,'수업을 듣는 비용은'),'참가비':(AMOUNT,'참가할 때 내는 돈은'),
 '지원금액':(AMOUNT,'지원 금액은'),'이용료':(AMOUNT,'이용할 때 내는 돈은'),
 '모집인원':(r'\d+\s*명','모집 인원은'),'정원':(r'\d+\s*명','정원은'),
}
def literal_field(unit,passage):
    if (unit.get('kind')!='text' or unit.get('source_quality') or unit.get('layout_quality')
        or unit.get('coordinate_reading_lines') or any(passage.get(flag) for flag in
        ('ocr','incomplete_extraction','extraction_warnings','unreadable_page','layout_cells','table_context'))):return
    match=FIELD.match(unit['text'])
    if not match:return
    name=''.join(match[1].split())
    if name not in FIELDS:return
    grammar,label=FIELDS[name]
    value=unit['text'][match.end():].strip()
    if not re.fullmatch(grammar,value):return
    # Use the original literal date and amount. No invented year or interval.
    if grammar==RANGE or grammar.startswith(CLOCK):
        start,end=re.split(r'\s*[~∼～]\s*',value)
        value=start+'부터 '+end+'까지'
    return name,label+' '+value+'입니다.'

def enforce_rows(rows,runs,units,make):
    """In legacy multi-ID responses ask the normal review stage to replace a
    mixed group, one independent source at a time. Do not reassign its text."""
    linked={k for run in runs for k in run}
    out=[]
    for r in rows:
        keys=r['ids']
        if len(keys)>1 and not linked.intersection(keys) and any(
               units[k].get('field_label') or units[k].get('table_cells') for k in keys):
            out.extend(make([k],'원문 확인','') for k in keys)
        else:out.append(r)
    return out

def coverage(units,notice):
    """Count only displayed final clauses, not IDs cited in a discarded draft."""
    by_id={}
    for item in notice['items']:
        for c in item['clauses']:
            for key in c.get('fact_ids',[]):
                by_id.setdefault(key,[]).append(c)
    records=[]
    for k,u in units.items():
        if u['kind']=='section_heading' or u.get('parent_id'):continue
        items=by_id.get(k,[])
        state=('unavailable' if not items or any(c.get('missing_explanation') for c in items)
               else 'review' if len(items)!=1 or items[0].get('state')!='generated' else 'displayed')
        records.append(dict(id=k,page=u['page'],source=u['source'],label=u.get('field_label'),state=state))
    return dict(units=records,counts=dict(Counter(x['state'] for x in records)),meaning_verified=False)

def physical_transcript(passage,table,lines):
    """Find a unique whole-line copy of a vertically merged ruled table.
    Require all physical cell contents once, matched by position and order.
    A footnote, a different value, or an ambiguous copy stops deduplication.
    """
    boxes=table.get('cell_boxes')
    if not boxes or len(boxes)!=len(table['rows']):return
    norm=lambda s:''.join(s.split())
    physical={}
    for row,rects in zip(table['rows'],boxes):
        if len(rects)!=len(row):return
        for rect,value in zip(rects,row):
            if not value or not value.strip() or '\n' in value:return
            if physical.setdefault(tuple(rect),norm(value))!=norm(value):return
    if len(physical)==sum(map(len,boxes)):return
    left,top,right,bottom=table['bbox']
    evidence=[]
    for line in passage.get('layout_evidence',[]):
        x,y,a,b=line['bbox']
        if left-1<=x<a<=right+1 and top-1<=y<b<=bottom+1:evidence.append(line)
    evidence.sort(key=lambda v:(round(v['bbox'][1],1),v['bbox'][0]))
    head=''.join(norm(v) for v in table['columns'])
    if not head or any(' / ' in v for v in table['columns']):return
    cut=min(r[1] for r in physical)
    if ''.join(norm(e['text']) for e in evidence if e['bbox'][3]<=cut)!=head:return
    if Counter(norm(e['text']) for e in evidence if e['bbox'][1]>=cut)!=Counter(physical.values()):return
    target=''.join(norm(e['text']) for e in evidence)
    if len(target)!=len(head)+sum(map(len,physical.values())):return
    candidates=[]
    for i,line in enumerate(lines):
        if norm(line)!=head:continue
        total=''
        for j in range(i,len(lines)):
            total+=norm(lines[j])
            if not target.startswith(total):break
            if total==target:
                candidates.append((i,j+1));break
    if len(candidates)==1:return candidates[0]

def missing_fields(clause,units,passages,linked,contexts):
    """Quote the entire unresolved field rather than surrounding successful
    fields. Linked restrictions and captions always keep their parent context."""
    pieces=[]
    for key in clause['fact_ids']:
        u=units[key]
        p=passages[u['source']]
        if (key in linked or key in contexts or key in contexts.values() or not u.get('source_partition')
            or u['text'] not in p['text'] or any(p.get(f) for f in ('ocr','layout_cells','table_context',
                'incomplete_extraction','extraction_warnings','unreadable_page'))):return []
        pieces.append(dict(page=u['page'],text=u['text'],ref=u['source']))
    return pieces if sum(len(p['text']) for p in pieces)<=850 else []

def timed_field(unit,passage):
    """A fully labelled single day and clock interval. No borrowed actor.
    Reject open intervals, split dates, condition suffixes and inverted times.
    """
    if (unit.get('kind')!='text' or unit.get('source_quality') or unit.get('layout_quality')
        or unit.get('unresolved_columns') or any(passage.get(flag) for flag in
           ('ocr','extraction_warnings','incomplete_extraction','unreadable_page','table_context','layout_cells'))):return
    from fact_checks import normalize
    original=unit['text'].strip()
    if re.sub(r'\s+','',original) not in re.sub(r'\s+','',passage['text']):return
    name=r'((?:교통|출입|차량|운행|도로|통행|주차)\s*(?:제한|통제|중단|금지)|(?:행사|접수|교육|신청|예약|운영|진료|이용|등록|시험|면접|정전|단수|휴관|휴업)\s*(?:일시|일정|시간|기간)?)'
    raw=re.fullmatch(r'[■▪•▸○●◦❍□-]?\s*'+name+r'\s*[:：]\s*([^\n]+)',original)
    if not raw:return
    parsed=re.fullmatch(rf'({DAY})\s*({CLOCK})\s*[~∼～]\s*({CLOCK})',normalize(raw[2]))
    if not parsed:return
    date,start,end=parsed.groups()
    minute=lambda t:int(t.split(':')[0])*60+int(t.split(':')[1])
    if minute(end)<=minute(start):return
    # Keep the printed label and scope. No inference of a venue, reason or mode.
    label=raw[1];particle='은' if (ord(label[-1])-0xac00)%28 else '는'
    return label,f'{label}{particle} {date} {start}부터 {end}까지예요.'

def multiline_header(p,table,lines):
    """A rectangular header spanning several physical baselines.

    The printed cell paths, text stream and native boxes all have to
    reconstitute the SAME rows and the same inventory of header letters.
    No inferred/corrected glyphs, no captions or handwritten fields.
    """
    if table.get('method')!='pdf_coordinates_and_full_width_row_boundaries':return
    labels=table.get('columns',[]);rows=table.get('rows',[])
    if len(rows)<2 or len(labels)<2 or not any('\n' in v for v in labels):return
    if not all(v.strip()for v in labels)or any(len(r)!=len(labels)or any(not v.strip()or '\n'in v for v in r)for r in rows):return
    if p.get('ocr') or p.get('unresolved_columns')or p.get('ambiguous_panel')or not table.get('bbox'):return
    def flat(t):return ''.join(t.split())
    l,y,r,b=table['bbox']
    proof=[]
    for a in p.get('layout_evidence',[]):
        box=a.get('bbox')
        if not box or len(box)!=4:continue
        if box[2]<l or box[0]>r or box[1]>b or box[3]<y:continue
        if any(a.get(key)for key in ('parallel_segments','reading_order_inferred','origin')):return
        if box[0]<l-1 or box[2]>r+1 or box[1]<y-1 or box[3]>b+1:return
        proof.append((box[1],box[0],flat(a['text'])))
    proof=[v for _,__,v in sorted(proof)]
    if len(proof)<=len(rows):return
    values=[flat(''.join(row))for row in rows]
    if proof[-len(rows):]!=values:return
    header=''.join(proof[:-len(rows)])
    if Counter(header)!=Counter(flat(''.join(labels))):return
    if not all(header.count(s)>=n for s,n in Counter(flat(q)for v in labels for q in v.splitlines()if q.strip()).items()):return
    # Keep repeated fragments in their own column's vertical order.
    for v in labels:
        pos=0
        for q in v.splitlines():
            z=flat(q)
            if not z:continue
            j=header.find(z,pos)
            if j<0:return
            pos=j+len(z)
    normalized=[flat(s)for s in lines];matches=[]
    for start,value in enumerate(normalized):
        if not value or not header.startswith(value):continue
        for j in range(start+1,min(start+7,len(lines)-len(rows)+1)):
            if ''.join(normalized[start:j])==header and normalized[j:j+len(rows)]==values:
                matches.append((start,j+len(rows)))
    return matches[0]if len(matches)==1 else None
