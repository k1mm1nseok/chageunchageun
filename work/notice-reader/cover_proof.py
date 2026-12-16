"""Reconcile short cover sheets with the original text layer.

A decorative slogan read from an image cannot replace a physical title.
Disjoint form titles retain independent citations and are joined only
when they are genuinely parallel printed forms, never unseen pages.
"""
from collections import defaultdict
import re, math

def squeeze(s):return ''.join(s.split())
def clean(s):return ' '.join(s.split())

_HEAD=re.compile(r'(?:회보|소식지|알림장|안내문?|지침서|설명서|매뉴얼|요령|보고서|운영계획|시행계획|계획서|공고문?|공지|공보|백서|자료집|규정집|모집요강|뉴스레터|회의자료|회의록|브리핑|발표자료|보도자료|행동수칙|안전수칙|핸드북|규칙|가이드|지침|질의응답집|서식집)$')
_DATE=re.compile(r'[（(]?(?:제?\d{1,4}호|(?:19|20)\d\d(?:년|[./])(?:\d{1,2}(?:월|[./])?(?:(?:\d{1,2}일?|첫|두|세|네|다섯|제\d{1,2})(?:회|번?째|주차|주|호|차)?)?)?)[)）]?')
_ISSUER=re.compile(r'^[가-힣]{2,20}(?:청|군|읍|면|동|구|재단|중앙회|위원회|공단|시청|공사|센터|보건소|도서관|복지관|교육원|협의회|대학교|학교|행정복지센터|추진단|체육회)$')
_PROTECTED=re.compile(r'^[0-9ㆍ·•.]|유의|작성|작성일|신청인|접수증|예시|[^\w가-힣()\s·ㆍ\-]')

def retain(passages,native):
    lines=[clean(s)for s in native.strip().splitlines()if clean(s)]
    if not 1<=len(lines)<=10 or sum(len(t)for t in lines)>220:return
    p=next((p for p in passages.values()if p.get('page')==1 and p.get('ocr_lines')),None)
    if not p:return
    if not any(_HEAD.search(squeeze(s))for s in lines):return
    p['cover_copy']=lines

def _certify(pairs,keys,units,core):
    if not pairs:return
    v=core.title_from([dict(i=i,q=q)for i,q in pairs],keys,units)
    if not v or len(v['spans'])!=len(pairs):return
    if any(e['id']!=keys[i-1]or squeeze(e['quote'])!=squeeze(s)for e,(i,s)in zip(v['spans'],pairs)):return
    return v

def cover(passages,keys,units,core,current):
    p=next((p for p in passages.values()if p.get('page')==1 and p.get('cover_copy')),None)
    if not p or len(keys)<2 or not any(v['page']>1 for v in passages.values()):return
    original=p['cover_copy']
    evidence=[]
    for raw in original:
        s=squeeze(raw)
        opts=[w for w in p['ocr_lines']if squeeze(w.get('text','')).strip('^•●⬤■□▪')==s]
        if len(opts)!=1:continue
        box=opts[0]['box']
        if len(box)!=4 or not all(isinstance(x,(int,float))and 0<=x<=1 for x in box):continue
        x,y,w,h=box
        matches=[j for j,k in enumerate(keys,1) if units[k]['page']==1 and s in squeeze(units[k]['text'])and
                 not units[k].get('parent_id')and units[k].get('kind')=='text']
        if len(matches)!=1:continue
        if re.fullmatch(r'(?:[가-힣]\s+){2,}[가-힣]',raw):raw=s
        evidence.append((matches[0],raw,x,y,w,h))
    titles=[a for a in evidence if a[3]<.6 and 4<=len(squeeze(a[1]))<=55 and a[4]>=.23 and a[5]>=.029 and
            abs(a[2]+a[4]/2-.5)<.16 and _HEAD.search(squeeze(a[1]))]
    if len(titles)!=1:return
    main=titles[0];j,q,x,y,w,h=main
    prev=squeeze(current.get('text',''))if current else ''
    if squeeze(q)in prev:
        # A model can bind a decorative image caption, the actual title
        # and the publisher to one line. Never remove a competing title
        # or a native qualifier. Require exact OCR boxes for every token,
        # an independently confirmed issue date and a lower imprint.
        addresses=(current or {}).get('spans')or[]
        confirmed={squeeze(v[1])for v in evidence}
        if not addresses or len(confirmed)!=len(original) or any(v.get('page')!=1 for v in addresses):return
        pieces=[squeeze(v.get('quote',''))for v in addresses]
        head=squeeze(q)
        if ''.join(pieces)!=prev or head not in pieces:return
        ornaments=set(pieces)-confirmed
        if not ornaments or len(ornaments)>2:return
        for phrase in ornaments:
            lines=[z for z in p['ocr_lines'] if squeeze(z.get('text',''))==phrase]
            if len(lines)!=1 or _HEAD.search(phrase)or re.search(r'\d|년도|공고|수정|변경|신청|분기|분야|계획|추가|모집|주차',phrase):return
            glyph=lines[0].get('box',[])
            if len(glyph)!=4 or not all(isinstance(a,(int,float))and 0<=a<=1 for a in glyph):return
            if not (glyph[1]+glyph[3]<y and glyph[3]<h*.8 and glyph[2]<w*.86):return
        if any(v!=head and not _DATE.fullmatch(v) and not _ISSUER.fullmatch(v) for v in confirmed):return
        if not (any(_DATE.fullmatch(v)for v in confirmed) and any(_ISSUER.fullmatch(v)for v in confirmed)):return
        prev='' 
    # Preserve a competing printed headline. An unmatched decorative string
    # with no support in this page's native lines can be replaced.
    if prev and (prev in squeeze(''.join(original))or _HEAD.search(prev)):return
    front=[a[0:2]for a in evidence if _DATE.fullmatch(squeeze(a[1]))]
    tail=[a[0:2]for a in evidence if a[3]>max(.63,y+h)and _ISSUER.fullmatch(squeeze(a[1]))]
    if len(front)>1 or len(tail)>1:return
    pairs=tail+[(j,q)]+front
    return _certify(pairs,keys,units,core)

