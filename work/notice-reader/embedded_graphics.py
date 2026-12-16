"""Bind OCR to the actual embedded picture, without using its sample entries
as personal instructions. All splitting is lossless; OCR isn't a source
of new titles and raw lines remain available beside the original pixels.
"""
from __future__ import annotations
import re
from itertools import groupby
from collections import defaultdict

def panels(page):
    # Many publishers save rectangular images as strips. Join touching
    # strips of the same width only. Separate boxes are distinct evidence.
    if len(page.images)>640:return []
    w,h=float(page.width),float(page.height)
    if not 1<w<20000 or not 1<h<20000:return []
    boxes=[]
    for im in page.images:
        if im.get('imagemask'):continue
        x,y,r,b=[float(im[k])/s for k,s in [('x0',w),('top',h),('x1',w),('bottom',h)]]
        if not (-.006<=x<r<=1.006 and -.006<=y<b<=1.006):continue
        if r-x<.06 or b-y<.005:continue
        boxes.append((max(0,x),max(0,y),min(1,r),min(1,b)))
    merged=[]
    for x,y,r,b in sorted(set(boxes),key=lambda v:v[1]):
        close=[i for i,(l,t,a,z) in enumerate(merged) if abs(a-r)<.0012 and abs(l-x)<.0012 and abs(z-y)<.0012]
        if len(close)==1:
            merged[close[0]][3]=b
        else:merged.append([x,y,r,b])
    return [[x,y,r-x,b-y] for x,y,r,b in merged if .003<=(r-x)*(b-y)<.68]

def inside(line,boxes):
    from photo_integrity import rect
    loc=rect(line)
    if not loc:return
    x,y,w,h=loc
    cells=[]
    for i,(l,t,a,b) in enumerate(boxes):
        dx=min(l+a,x+w)-max(x,l)
        dy=min(b+t,y+h)-max(y,t)
        if dx>0 and dy>0 and dx*dy>=.83*w*h:cells.append(i)
    if len(cells)==1:return cells[0]

UI=re.compile(r'로그인|(?:비밀|인증)번호|인증서|아이디|검색창|회원가입|마이페이지|학사정보|포털|개인정보|접속|버튼|클릭|드롭다운|눌러|누르(?:고|면|세)|체크|신청화면|신청메뉴|새창|체크박스|가입여부|학적변동|내정보|사이트|선택후|메뉴|아이콘|계정|login|password',re.I)
ART=re.compile(r'(?:[가-힣]{1,8}사진|사진자료|참고사진|활동모습|(?:자료|물품|제작|작품|교구|그림|학습지|포스터|디자인)예시|(?:그림|활동지)자료|실물예시)')
MAP=re.compile(r'노선도|위치도|위치안내|안내도|도보코스|경로도|구간도|오시는길|찾아오시는길|약도|교통통제도|교통통제계획|조감도|배치도|코스도|동선도|우회도')
SENSITIVE=re.compile(r'(?:\d{1,4}[:./~\-∼]\d|\d+\s*(?:억?원|만?원|명|세|일|월|시|분|시간|년|%|건|회|인|층|호))|@|☎|→|⇒|https?[:.]|가능|불가|필수|동의|예외|포함|까지|제외|접수|신청|방문|선택|대상|여부|확인|납부|통제|중단|금지|주의|제출|시작|마감|참여|제한|발급|등록|결제|문의|연락|고지|장소|주소|위치|해야|다[.]|요[.]|해당|경우|기한|운영|접속|버튼|로그인|하세요|누르|추가|클릭|반드시|이상|이하|미만|초과|할인')
def squeeze(s):return re.sub(r'\s+','',s)
def region_info(page,rows,boxes,native):
    buckets=defaultdict(list);tagged=[]
    for q in rows:
        v=inside(q,boxes);tagged.append(v)
        if v!=None:buckets[v].append(q)
    attr={}
    words=squeeze(native)
    native_screen=len(set(UI.findall(words)))>=2
    # A series of small pictures keyed by numbered captions. An isolated
    # numeric table, form or map isn't a gallery.
    caption_series=(3<=len(buckets)<=10 and len(re.findall(r'[①-⑳]',native))>=5 and
        1<=len(rows)<=24 and sum(bool(re.fullmatch(r'\d{2}',v['text']))for v in rows)>=4 and
        not any(SENSITIVE.search(v['text'])for v in rows)and not MAP.search(words))
    for i,lines in buckets.items():
        x,y,w,h=boxes[i]
        count=len(lines)
        label='\n'.join(q['text'] for q in lines)
        short=sum(len(squeeze(q['text']))<=16 for q in lines)
        widgets=set(UI.findall(label))
        if w*h<.43 and (len(widgets)>=3 and short>=count*.57 or native_screen and count>=4 and len(widgets)>=1 and short>=count*.57):
            kind='screen'
        elif w*h<.12 and len(boxes)>=3 and ART.search(words) and short==count and count<12:
            kind='illustration'
        elif caption_series and w*h<.18 and short==count:kind='illustration'
        elif (MAP.search(words) or MAP.search(squeeze(label)))and short>=count*.6 and count>4:kind='map'
        else:kind='picture'
        attr[i]=dict(page=page,number=i+1,box=boxes[i],kind=kind)
    return tagged,attr

