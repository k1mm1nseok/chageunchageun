"""Retain the owner of a field and of each time in an illustrated sequence.

Use only physical frames, direct, in-order native extraction inside each
box and a complete reversible interleaving with the original text. Never
turn an arrow into a time expression or an unlabelled date into a due date.
"""
from collections import Counter,defaultdict
import math,re
import cell_transcript as ct
from cell_transcript import tight

ARROW=re.compile('(?:[→⇒➜⟶➔▶▷➝➞➟➤►]+)$')
LEAD=re.compile(r'^[가-힣]{2,17}(?:자|인|측|부서|기관|학생|교사|고객|대표|신청|위임|동의|회사|보호자|부모|가족|아동|수령|업체|구분|정보|등)$')
LABEL=re.compile('성명|이름|주소|등록번호|연락처|전화번호|생년월일|서명|날인|신청일|사용용도|소속|직위|관계|우편번호|계좌번호|휴대전화|납부금액')
def safe(b):
    return isinstance(b,(list,tuple)) and len(b)==4 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in b) and 0<=b[0]<b[2] and 0<=b[1]<b[3]
def x(v):return v['bbox'][0]
def y(v):return v['bbox'][1]
def r(v):return v['bbox'][2]
def b(v):return v['bbox'][3]
def inside(q,top,low):return y(q)>=top-.35 and b(q)<=low+.35
def flow(page,cells):
    """Find the genuine upper border. Some exports report the midpoint
    of two parallel rules as the top, truncating the step name."""
    if not 5<=len(cells)<=23 or len(cells)%2==0:return
    seq=sorted(cells,key=x)
    if not all(bool(ARROW.fullmatch(tight(c['text'])))==bool(i%2)for i,c in enumerate(seq)):return
    if not all(abs(y(c)-y(seq[0]))<.6 and abs(b(c)-b(seq[0]))<.6 for c in seq):return
    if any(abs(r(c)-x(d))>.7 for c,d in zip(seq,seq[1:])):return
    bottom=b(seq[0]);top=y(seq[0])
    if bottom-top<16 or not all(16<=r(c)-x(c) for c in seq[::2]):return
    edges=page.edges
    def roof(c):
        for e in edges:
            if e.get('orientation')!='h' or not max(0,top-80)<=e['top']<=top+.8:continue
            if abs(e['x0']-x(c))>1.65 or abs(e['x1']-r(c))>1.65:continue
            if all(any(u.get('orientation')=='v' and abs(u['x0']-z)<1.65 and
                       u['top']<=e['top']+.7 and u['bottom']>=bottom-.8 for u in edges)for z in (x(c),r(c))):
                yield e['top']
    fences=[list(roof(c))for c in seq[::2]]
    if not all(fences):return
    ceiling=min(fences[0])
    if any(abs(min(a)-ceiling)>1 for a in fences):return
    if not 0<=ceiling<bottom<=page.height:return
    blocks=[]
    for i,c in enumerate(seq):
        box=[x(c),ceiling,r(c),bottom]
        if not safe(box) or r(c)>page.width:return
        txt=(page.crop(tuple(box)).extract_text() or '').strip()
        if not txt or len(txt)>230 or not tight(txt).endswith(tight(c['text'])):return
        if i%2:
            if txt!=c['text']:return
            blocks.append(dict(text=txt,bbox=box,band_kind='arrow'))
            continue
        # A divider on the same baseline must physically split each step
        # from its own duration. Retain all lines in both parts.
        divisions=[e['top'] for e in edges if e.get('orientation')=='h' and
                ceiling+4<e['top']<bottom-4 and abs(e['x0']-x(c))<1.65 and abs(e['x1']-r(c))<1.65]
        info={}
        if divisions and max(divisions)-min(divisions)<=1.2:
            cut=sum(divisions)/len(divisions)
            a=(page.crop((box[0],ceiling,box[2],cut)).extract_text() or '').strip()
            d=(page.crop((box[0],cut,box[2],bottom)).extract_text() or '').strip()
            if 1<len(tight(a))<=45 and d and tight(a+d)==tight(txt):
                info=dict(heading=a,detail=d)
        blocks.append(dict(text=txt,bbox=box,band_kind='step',**info))
    whole=page.crop((x(seq[0]),ceiling,r(seq[-1]),bottom))
    if Counter(tight(''.join(z['text'] for z in whole.chars)))!=Counter(tight(''.join(c['text']for c in blocks))):return
    return blocks

