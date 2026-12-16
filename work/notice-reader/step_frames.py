"""Read a printed chain of separated, equal-height ruled columns.

Rows of prose are not steps. Look for repeated groups of closed boxes,
with an action above the actor and a deadline in the same strip. Compare
each box against an independent Poppler reading, then check *every*
character against the highlighted transcript. Keep the original paper.
"""
from collections import Counter,defaultdict
import re
def flat(t):return ''.join(t.split())
_TIME=re.compile(r'(?<!\d)(\d{1,3}(?:일|시간|주|개월|분))(?:이내|내|까지|전|이전|후|연장)')
_ACTION=re.compile(r'신청|조사|접수|심의|심사|통보|승인|신고|인정|보완|제출|등록|작성|부과|지급|처리|판정|결정|검토|입금|통지|평가|지정|발급|선정|의결|변경|취소|배정|회신|발표|검사|확인|허가|납부|확정|신청|제기|이의|청구|재검|접종|면접|채용|발송')
def detect(page,text):
    s=flat(text)
    if len(_TIME.findall(s))<2 or not re.search(r'(?:[>→➔⇒▶]|절차|순서|진행과정|추진과정|처리과정)',s):return []
    if len(page.edges)>9000:return []
    raw=page.find_tables({'horizontal_strategy':'lines_strict','vertical_strategy':'lines_strict'})
    spans=[]
    for table in raw:
        if len(table.rows)!=3 or any(len(r.cells)!=1 or r.cells[0]is None for r in table.rows):continue
        x,y,r,b=table.bbox
        if x<0 or y<0 or r>float(page.width)or b>float(page.height) or r-x<18 or b-y<31:continue
        cells=[list(j.cells[0])for j in table.rows]
        if not all(abs(box[0]-x)<1 and abs(box[2]-r)<1 and box[3]-box[1]>=5 for box in cells):continue
        if not all(abs(c[3]-d[1])<1 for c,d in zip(cells,cells[1:])):continue
        spans.append(dict(box=list(table.bbox),cells=cells,values=[' '.join((row[0]or'').split())for row in table.extract()]))
    return grouped(spans)

def grouped(spans):
    if len(spans)>150:return []
    runs=[]
    for a in sorted(spans,key=lambda q:q['box'][0]):
        x,y,r,b=a['box']
        same=[run for run in runs if 0.9<x-run[-1]['box'][2]<min(64,(r-x)*.89) and
            all(abs(q[i]-t[i])<=1.25 for q,t in zip(run[0]['cells'],a['cells'])for i in (1,3))]
        if len(same)==1:same[0].append(a)
        elif not same:runs.append([a])
    result=[]
    for seq in runs:
        if not 3<=len(seq)<=12:continue
        if any(not s or len(s)>94 for r in seq for s in r['values']):continue
        if len({flat(r['values'][0])for r in seq})<3:continue
        if any(_TIME.search(flat(r['values'][i])) for r in seq for i in (0,1)):continue
        if sum(bool(_TIME.search(flat(r['values'][2])))for r in seq)<2:continue
        if sum(bool(_ACTION.search(flat(r['values'][0])))for r in seq)<max(2,len(seq)*.6):continue
        if not all(re.search('[가-힣]',v)for r in seq for v in r['values'][:2]):continue
        result.append(seq)
    return result

def check(seq,words):
    import fee_panels
    if not words or len(words)>21000:return False
    if not all(fee_panels.check_zone(a,t,words) for strip in seq for a,t in zip(strip['cells'],strip['values'])):return False
    # A reader must be able to follow the path from left to right.
    # Arrows embedded inside an actor or an addressee are not connectors.
    for l,r in zip(seq,seq[1:]):
        mid=[t for x,y,a,b,t in words if l['box'][2]<=(x+a)*.5<r['box'][0]and
             l['box'][1]<=(y+b)*.5<l['box'][3]]
        if len(mid)!=1 or mid[0]not in ('>','→','⇒','➔','➜','▶','➡'):return False
    return True

def verify(path,records,ocr):
    rows=[r for r in records if r.get('kind')=='layout_lines'and r.get('step_frames')and r['page']not in ocr and not r.get('strike_pairs')]
    if not rows:return []
    import fee_panels,subprocess
    try:
        tokens=fee_panels.get_tokens(path)
        return [(r['page'],s)for r in rows for s in r['step_frames']if check(s,tokens.get(r['page']))]
    except (ValueError,KeyError,TypeError,IndexError,UnicodeError,subprocess.SubprocessError,OSError):return []