def allocate(passages,records):
    """Partition only a complete sequence of embedded text lines in a
    single supplementary block. Never split prose or an ambiguous table."""
    for record in records:
        boxes=record.get('embedded_panels')
        if not boxes or record.get('kind')!='layout_lines':continue
        page=record['page']
        keys=[k for k,p in passages.items() if p['page']==page]
        ink=[k for k in keys if passages[k].get('supplemental_image')]
        if not ink or ink!=keys[-len(ink):]:continue
        native='\n'.join(passages[k]['text']for k in keys if k not in ink)
        for k in ink:
            p=passages[k];lines=p.get('ocr_lines',[])
            if not lines or not p.get('ocr',{}).get('mixed_native_ocr'):continue
            if p['text'].splitlines()!=[z['text']for z in lines]:continue
            tags,meta=region_info(page,lines,boxes,native)
            if len(set(tags))==1:
                if tags[0] is not None:p['picture']=meta[tags[0]]
                continue
            # Side-by-side thumbnails or two screenshots can have
            # interleaved baselines. Retain individual image identities
            # even when we cannot split the passage into whole pictures.
            if meta and len(tags)<=240 and any(m['kind']!='picture'for m in meta.values()):
                p['picture_lines']=[meta.get(i) for i in tags]
            if len(ink)!=1 or None in tags or len(tags)>240:continue
            parts=[(i,list(z for j,z in rows))for i,rows in groupby(zip(tags,lines),key=lambda v:v[0])]
            if not 2<=len(parts)<=9 or len(set(tags))!=len(parts):continue
            if not (all(v['kind']=='illustration'for v in meta.values()) or any(v['kind']=='screen'for v in meta.values())):continue
            if any(len(v)<2 for i,v in parts):continue
            if any(any(v.get('inline_bridge')for v in rows)for i,rows in parts):continue
            printed=[dict(p,text='\n'.join(v['text']for v in rows),ocr_lines=rows,picture=meta[i]) for i,rows in parts]
            if p['text']!='\n'.join(v['text'] for v in printed):continue
            for r in printed:r.pop('picture_lines',None)
            start=int(k.rsplit('.',1)[1])
            mapped={f'p{page}.{start+i}':v for i,v in enumerate(printed)}
            if (set(mapped)&set(passages))!={k}:continue
            out={}
            for ref,z in passages.items():
                if ref!=k:out[ref]=z
                else:out.update(mapped)
            passages.clear();passages.update(out)

def annotate(units,passages):
    for k,u in units.items():
        p=passages.get(u.get('source'),{})
        if u.get('parent_id')or not u.get('source_quality'):continue
        if p.get('picture'):u['picture']=dict(p['picture'])
        elif p.get('picture_lines'):
            active=[(v['text'],t)for v,t in zip(p['ocr_lines'],p['picture_lines']) if v['text'] in u['text']]
            if not active or any(not v for _,v in active) or squeeze(''.join(z for z,v in active))!=squeeze(u['text']):continue
            kinds={v['kind']for _,v in active}
            owners={v['number']:v['box'] for _,v in active}
            if len(kinds)!=1 or kinds=={'picture'}:continue
            u['picture']=dict(page=p['page'],number=','.join(map(str,owners)),kind=kinds.pop(),areas=list(owners.values()))
        else:continue
        weak=[]
        for row in p.get('ocr_lines',[]):
            t=row.get('text','').strip()
            if not t or t not in u['text'] or SENSITIVE.search(t):continue
            if row.get('confidence',1)<=.55 and (row.get('alternate_disagrees')or row.get('confidence',1)<=.35):
                weak.append(t)
        if weak:u['uncertain_captions']=weak

