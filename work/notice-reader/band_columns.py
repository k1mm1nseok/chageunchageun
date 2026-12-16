"""Separate two independently labelled panels *below* a wide poster heading.

A full-width headline or graphic above a narrow column pair can erase
the gutter in whole-page projection. Find the aligned pair, require that
a lane remains empty to the bottom in two PDF decoders, and reconstruct
every source line before changing the reading order. Exclude forms,
comparison grids, keys/values and arbitrary left/right groupings.
"""
from collections import Counter
from statistics import median
import re
from panel_flow import compact,match,merge

FIELD=re.compile(r'^(?:(?:신청|지원|응모|입주|수강|참여|참가|이용|제출|수혜|접수|행사|사용|교육|발급|운영|추천|선발|공모|모집|활동|접종|구비|선정|사업|구매|지급|준비|진행|공급|이수|등록|필요|대여|발표|접속|취소|수령|협조|참고|준수|기타|유의|주의|제한|기본|문의|당부|납부|예약|추가|예방|안전|면제|급여|퇴실|입실|상담)?(?:조건|기준|금액|대상자?|자격|장소|일시|일정|개요|기간|방법|안내|시간|일자|내용|절차|순서|방식|요건|서류|물품|사항|경로|유의점|기한)|신청서류|준비물|문의처?|자주묻는질문|알아두세요|꼭확인하세요|참고하세요|이렇게신청하세요|문의전화|접수처|지원금|신청하기)$')
def key(v):return compact(v['text']).strip('()■□◈▪◆•·●○❍※:：!▶▷-')
def height(v):return v['bbox'][3]-v['bbox'][1]
def cy(v):return (v['bbox'][1]+v['bbox'][3])*.5
def is_pair(x,y,w):
    return (x['bbox'][0]<=.34*w and y['bbox'][0]>=.4*w
        and .65<=height(x)/max(height(y),.01)<=1.55
        and abs(cy(x)-cy(y))<=.6*max(height(x),height(y)) and key(x)!=key(y)
        and y['bbox'][0]-x['bbox'][0]>.27*w)
def side_ok(panel,head,w):
    if len(panel)<4 or key(min(panel,key=lambda v:v['bbox'][1]))!=key(head):return False
    body=[v for v in panel if not FIELD.fullmatch(key(v))]
    if len(body)<3:return False
    special=compact(''.join(v['text']for v in body))
    if len(special)<36 or len(re.findall('[가-힣]',special))<22:return False
    if re.search(r'변경전|변경후|수정전|수정후|개정안|구분항목|합계비고|서명또는|서명란',special):return False
    # Ordinary table columns with short values are not paragraphs.
    if sum(len(key(v))>=10 and v['bbox'][2]-v['bbox'][0]>=.13*w for v in body)<2:return False
    return any(re.search(r'하고|한함|이후|하는|니다|경우|까지|부터|신청|가능|필요|세이상|필수|해야|접수|제출|이용|방문|대상|제공|참여|포함|준비|유의|소지|지참|등록',key(v))for v in body)

def independent(rows,physical,boundary,middle,w):
    a=[[v for v in t if cy(v)>boundary]for t in (rows,physical)]
    if not all(a):return
    left=max((v['bbox'][2] for p in a for v in p if v['bbox'][0]<middle),default=w)
    right=min((v['bbox'][0] for p in a for v in p if v['bbox'][0]>=middle),default=0)
    if not .34*w<=left<right<=.78*w or right-left<.023*w:return
    if not left<=middle<=right:return
    for side in (False,True):
        counter=[Counter(compact(''.join(v['text'] for v in t if (v['bbox'][0]<middle)==side)))for t in a]
        if not counter[0] or counter[0]!=counter[1]:return
    return (left+right)/2