def nested(cells):
    if not 5<=len(cells)<=160 or not all(safe(v['bbox'])for v in cells):return
    for base in cells:
        a,t,z,d=base['bbox']
        if not 8<z-a<65 or not 1.65*(z-a)<d-t:continue
        if not re.fullmatch(r'[가-힣]{2,13}',tight(base['text'])):continue
        labels=sorted((c for c in cells if abs(x(c)-z)<.5 and inside(c,t,d)),key=y)
        if not 2<=len(labels)<=8 or abs(y(labels[0])-t)>.5 or abs(b(labels[-1])-d)>.5:continue
        if not all(LEAD.fullmatch(tight(c['text'])) and abs(r(c)-r(labels[0]))<.4 and
                   r(c)-x(c)<65 and b(c)-y(c)>16 for c in labels):continue
        if len({tight(c['text'])for c in labels})!=len(labels) or any(abs(b(c)-y(q))>.4 for c,q in zip(labels,labels[1:])):continue
        allcells=[c for c in cells if x(c)>=a-.4 and inside(c,t,d)]
        consumed=[base]
        rows=[dict(text=tight(base['text']),bbox=base['bbox'],band_kind='caption')]
        for lab in labels:
            row=sorted((c for c in allcells if x(c)>=r(lab)-.4 and inside(c,y(lab),b(lab))),key=lambda c:(round(y(c),1),x(c)))
            if not row:break
            parts=[c['text'].strip()for c in row if c['text'].strip()]
            txt='\n'.join(parts)
            if len(txt)>570 or not LABEL.search(tight(txt)):break
            caption=tight(lab['text'])
            rows.append(dict(text=caption+'\n'+txt,bbox=[x(lab),y(lab),max(r(c)for c in row),b(lab)],
                    band_kind='party',heading=caption,detail=txt))
            consumed.extend([lab,*row])
        if len(rows)!=len(labels)+1 or len(set(map(id,consumed)))!=len(consumed) or len(consumed)!=len(allcells):continue
        if len(set(LABEL.findall(tight(''.join(v['text']for v in rows)))))<3:continue
        if any(not (b(v)<=t+.2 or y(v)>=d-.2 or v in allcells) for v in cells):continue
        yield consumed,rows

def key(c):return tuple(c['bbox']),tight(c['text'])
def candidates(record):
    cells=record.get('cells')or[]
    if record.get('process_boxes'):
        yield cells,record['process_boxes'],record['process_boxes']
    else:
        for raw,boxes in nested(cells)or[]:yield raw,boxes,raw

def find(inputs,boxes,source,page):
    refs=[k for k,p in inputs.items()if p.get('page')==page]
    expected=Counter(tight(''.join(c['text']for c in boxes)))
    if not expected or sum(expected.values())>4200:return
    if Counter(tight(''.join(c['text']for c in source)))!=expected:return
    matches=[]
    for i,ref in enumerate(refs):
        acc=Counter()
        for j in range(i,min(len(refs),i+6)):
            p=inputs[refs[j]]
            if not ct.eligible(p) or p.get('verified_reading_band'):break
            acc.update(tight(p['text']))
            if acc-expected:break
            if acc==expected:
                keys=refs[i:j+1]
                if ct.same([inputs[k]for k in keys],source):matches.append(keys)
                break
    return matches[0] if len(matches)==1 else None

def _move_unrelated(owner,refs,passages,boxes):
    """A naive text association may put a cell from a separate grid
    here. Only move it back to a unique matching location on its page."""
    for c in boxes:
        s=tight(c['text'])
        choices=[]
        for k,q in passages.items():
            if k in refs or q['page']!=owner['page'] or not ct.eligible(q) or q.get('verified_reading_band'):continue
            hits=[v for v in q.get('layout_evidence',[])if y(c)-1<=(y(v)+b(v))/2<=b(c)+1]
            if hits:
                exact=tight(q['text'])
                score=sum(len(tight(l))for l in c['text'].splitlines() if tight(l)in exact)
                if score and score>=len(s)*.5:choices.append((score,k))
        choices.sort(reverse=True)
        if not choices or len(choices)>1 and choices[0][0]==choices[1][0]:return False
        passages[choices[0][1]].setdefault('layout_cells',[]).append(c)
    return True