def match(p,seq):
    if any(p.get(k)for k in ('ocr','ambiguous_panel','unresolved_columns','incomplete_extraction','unreadable_page','extraction_warnings')):return
    entries=p.get('layout_evidence')or[]
    left,top=seq[0]['box'][:2];right,bottom=seq[-1]['box'][2:]
    lines=[]
    for v in entries:
        if len(v.get('bbox',[]))!=4:continue
        x,y,a,b=v['bbox']
        if not (left<(x+a)*.5<right and top<(y+b)*.5<bottom):continue
        if y<top-3 or x<left-2 or b>bottom+3 or a>right+2:return
        lines.append(v['text'])
    ink=flat(''.join(lines));count=Counter(ink)
    printed=Counter(flat(''.join(q for x in seq for q in x['values'])))
    extra=count-printed
    if printed-count or len(extra)!=1 or sum(extra.values())!=len(seq)-1 or next(iter(extra))not in '>→⇒➔➜▶➡':return
    if flat(p['text']).count(ink)!=1:return
    return dict(physical=[dict(words=q['values'],box=q['box'])for q in seq],ink=ink,method='independent_vertical_cells')
def attach(passages,groups):
    for n,seq in groups:
        valid=[(k,v)for k,p in passages.items() if p.get('page')==n and (v:=match(p,seq))]
        if len(valid)==1:
            k,graph=valid[0];passages[k].setdefault('step_chains',[]).append(graph)

def bind(units,passages):
    for ref,p in passages.items():
        if len(p.get('step_chains',[]))!=1:continue
        rec=p['step_chains'][0]
        parts=[k for k,v in units.items()if v['source']==ref and v.get('kind')in ('text','section_heading')]
        raw=''.join(flat(units[k]['text'])for k in parts)
        if raw.count(rec['ink'])!=1:continue
        start=raw.index(rec['ink']);end=start+len(rec['ink'])
        picked=[];at=0
        for k in parts:
            nxt=at+len(flat(units[k]['text']))
            if at<end and nxt>start:picked.append(k)
            at=nxt
        if not picked or len(picked)>12:continue
        if any(units[k].get(m)for k in picked for m in ('source_quality','unresolved_columns','ocr','diagram_context')):continue
        item=dict(ids=picked,steps=[r['words']for r in rec['physical']])
        for k in picked:units[k]['printed_steps']=item

def guidance(data,units,numbers,active):
    out=[]
    for k in units:
        frame=units[k].get('printed_steps')
        if not frame or frame['ids'][0]!=k or not set(frame['ids'])<=set(active):continue
        if not all(numbers.get(j)for j in frame['ids']):continue
        out.append(dict(ids=[i for v in frame['ids']for i in numbers[v]],단계별원문=frame['steps']))
    if out:data['세로칸절차']=dict(표=out,읽기='같은 대괄호 안은 한 단계의 위, 가운데, 아래 칸이다. 각 단계에서 일, 처리 주체나 전달 방향, 기산점과 기한을 같은 묶음에서만 읽는다. 기한을 전체 처리 기간으로 합치지 않는다. 연장 가능과 기본 기한을 그 단계에 함께 적고 사건의 순서를 따라간다. ids를 모두 인용한다.')
def complete(spans,keys,units,core):
    need=list(dict.fromkeys(v for z in spans for v in units[z['id']].get('printed_steps',{}).get('ids',[])))
    if not need or any(k not in keys for k in need):return spans
    full=core.original_spans([dict(i=keys.index(k)+1,q=units[k]['text'])for k in need],keys,units)
    if not full or {s['id']for s in full}!=set(need):return spans
    return [s for s in spans if s['id']not in need]+full

def error(related,t):
    chains={tuple(u['printed_steps']['ids']):u['printed_steps']['steps']for u in related if u.get('printed_steps')}
    if len(chains)!=1:return []
    cells=next(iter(chains.values()))
    terms=[(_ACTION.findall(flat(a)),_TIME.findall(flat(c)))for a,b,c in cells]
    # Shared day counts need a second key. The extra days belong to
    # exactly one stage. Require that stage for the extension, never a
    # blanket promise for the entire procedure.
    txt=flat(t)
    for a,b,c in cells:
        if not re.search('연장|추가|늘릴',c):continue
        acts=_ACTION.findall(flat(a))
        amounts=set(_TIME.findall(flat(c)))-{q for p,v in terms if p!=acts for q in v}
        if not amounts or not any(q in txt for q in amounts):continue
        if not re.search(r'연장|추가|늘릴|길어질|더걸',txt):continue
        near=[]
        pieces=[flat(p)for p in re.split('(?<=[요다][.。])',t)]
        for i,p in enumerate(pieces):
            if any(q in p for q in amounts)and re.search('연장|추가|늘릴|길어질|더걸',p):near.append(''.join(pieces[max(0,i-1):i+1]))
        if not near:continue
        body=''.join(near)
        if not acts or any(q in _ACTION.findall(body)for q in acts)or flat(b).split('(')[0]in body:continue
        if any(word in body for tags,duration in terms for word in tags):return ['기한을 늘릴 수 있는 단계와 처리 주체를 원문에서 다시 확인해요.']
    return []