def plan(rows,w,h,source,rec,tables):
    if not (300<=w<=2450 and 10<=len(rows)<=175) or tables or rec.get('column_plan'):return
    labels=[v for v in rows if FIELD.fullmatch(key(v))]
    if not 2<=len(labels)<32:return
    physical=rec.get('lines')or []
    if not physical:return
    ordered=sorted(rows,key=lambda v:(cy(v),v['bbox'][0]))
    for a in sorted(labels,key=cy):
        for b in labels:
            if not is_pair(a,b,w):continue
            y=min(a['bbox'][1],b['bbox'][1]);scale=min(height(a),height(b))
            above=[v for v in ordered if v['bbox'][3]<=y]
            if len(above)<1 or len(above)>40:continue
            after=[v for v in ordered if v not in above]
            if min(v['bbox'][1]for v in after)<y-.25*scale:continue
            end=max(v['bbox'][3]for v in above)
            if y-end<max(.013*h,.8*scale):continue
            if not all(any(key(v)==key(head) and abs(v['bbox'][0]-head['bbox'][0])<.025*w and
                    abs(cy(v)-cy(head))<.65*scale for v in physical) for head in (a,b)):continue
            tests=[v['bbox'][2]+w*.01 for v in after if .34*w<=v['bbox'][2]<=.695*w]
            accepted=[]
            for anchor in sorted(set(tests),key=lambda d:abs(w*.5-d)):
                cut=independent(ordered,physical,(y+end)/2,anchor,w)
                if not cut:continue
                if not .385*w<=cut<=w*.645:continue
                l=[v for v in after if v['bbox'][0]<cut];r=[v for v in after if v['bbox'][0]>cut]
                if not (side_ok(l,a,w)and side_ok(r,b,w)):continue
                if abs(max(map(cy,l))-max(map(cy,r)))>.32*h:continue
                accepted.append((cut,l,r))
            if len({z[0]for z in accepted})!=1:continue
            if not match(rows,source):return
            cut,l,r=accepted[0]
            parts=[merge(l,cut),merge(r,w-cut),merge(above,w)]
            if Counter(compact(source))!=Counter(compact(''.join(x['text']for p in parts for x in p))):return
            return dict(panels=parts,cuts=[cut],split=cut,width=w,fold_count=2,
                        title_banner=True,paired_band=True,band_begin=y,verified_glyph_count=len(compact(source)))

def content(plan):
    panels=plan['panels'];out=[]
    def emit(lines,j,title=False):
        if not lines:return
        z='\n'.join(v['text']for v in lines)
        a=min(v['bbox'][1] for v in lines);b=max(v['bbox'][3]for v in lines)
        meta=dict(column=j+1,print_span=[a,b],reading_layout='paired_fields')
        if title and 4<=len(compact(z))<=110:meta['panel_heading']=z
        out.append((z,meta))
    main=median(height(v)for side in panels[:2]for v in side)
    mast=panels[2]
    cuts=[i for i,v in enumerate(mast)if height(v)>=max(1.45*main,.7*max(map(height,mast)))]
    if cuts and cuts==list(range(cuts[0],cuts[-1]+1)):
        emit(mast[:cuts[0]],2)
        emit(mast[cuts[0]:cuts[-1]+1],2,True)
        emit(mast[cuts[-1]+1:],2)
    else:emit(mast,2)
    for j,side in enumerate(panels[:2]):
        fields=[i for i,v in enumerate(side) if FIELD.fullmatch(compact(re.split(' {3,}',v['text'])[0]).strip('■□◈▪◆•·●○❍※:：!▶▷-')) and height(v)>.75*main]
        segments={0}
        for i in fields:
            # A vertically centred label can start *below* the first
            # line of its own value. Include that line, not a neighbour.
            k=i;head=side[i]
            while k>0 and k-1 not in fields:
                prev=side[k-1]
                if prev['bbox'][0]<head['bbox'][2] or prev['bbox'][3]<head['bbox'][1]:break
                k-=1
            if k>0 and side[k]['bbox'][1]-side[k-1]['bbox'][3]>.38*main:segments.add(k)
        points=sorted(segments)+[len(side)]
        for a,b in zip(points,points[1:]):
            items=side[a:b]
            if a not in fields and len(items)>1 and a+1 in fields:
                items=[items[1],items[0]]+items[2:]
            emit(items,j)
    return out