def apply(passages,records):
    for rec in records:
        if rec.get('kind')!='cell_grid':continue
        page=rec['page']
        for raw,boxes,proof in candidates(rec):
            refs=find(passages,boxes,proof,page)
            if not refs:continue
            old={key(c)for c in raw}
            if len(old)!=len(raw):continue
            extras=[];seen=Counter();updated={}
            for k,p in passages.items():
                if p['page']!=page or not p.get('layout_cells'):continue
                cleaned=[]
                for c in p['layout_cells']:
                    if key(c)in old:seen[key(c)]+=1
                    elif k in refs:extras.append(c)
                    else:cleaned.append(c)
                updated[k]=dict(p)
                if cleaned:updated[k]['layout_cells']=cleaned
                else:updated[k].pop('layout_cells',None)
            if set(seen)!=old or max(seen.values())!=1:continue
            selected={k:dict(updated.get(k,p)) for k,p in passages.items()}
            for p in selected.values():
                if p.get('layout_cells'):p['layout_cells']=list(p['layout_cells'])
            root=selected[refs[0]];parts=[passages[k]for k in refs]
            if extras and not _move_unrelated(root,refs,selected,extras):continue
            root['text']='\n'.join(p['text']for p in parts)
            for a in ('layout_evidence','coordinate_reading_lines'):
                group=[v for p in parts for v in p.get(a,[])]
                if group:root[a]=group
            root.update(layout_cells=boxes,verified_reading_band=True,printed_parts=refs,
                        band_transcript=proof)
            for k in refs[1:]:del selected[k]
            passages=selected
    return passages
def items(p):
    if not p.get('verified_reading_band'):return
    boxes=p.get('layout_cells',[])
    proof=p.get('band_transcript',[])
    if (not proof or not boxes or not ct.same([p],proof)
        or Counter(tight(p['text']))!=Counter(tight(''.join(c['text']for c in boxes)))):return
    for i,c in enumerate(boxes):
        if c['band_kind']=='arrow':continue
        yield i,dict(text=c['text'],bbox=c['bbox'],verified_band=True,
                     kind='section_heading' if c['band_kind']=='caption' else 'layout_cell',
                     role_box=c['band_kind'],printed_owner=c.get('heading',''),printed_value=c.get('detail',''))

def guidance(target,units,numbers,active):
    boxes={}
    for k in sorted(active):
        u=units[k]
        if u.get('role_box') not in ('party','step') or not u.get('printed_owner'):continue
        for j in numbers.get(k,[]):
            boxes[j]=dict(구분='서식 구역' if u['role_box']=='party' else '절차 단계',제목=' '.join(u['printed_owner'].split()))
    if boxes:
        target['실제칸']=dict(번호별제목=boxes,읽는법='한 칸 안에서만 항목과 사람, 기간과 단계를 연결한다. 제목을 쉬운 말로 밝혀라. 어느 사람의 정보를 쓰는 칸인지와 실제로 펜을 드는 사람이 같은지 추측하지 마라. 홍보, 접수, 심사 날짜를 서로 바꾸지 마라.')