_FORM=re.compile(r'^.{2,43}(?:신청서|신고서|등록서|청구서|지원서|접수서)$')
def forms(passages,keys,units,core,current):
    if not current or current.get('multiple') or not _FORM.fullmatch(squeeze(current.get('text',''))):return
    pages=defaultdict(dict)
    for j,k in enumerate(keys,1):
        u=units[k];p=passages.get(u.get('source'))
        if u.get('page',0)>3 or not p or any(u.get(z)for z in('source_quality','diagram_context','column','unresolved_columns','parent_id')):continue
        geom=p.get('page_geometry')or{}
        w=geom.get('width',0);h=geom.get('height',0)
        if not w or not h:continue
        for a in u.get('layout_evidence',[]):
            if a.get('origin')or a.get('parallel_segments')or a.get('reading_order_inferred'):continue
            t=clean(a.get('text',''));q=squeeze(t)
            if not _FORM.fullmatch(q)or _PROTECTED.search(t)or q not in squeeze(u.get('text','')):continue
            rect=a.get('bbox')
            if not rect or len(rect)!=4 or any(not isinstance(v,(int,float))or not math.isfinite(v) for v in rect):continue
            x,y,r,b=rect
            if y>.22*h or (b-y)<.016*h or r-x<.21*w or abs((x+r)/(2*w)-.5)>.16:continue
            if not any(squeeze(x)==q for x in u['text'].splitlines()):continue
            pages[u['page']].setdefault(q,(j,t))
    if not 2<=len(pages)<=3 or sorted(pages)!=list(range(1,len(pages)+1)) or any(len(p)!=1 for p in pages.values()):return
    pairs=[next(iter(pages[n].values()))for n in sorted(pages)]
    if squeeze(pairs[0][1])!=squeeze(current['text'])or len(set(squeeze(t)for _,t in pairs))!=len(pairs):return
    # Require actual printed form signatures or edition labels on every page,
    # not just a list of attachments or a guide to filling in the fields.
    for page in pages:
        words=squeeze(''.join(p.get('text','')for p in passages.values()if p['page']==page))
        if not re.search(r'서명|[)）]인|날인|또는인|서식[)）\]]|접수번호|신청인',words):return
    v=_certify(pairs,keys,units,core)
    if v and v.get('multiple'):return v