_GUIDANCE='각 묶음은 같은 쪽의 삽입 자료에서 읽은 글이다. 그림 번호가 여러 개면 서로 다른 그림의 글자가 섞일 수 있다. 화면에 적힌 예시 이름, 선택된 값과 입력 날짜를 이용자의 조건으로 해석하지 않는다. 누르거나 입력해야 할 곳과 그 조건을 본문과 맞춰 안내한다. 지도 표식만으로 경로를 만들지 않는다. 예시 사진과 주변 메뉴 이름은 나열하지 않는다. 흐린 글씨는 짐작하거나 받아쓰지 말고 그림의 용도와 읽을 수 있는 사실을 적는다. 그림에만 적힌 기한, 조건, 예외나 행동도 놓치지 않는다.'
def prompts(data,units,index):
    groups=defaultdict(list)
    for k,ids in index.items():
        if not ids or not (pic:=units[k].get('picture')):continue
        kind={'screen':'화면','illustration':'예시 그림','map':'지도','picture':'삽입 그림'}[pic['kind']]
        groups[(pic['page'],pic['number'],kind)].extend(ids)
    if any(k[-1]!='삽입 그림' for k in groups):data['삽입자료']=dict(순서='쪽, 그림 번호, 종류, 근거 번호',자료=[[*k,v]for k,v in groups.items()],읽는법=_GUIDANCE)

def errors(primary,t):
    pictures=[u for u in primary if u.get('picture')]
    if not pictures:return []
    stable=squeeze('\n'.join(q['text']for q in primary if not q.get('picture')))
    msg=squeeze(t)
    transcribed=bool(re.search(r'(?:적힌|보이는|있는|표시된)(?:작은)?(?:글자|글씨|문구)|라고(?:써|적혀|표시|적어)|라는(?:글자|단어|표시)|(?:이미지|그림|화면)(?:에|에는).{1,90}[,，/].{1,90}[,，/]',msg))
    for u in pictures:
        if u['picture']['kind'] not in ('screen','illustration'):continue
        hits={squeeze(w)for w in u.get('uncertain_captions',[]) if re.search(r'[가-힣]{2,}',w) and len(squeeze(w))>2 and squeeze(w) in msg and squeeze(w) not in stable}
        if hits and (transcribed or len(hits)>=2):
            return ['작은 그림에서 잘못 읽었을 수 있는 낱말을 늘어놓지 마세요. 확인되는 행동과 조건은 유지하고 그림을 무엇에 쓰는지 설명하세요.']
    return []

def keep_instructions(primary,text):
    """Remove a separate list that merely dictates contested labels. No
    actions, dates, field descriptions or examples may be in this tail.
    The caller revalidates the remaining sentences against all evidence.
    """
    if len(primary)!=1 or primary[0].get('picture',{}).get('kind')!='screen':return text
    if not errors(primary,text):return text
    parts=re.split(r'(?<=[.。!?])\s+',text.strip())
    if len(parts)<2:return text
    lead=' '.join(parts[:-1])
    if not re.search(r'입력|작성|선택|화면|단계|메뉴|로그인|진행|버튼',lead):return text
    m=re.fullmatch(r'(.{3,75}?)(?:이?라는|이?란)\s*(?:글자|낱말|글씨|문구)(?:도|가|는)?\s*(?:화면에\s*)?(?:적혀\s*있|표시돼|보여|나와)(?:어요|요|습니다|요[.])?[.]?',parts[-1])
    if not m or SENSITIVE.search(m[1]) or re.search(r'\d',m[1]):return text
    labels=[squeeze(w).strip('“”‘’"\x27') for w in re.split(r'[,，/]',m[1])]
    uncertain={squeeze(v)for v in primary[0].get('uncertain_captions',[])}
    if len(labels)<2 or any(len(s)<2 or s not in uncertain for s in labels):return text
    return lead