# Explicitly asymmetric roles. Never apply these mappings to an unrelated
# narrative or a reference to another person in a signature field.
_PARTIES={
 '위임자':r'(?<!피)위임(?:하는사람|하는분|을하는사람|한사람|자|인)|(?:일|처리)(?:을|를)?맡기(?:는분|는사람)|일을맡긴사람',
 '수임자':r'피위임[자인]|위임(?:을)?받(?:은사람|는사람|을사람|는자|은자|는분)|수임[자인]|(?:대신)?일을맡(?:은사람|은분)|대신신청하(?:는사람|는분)|대신처리하(?:는사람|는분)',
 '양도인':r'양도[인자]|넘겨주는사람','양수인':r'양수[인자]|넘겨받는사람',
 '임대인':r'임대인|집주인|빌려주는사람','임차인':r'임차인|세입자|빌려쓰는사람',
 '신청인':r'신청[인자]|신청하는본인','대리인':r'(?<!법정)대리인|대신신청하는사람',
}
_OPPOSITES=[('위임자','수임자'),('양도인','양수인'),('임대인','임차인'),('신청인','대리인')]
_STAGE={'접수':'신청|접수|서류를내|신청서제출','홍보':'홍보|알리기|알려요','심사':'심사|심의|서류검토','발표':'발표|결과안내','발송':'발송|보내요','지급':'지급|입금','납부':'납부|수납','수강':'수강|강의|강좌'}
_MONTH=re.compile(r'(?<!\d)(?:(?:19|20)?\d{2}년)?(1[0-2]|0?[1-9])월(?!간|분기)')
def category(t):
    m=[k for k,r in _STAGE.items()if re.search(r,t)]
    return m[0] if len(m)==1 else ''
def _time(t):
    from fact_checks import dates,normalize
    normalized=normalize(t)
    tokens={('month',int(z)) for z in _MONTH.findall(t)}
    for _,m,d in dates(normalized):tokens.update({('month',m),('day',m,d)})
    for hour,minute in re.findall(r'(?<!\d)([01]?\d|2[0-4]):([0-5]\d)',normalized):tokens.add(('clock',int(hour),int(minute)))
    for count,unit in re.findall(r'(?<!\d)(\d{1,3})(개월|일|시간|주일)(?:이내|안에|걸리|뒤|후)',t):
        if unit=='일'and re.search(r'월'+count+'일',t):continue
        tokens.add(('elapsed',int(count),unit))
    return tokens
def _fields(txt):
    return set(LABEL.findall(tight(txt).replace('이름','성명').replace('휴대전화','연락처').replace('전화번호','연락처').replace('도장','날인')))
def _role(t):
    return {k for k,r in _PARTIES.items() if re.search(r,t)}
def verify(units,answer):
    relevant=[q for q in units if q.get('role_box') in ('step','party') and q.get('printed_owner') and q.get('printed_value')]
    if not relevant:return []
    groups=defaultdict(set);windows=defaultdict(set)
    for item in relevant:
        name=tight(item['printed_owner']);detail=tight(item['printed_value'])
        if item['role_box']=='party':
            for k in _role(name):groups[k].update(_fields(detail))
        else:
            name=category(name)
            if name:windows[name].update(_time(item['printed_value']))
    for part in re.split(r'(?<=[.?!])\s+|\n|,\s*(?=[가-힣]{2,6}(?:는|은|시))',answer):
        txt=tight(part)
        # Require a unique subject. A first party can fill in the second
        # party's name. "누구의 정보를" is distinct from "누가 쓴다".
        for a,z in _OPPOSITES:
            for k in (a,z):
                other=z if k==a else a
                if other not in groups:continue
                if not re.match(r'(?:'+_PARTIES[k]+r')(?:칸|란|쪽|의|은|는|이|가|정보)',txt):continue
                if re.search(_PARTIES[other],txt) and not re.match(r'(?:'+_PARTIES[k]+r')(?:칸|란|의)',txt):continue
                fields=_fields(txt)
                # "대리인과의 관계" is not an assertion about that
                # person's fields or who must complete the form.
                if not fields or '관계만' in txt:continue
                if fields & (groups[other]-groups.get(k,set())) and re.search('적|기입|쓰|작성|입력|써|기재|써야|넣어',txt):
                    return ['서식에서 누구의 정보를 적는 칸인지 구분해야 해요.']
        if windows:
            who=category(re.sub(r'(?:신청|접수)(?:한날)?(?:이후|후|일부터|하고나서|완료후)','',txt))
            if who:
                foreign=set().union(*(v for k,v in windows.items()if k!=who))-windows.get(who,set())
                if _time(part)&foreign:
                    return ['절차도에서 다른 단계의 날짜나 시각을 가져왔어요. 단계별로 확인해야 해요.']
    return []