def folded_face(passages,keys,units,core):
    """One proved heading on a physically distinct large-font cover."""
    if not keys:return
    it=units[keys[0]]
    p=passages.get(it.get('source'),{})
    boxes=p.get('verified_fold_face')
    if not boxes or p.get('page')!=1 or not it.get('column') or p.get('column')!=it.get('column'):return
    if len([a for a in passages.values()if a.get('page')==1 and a.get('verified_fold_face')])!=1:return
    if any(it.get(k)or p.get(k)for k in ('source_quality','layout_cells','ocr','table_context','unreadable_page','incomplete_extraction','unresolved_columns')):return
    label=p.get('panel_heading','')
    if not 4<=len(squeeze(label))<=84 or squeeze(label)!=squeeze(it.get('text','')):return
    if not re.search(r'안내|공고|지원|제도|지침|매뉴얼|수칙|방법|교육|대책|절차|안전|이용',label):return
    selected=[a for a in p.get('layout_evidence',[])if a['bbox']in boxes]
    if len(selected)!=len(boxes)or [a['bbox']for a in selected]!=boxes:return
    if squeeze(''.join(a['text']for a in selected))!=squeeze(label):return
    return _certify([(1,label)],keys,units,core)

def enhance(result,keys,units,core):
    p=result.get('passages')or{}
    orig=result.get('printed_title')
    import form_head
    first=form_head.select(p,keys,units,core,orig)
    if first:
        result['title']=first['text'];result['printed_title']=first
        return
    import press_face
    updated=press_face.recover(p,keys,units,core,orig) or checkbox_face(p,keys,units,core,orig) or folded_face(p,keys,units,core) or cover(p,keys,units,core,orig) or forms(p,keys,units,core,orig)
    if not updated and not orig and result.get('title','') in ('','공문서 쉬운 안내','공문서 안내','쉬운 설명'):
        updated=native_title(p,keys,units,core) or form_plate(p,keys,units,core) or table_plate(p,keys,units,core)
    if updated:
        result['title']=updated['text'];result['printed_title']=updated
    try:
        import heading_band
        if title:=heading_band.choose(result,keys,units,core):
            result['title']=title['text']
            result['printed_title']=title
    except (TypeError,AttributeError,IndexError,ArithmeticError,ValueError,KeyError):
        return

# Restore a strong native document heading when the generated headline
# has no valid quote. Require a unique self-contained physical line before
# any substantive passage, and a reproducible locator. Never infer a name.
_EDITION=re.compile(r'(?:[가-힣A-Za-z]{1,30}(?:공고|고시|예고|통지|공문)?제?\d{2,4}[-~]\d{1,7}호|[<〈【\[]?(?:별지|서식|붙임)(?:서식)?제?\d{1,2}호?(?:서식)?[>〉】\]]?|본문|부칙|연혁)')
_PHYSICAL=re.compile(r'(?:공고문?|(?:행정|입법|시행|변경)?예고|통지서|신고서|결정서|신청서|확인서|수칙|안내문?|안내서|계획서?|조례|고시|일정표|시간표|모집요강|신청요강|규칙|매뉴얼|신청안내|대비표|공지사항)[\]）)】〉]?$')
def native_title(p,keys,units,core):
    for i,k in enumerate(keys[:4],1):
        u=units[k]
        if u.get('page')!=1 or u.get('kind')not in ('text','section_heading'):return
        item=p.get(u.get('source'))
        if not item or item.get('page')!=1 or any(u.get(t)or item.get(t)for t in (
            'ocr','ocr_lines','unreadable_page','unresolved_columns','source_quality','column',
            'incomplete_extraction','extraction_warnings','ambiguous_panel','diagram_context','table_cells')):return
        line=clean(u['text'].strip().split('\n',1)[0])
        if _EDITION.fullmatch(squeeze(u['text'])):continue
        if not (5<=len(squeeze(line))<=77 and _PHYSICAL.search(squeeze(line))):return
        if re.search(r'^[※◯○☑●▪\-•]|\d[.)]\s*[가-힣]|[：:!?]|(?:예시|견본|샘플|붙임|예제|제출처|참고용)',line):return
        # Use the original span, not a similar heading in another table.
        if squeeze(item.get('text','')).count(squeeze(line))!=1:return
        matches=[z for z in item.get('layout_evidence',[])if squeeze(z.get('text',''))==squeeze(line)]
        if len(matches)!=1:return
        hit=matches[0]
        if any(hit.get(k) for k in ('parallel_segments','reading_order_inferred','origin')):return
        geom=item.get('page_geometry')or{}
        if not geom.get('width') or not geom.get('height'):return
        w,h=geom['width'],geom['height']
        rect=hit.get('bbox')or[]
        if len(rect)!=4 or not all(isinstance(n,(int,float))and math.isfinite(n)for n in [w,h,*rect]):return
        l,t,r,b=rect
        if not (0<=l<r<=w and 0<=t<b<=.27*h and b-t>=max(12,.016*h)
                and r-l>=.15*w and abs(l+r-w)<.122*w):return
        # A visually adjacent continuation may be a qualifier like 'revised'.
        for v in p.values():
            if v.get('page')!=1:continue
            for a in v.get('layout_evidence',[]):
                box=a.get('bbox')or[]
                if len(box)!=4 or box==rect:continue
                if (box[1]<b and box[3]>t and abs(box[1]-t)<.5*(b-t))or (
                        0<=box[1]-b<.94*(b-t) and box[3]-box[1]>=.88*(b-t) and abs(box[0]+box[2]-w)<.16*w):
                    return
        return _certify([(i,line)],keys,units,core)

# A top caption may physically share cells with a table or form. Treat
# location and size as guardrails only. Quotes still go through title_from.
def _frame(box,w,h):
    return isinstance(box,(list,tuple))and len(box)==4 and all(
        isinstance(x,(int,float))and math.isfinite(x)for x in [*box,w,h])and (
        0<=box[0]<box[2]<=w+1 and 0<=box[1]<box[3]<=h+1)

def _blocked_plate(x):
    return any(x.get(k)for k in ('ocr','ocr_lines','unreadable_page','unresolved_columns','source_quality',
                                'incomplete_extraction','extraction_warnings','ambiguous_panel','diagram_context'))

_TABLE_CAPTION=re.compile(r'^(?:[가-힣A-Z\d() ].{1,45}(?:시간표|일정표|노선도|요금표|계획표|배차표|운행표|운행일정)|(?:제?\d+(?:[-.]\d+)?(?:호차|번차량|호선|노선)|[가-힣]{2,10}방면)[(（][가-힣\dA-Za-z/.·ㆍ,~\-→]{2,38}[)）])$')
def table_plate(p,keys,units,core):
    if not keys:return
    u=units[keys[0]]
    v=p.get(u.get('source'))or{}
    if u.get('kind')!='table_row' or u.get('page')!=1 or _blocked_plate(v) or _blocked_plate(u):return
    if v is not next(iter(p.values()),None)or not v.get('table_context'):return
    raw=v.get('text','').strip().split('\n',1)[0]
    line=clean(raw)
    if not _TABLE_CAPTION.fullmatch(squeeze(line))or re.search('[?:：]|예시|예제|참고용|샘플|붙임',line):return
    for other in p.values():
        if other is v:continue
        q=squeeze(other.get('text','').strip().split('\n',1)[0])
        if _TABLE_CAPTION.fullmatch(q)and q!=squeeze(line):return
    ctx=v['table_context'][0];headers=ctx.get('columns')or[]
    boxes=ctx.get('header_boxes')or[]
    if len(headers)<2 or {squeeze(t)for t in headers if isinstance(t,str)}!={squeeze(line)}or len(boxes)!=1:return
    if len(ctx.get('rows',[]))<2 or not all(isinstance(t,str)for t in headers):return
    geometry=v.get('page_geometry')or{};w,h=geometry.get('width'),geometry.get('height')
    rect=boxes[0]
    if not _frame(rect,w,h) or rect[2]-rect[0]<.48*w or rect[-1]>.24*h:return
    first=(v.get('layout_evidence')or[{}])[0];box=first.get('bbox')
    if not _frame(box,w,h) or squeeze(first.get('text',''))!=squeeze(line)or first.get('reading_order_inferred'):return
    if (box[0]<rect[0]-1 or box[1]<rect[1]-1 or box[2]>rect[2]+1 or box[3]>rect[3]+1
        or abs(box[0]+box[2]-rect[0]-rect[2])>.09*w):return
    return _certify([(1,line)],keys,units,core)

_FORM_TAG=re.compile(r'^[□■◆▪]?[가-힣ㆍ·()]{2,34}(?:규칙|규정|시행령|법|조례|지침)\[별지제?\d+호(?:의\d+)?서식\](?:[<〈](?:개정|신설|전문개정)[\d.]+[〉>])?$')
_FORM_END=re.compile(r'(?:납부서|신고서|신청서|사유서|의견서|통지서|증명서|확인서|청구서|동의서|의뢰서|내역서|영수증)$')
_BLANK=re.compile(r'^\(\s*(?:년(?:\s*(?:도|귀속))?|회|차|분기|월)\s*\)\s*')
def form_plate(p,keys,units,core):
    if len(keys)<2:return
    pre,u=(units[k]for k in keys[:2])
    v=p.get(u.get('source'))or{}
    if pre.get('page')!=1 or u.get('page')!=1 or u.get('kind')!='text' or _blocked_plate(v)or _blocked_plate(u):return
    if not _FORM_TAG.fullmatch(squeeze(pre.get('text','')))or any(w.get('page',1)>1 for w in p.values()):return
    g=v.get('page_geometry')or{};w,h=g.get('width'),g.get('height')
    large=[]
    for part in v.get('layout_evidence',[]):
        box=part.get('bbox')
        if not _frame(box,w,h):return
        l,t,r,b=box
        if t>.20*h or b-t<max(13,.016*h):continue
        if abs(l+r-w)>.15*w or b>.24*h or r-l<.11*w or part.get('reading_order_inferred')or part.get('origin'):return
        line=clean(part.get('text',''))
        if not large:line=_BLANK.sub('',line)
        if not re.fullmatch(r'[가-힣A-Za-z][가-힣A-Za-z ㆍ·]{3,40}',line)or re.search(
                r'예시|작성방법|샘플|신청인|참고용|신청자|작성예|관리번호|[가-힣]니다$',line):return
        if squeeze(u.get('text','')).count(squeeze(line))!=1:return
        large.append((box,line))
    if not 1<=len(large)<=2 or not _FORM_END.search(squeeze(large[-1][1])):return
    if len(large)==2:
        (a,first),(b,second)=large
        size=a[-1]-a[1]
        if not (-.38*size<=b[1]-a[3]<=size and abs(a[0]+a[2]-b[0]-b[2])<.075*w and
                .83*size<=b[3]-b[1]<=1.20*size)or _FORM_END.search(squeeze(first)):return
    return _certify([(2,line)for _,line in large],keys,units,core)

# Multi-choice legal forms put the application type in a shared cell.
# Preserve the complete physical header and its evidence. Only empty
# checkboxes are typography, marked or ambiguous forms remain untouched.
_FORM_RULE=re.compile(r'^[■□▣]?(?P<law>[가-힣ㆍ·()]{1,48})?\[(?P<label>별지(?:제)?\d+(?:의\d+)?호?서식)(?P<sub>부표(?:\d+)?)?\]')
_CHOICE_END=re.compile(r'신청서|신고서|명세서|청구서|확인서|등록서|요청서|동의서|승인서')
_EMPTY=re.compile(r'\[\s*\]')
def _choice_face(p,number,keys,units,core,positions):
    if len(positions)<2:return
    first=positions[:6]
    groups=[]
    for i in first:
        u=units[keys[i-1]];r=p.get(u.get('source'))
        if not r or r.get('page')!=number:return
        if r not in groups:groups.append(r)
    rules=[(i,_FORM_RULE.match(squeeze(units[keys[i-1]]['text'])))for i in first[:3]]
    match=[v for j,v in rules if v]
    if len(match)!=1:return
    ident,sub=match[0].group('law','label'),match[0]['sub']
    g=groups[0].get('page_geometry')or{}
    w,h=g.get('width'),g.get('height')
    candidates={}
    for r in groups:
        if r.get('page_geometry')!=g or r.get('column'):return
        for l in r.get('layout_evidence',[]):
            b=l.get('bbox')
            if not _frame(b,w,h):return
            x,y,right,bot=b
            if y>h*.18 or bot-y<max(13,.016*h):continue
            line=clean(l.get('text',''))
            if not _EMPTY.search(line) and not _CHOICE_END.fullmatch(line):continue
            if _blocked_plate(r):
                # A warning about a neighboring grid remains on the page.
                # Prove physical separation; never trust a heading IN it.
                obstacle=r.get('layout_cells',[])
                notes=r.get('extraction_warnings') or []
                if not notes or not obstacle or _blocked_plate(dict(r,extraction_warnings=[])):return
                if any('표에서 빈 칸' not in q for q in notes):return
                if any(not _frame(c.get('bbox'),w,h) or not (
                     c['bbox'][3]+1<y or c['bbox'][1]>bot+1)for c in obstacle):return
            if l.get('origin')or l.get('parallel_segments')or l.get('reading_order_inferred'):return
            if not re.fullmatch(r'[가-힣A-Za-z0-9 /[\]()ㆍ·\-]+',line) or re.search(
                r'서명|성명|등록번호|주소\s*[\[:：]|날인|여부|처리기간|신청인|예시|작성방법|\[[^]\s]',line):return
            candidates[tuple(b)]=line
    ordered=sorted(candidates.items(),key=lambda a:(a[0][1],a[0][0]))
    if not ordered:return
    if len(ordered)==1:
        (x,y,r,b),s=ordered[0]
        if abs(x+r-w)>.17*w or r-x<w*.26 or len(_EMPTY.findall(s))<2:return
        if not re.search('(?:'+_CHOICE_END.pattern+')$',squeeze(s)) or ('/'not in s and not re.search(r'\]\s*[, ]',s)):return
        shaped=re.sub(r'\s*([()])\s*',lambda m:'('if m[1]=='(' else ') ',_EMPTY.sub('',s))
        shaped=re.sub(r']\s*(?=\))','',shaped)
        shaped=clean(shaped)
        phrases=[s]
    else:
        rows=[v for v in ordered if _EMPTY.search(v[1])]
        end=[v for v in ordered if _CHOICE_END.fullmatch(v[1])]
        if not (2<=len(rows)<=4 and len(end)==1 and len(rows)+1==len(ordered)):return
        (x,y,r,b),tail=end[0]
        t=rows[0][0][1];bottom=rows[-1][0][-1]
        left=rows[0][0][0];size=rows[0][0][3]-t
        if abs(left+r-w)>.19*w or left>.26*w or x<.58*w or abs(t+bottom-y-b)>1.3*size:return
        if not .73*size<=b-y<=1.35*size:return
        if any(abs(a-left)>.08*w or c>x+1 or not .75*size<=d-l<=1.35*size or
               not s.endswith(']') for (a,l,c,d),s in rows):return
        if any(not -.27*size<=v[0][1]-a[0][3]<1.2*size for a,v in zip(rows,rows[1:])):return
        choices=[z.strip() for _,line in rows for z in _EMPTY.split(line) if z.strip()]
        if not 2<=len(choices)<=9 or len(set(choices))!=len(choices):return
        shaped=', '.join(choices)+' '+tail
        phrases=[line for _,line in rows];phrases[-1]+=' '+tail
    if not 5<=len(shaped)<=116 or squeeze(re.sub(r'[][,\s]','',shaped))!=re.sub(r'[][,\s]','',''.join(phrases)):return
    pairs=[]
    for phrase in phrases:
        found=[i for i in first if any(squeeze(t)==squeeze(phrase)for t in units[keys[i-1]].get('text','').splitlines())]
        if len(found)!=1:return
        u=units[keys[found[0]-1]]
        if _blocked_plate(u)or u.get('kind')!='text':return
        pairs.append((found[0],phrase))
    if number>1:
        # For a supplemental sheet certify the quote separately. The normal
        # headline routine rejects a main heading after the second page.
        ev=core.original_spans([dict(i=i,q=q)for i,q in pairs],keys,units)
        if not ev or len(ev)!=len(pairs) or any(a['page']!=number or a['id']!=keys[i-1] or
             squeeze(a['quote'])!=squeeze(s) for a,(i,s)in zip(ev,pairs)):return
    else:
        checked=_certify(pairs,keys,units,core)
        if not checked:return
        ev=checked['spans']
    return dict(text=shaped,spans=ev,reference=ident,appendix=sub)
def checkbox_face(p,keys,units,core,current):
    if not keys or (current and current.get('multiple')):return
    by_page=defaultdict(list)
    for i,k in enumerate(keys,1):
        page=units[k].get('page')
        if page in (1,2,3,4):by_page[page].append(i)
    main=_choice_face(p,1,keys,units,core,by_page[1])
    if not main or main['appendix']:return
    if current and not {s.get('id')for s in current.get('spans',[])}.issubset({s['id']for s in main['spans']}):return
    out=dict(text=main['text'],spans=main['spans'])
    if main['reference'][0]:
        for page in sorted(by_page):
            if page<2:continue
            sub=_choice_face(p,page,keys,units,core,by_page[page])
            if not sub or sub['reference']!=main['reference'] or not sub['appendix']:continue
            text=out['text']+' / '+sub['text']
            if len(text)<=119 and len(out['spans'])+len(sub['spans'])<=6:
                out=dict(text=text,spans=out['spans']+sub['spans'],multiple=True)
    return out
