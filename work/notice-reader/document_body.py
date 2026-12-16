"""Keep navigation and administrative matter outside the reading pipeline.

Classify complete source blocks, never isolated keywords inside an instruction.
The original PDF and reference keys are immutable. Unknown blocks stay in scope.
"""
import copy
import re
from collections import defaultdict

BANNER = re.compile(r'이(?:누리집|홈페이지|사이트)(?:은|는)대한민국(?:의)?공식전자정부(?:누리집|홈페이지|사이트)입니다[.!]?')
MENU = re.compile(
    r'이용안내|문서보기프로그램|뷰어다운로드|저작권정책|개인정보처리방침|개인정보보호정책|'
    r'기관소개(?:\(직원검색[,，]약도등\))?|정부[·ㆍ]지자체기관정보\(정부24\)|'
    r'이메일무단수집거부|사이트맵|누리집안내|찾아오시는길|직원검색|이용약관|'
    r'(?:소속|산하|유관|관련)기관(?:누리집|홈페이지)|관련사이트|패밀리사이트|'
    r'본문바로가기|주메뉴바로가기|전체메뉴|메뉴열기|메뉴닫기')
PRINT_DATE = re.compile(r'^\d{2,4}[./-]\s*\d{1,2}[./-]\s*\d{1,2}\.?\s+(?:오[전후]\s*)?\d{1,2}:\d\d(?:\s+[AP]M)?\s+')
PRINT_URL = re.compile(r'https?://\S+\s+(\d+)\s*/\s*(\d+)',re.I)
RIGHTS = re.compile(r'(?:©|ⓒ|copyright).{0,120}all\s+rights?\s+reserved\.?',re.I)
# A contact by itself is never a footer. Only recognize a bounded address block
# signed with a copyright line and containing no service-specific instructions.
COMMON = re.compile(r'(?:본관\s*[:：]|별관\s*[:：]|우편번호|\(우\)|\[?\d{5}\]?\s|정부민원안내콜센터|정부민원콜센터|대표전화|대표번호|팩스|FAX)',re.I)
IMPORTANT = re.compile(r'신청|제출|회신|접수처|방문|납부|결제|지급|발급|등록|기한|마감|서류|문의|전담|담당|자격|기준일|대상|제외|다만|예외|필수|불가|금지|까지|이내|유의|조건|지원금|\d+(?:만?원|%)')
ADMIN_ACTION = re.compile(r'제출|신청|회신|접수(?:처|기간|방법)|납부|지급|기한|마감|변경|대상|제외|붙임|첨부|까지|기간|예외|경우|불가|금지|해야|바랍니다|필수|\d+(?:만?원|%)')


def compact(text):
    return re.sub(r'\s+', '', text)


def menu_only(text):
    rest=re.sub(r'[|｜/•·,>]+','',MENU.sub('',text))
    return not rest and len(MENU.findall(text))>=2


def institutional_footer(text):
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    return bool(lines and RIGHTS.fullmatch(lines[-1]) and
                not IMPORTANT.search(compact(text)) and
                all(COMMON.match(line) for line in lines[:-1]))


def dispatch_page(group):
    # Scanned official letters often have a whole page of addressees and routing
    # stamps. Require independent signs of both, and keep the page one click away.
    text=compact(' '.join(p['text'] for _,p in group))
    return (not ADMIN_ACTION.search(text) and '수신자' in text and text.count(',')>=8
            and len(re.findall('협회|조합|위원회|공사|공단|연합회|청장|시장|군수|구청장',text))>=6
            and re.search('전결|결재|협조자',text) and '시행' in text and '접수' in text
            and re.search(r'(전화|전송|팩스)\d',text))


# Printed forms often have a production imprint immediately below a signature
# or a required attachment. Match the entire final line(s), not the paragraph.
IMPRINT = re.compile(
    r'(?:\d{3,5}-\d+[A-Z]?(?:\(\d+\))?)?\d{3}(?:mm|㎜)×\d{3}(?:mm|㎜)'
    r'(?:\d{2,4}\.\d{1,2}\.\d{1,2}\.?승인)?'
    r'[\[(]?(?:백상지|신문용지|중질지|재생용지)[()\[\]0-9g/㎡m²또는중질지백상재활용품.]+',re.I)
SKIP = re.compile(r'^(?:본문(?:내용|으로)?|(?:주|메인|대)?메뉴)바로가기')
FRAME_END = re.compile(r'^(?:(?:목록)?게시판\((?:다음글|이전글),|이전글.{1,140}다음글|다음글.{1,140}이전글|'
                       r'(?:콘텐츠)?만족도조사|(?:현재|이)?페이지에서제공하는정보.{0,32}만족|열람하신정보에대해만족|'
                       r'메뉴관리부서.{1,140}만족|공공저작물자유이용허락표시공공누리)')
POST = re.compile(r'(?:작성자.{0,45}(?:조회수|작성일)|담당부서.{0,100}등록일.{0,45}조회)')
SHARE = re.compile(r'공유하기.{0,50}(?:페이스북|카카오|트위터|인쇄|블로그)|인쇄하기공유하기|(?:트위터|페이스북).{0,12}공유하기')
# Protect actionable content even if it is outside an inferred website frame.
SUBSTANCE = re.compile(
    r'\d+(?:만원|억원|개월|세이[상하]|일이내|%|원(?:이하|이상|까지|부터))|'
    r'\d{1,2}(?:월|[./-])\d{1,2}일?(?:부터|까지|~|\()|\d{1,2}:\d{2}|'
    r'문의(?:처|전화|사항|[：:])|전담|☎|\d{2,4}-\d{3,4}-\d{4}|'
    r'기한|마감|해야|바랍니다|하세요|됩니다|입니다[.!]|불가|제외|예외|경우|유의사항|다만|이내|필수|'
    r'(?:신청|납부|제출|접수|회신|등록)(?:기간|대상|방법|일시|자격|[처일][:：]|[은는을이])|'
    r'(?:지원|선정|소득)(?:기준|대상|한도)|(?:가능|금지|제한|대상)[:：]|[①-⑳]|^※|^제\d+조')
NEXT_POST = re.compile(r'^(?:목록게시판\([^)]*\))?(?:이전글.{1,150}다음글|다음글.{1,150}이전글)')
def trim_tail(p):
    lines=p['text'].splitlines()
    for count in (1,2):
        if len(lines)<count:break
        if IMPRINT.fullmatch(compact(''.join(lines[-count:]))):
            return '\n'.join(lines[:-count]).rstrip()
    return p['text']


def crop_passage(p,text):
    # Do not leave removed lines in a parallel input used by source validation.
    trimmed=dict(p,text=text)
    for name in ('coordinate_reading_lines','layout_evidence','ocr_lines'):
        if name in trimmed:
            trimmed[name]=[l for l in p[name] if compact(l if isinstance(l,str) else l['text']) in compact(text)]
    return trimmed


def web_frame(passages,printed,excluded,protected):
    """Find a single article surrounded by navigation. Require both boundaries,
    a skip link and paginated browser footers. Never use topic or domain names."""
    if len(printed)<2 or 1 not in printed:return
    ids=[k for k in passages if k not in excluded]
    texts=[compact(passages[k]['text']) for k in ids]
    if not any(SKIP.match(compact(p['text'])) for p in list(passages.values())[:4]):return
    ends=[i for i,t in enumerate(texts) if FRAME_END.match(t) or
          (t=='개인정보처리방침' and i and texts[i-1]=='목록')]
    if not ends:return
    end=ends[0]
    candidates=[]
    for i,t in enumerate(texts[:end]):
        if re.match('^작성자.{1,30}$',t) and i+2<end and texts[i+1].startswith('작성일') and texts[i+2].startswith('조회수'):
            candidates.append(max(i-1,0))
        elif t=='공유하기' and texts[i+1:i+2]==['인쇄하기']:
            candidates.append(i)
        elif POST.search(t) or SHARE.search(t) or re.match(r'^HOME[가-힣]{5,45}$',t,re.I):
            candidates.append(i)
    if not candidates:return
    start=min(candidates)
    if start<2 or end-start<2:return
    # In a collection of separate articles the second post is also content.
    if any(POST.search(t) for t in texts[end+1:]):return
    # Related news can contain real dates and instructions, but for another
    # post. Require repeated dated link cards beyond the end of this article.
    cards=[i for i,t in enumerate(texts) if i>end and re.search(r'\|\d{2,4}\.\d{1,2}\.\d{1,2}(?:MORE)?$',t,re.I)
           and any(l.get('is_link') for l in passages[ids[i]].get('layout_evidence',[]))]
    # A single signpost is not enough to discard an arbitrary text block.
    # Partition the surrounding menu separately, with hard stops for prose,
    # quantities, contacts, conditions, file names and layout uncertainty.
    for i,(key,t) in enumerate(zip(ids,texts)):
        if start<=i<end:continue
        p=passages[key]
        if p['page'] not in printed or key in protected or p.get('layout_cells') or p.get('extraction_warnings'):continue
        lines=[compact(s) for s in p['text'].splitlines() if s.strip()]
        if not lines:continue
        if len(cards)>=3 and i in cards and any('만족' in v for v in texts[end:i]):
            excluded[key]='related_news'
            continue
        if (t.startswith('목록게시판(') and NEXT_POST.match(t) and len(lines)<=5 and
                len(lines)>=4 and lines[2].startswith('다음글') and lines[3].startswith('이전글') and
                (len(lines)==4 or len(lines[-1])<=4) and not re.search(r'문의처|☎|전담|다만|단,',t)):
            excluded[key]='adjacent_posts'
            continue
        if NEXT_POST.match(t) and len(t)<250 and not re.search(r'문의처|전담|☎|\d{3,4}-\d{4}|까지|이내|기한은|제출처|단,|다만|이상인',t) and len(lines)<=5 and not re.search(
                r'\n\s*(?:※|문의|단,|접수|신청|제출|☎|기한|예외|[①-⑳]|\d+[.)])',p['text']):
            excluded[key]='adjacent_posts'
            continue
        role='site_menu' if i<start else 'site_footer'
        if RIGHTS.fullmatch(p['text'].strip()) or re.fullmatch(r'대표전화[：:]?\d{2,4}-\d{3,4}-\d{4}',t) and texts.count(t)>1:
            excluded[key]=role
            continue
        check=re.sub(r'(?:태극기(?:이미지)?)?이누리집은대한민국공식전자정부누리집입니다\.?','',t)
        if SKIP.match(check) and re.fullmatch(r'본문(?:내용|으로)?바로가기.{0,20}미세먼지.{0,45}기상청',check) and not IMPORTANT.search(check):
            excluded[key]=role
            continue
        # Anchor density is useful only outside the detected article. An
        # in-article link (e.g. to apply) is never a menu by geometry alone.
        links={compact(l['text']) for l in p.get('layout_evidence',[]) if l.get('is_link')}
        nlinks=sum(s in links for s in lines)
        if len(lines)>=12 and nlinks>=.7*len(lines) and max(map(len,lines))<=45 and not re.search(
                r'※|[①-⑳]|☎|\d{3,4}-\d{4}|(?:기한|기간|대상|조건)[:：]|[0-9]+(?:만원|일이내|까지)|필요서류|제출처|접수처|전담|다만|해야|에한함|한하여|인경우|불가|제외',t):
            excluded[key]=role
            continue
        dense=len(lines)>=4 and nlinks>=.75*len(lines) and max(map(len,lines))<=42
        if dense and not re.search(r'\d{2,}|※|[①-⑳]|[~∼☎]|대상자만|제외|회신|신청서|증빙|제출처|기한내|필수|부터|까지|[.]$|반드시|금지|다만|해야|불가|마감|인경우|문의',check):
            excluded[key]=role
            continue
        if re.search(r'\d{3,4}-\d{4}|\d+(?:일|원|명|세|월|시간|시|분|회|년|부터|까지|만원|[./-]\d+)|[~∼☎①-⑳※]|'
                     r'할수|신청시|제출시|기한내|불가|다만|제외|예외|이번|경우|않|해야|가능|반드시|대상자만|원칙|면제|'
                     r'접수처|전담|문의처|제출처|관련서류|\.(?:hwp|pdf)|https?://|(?:세요|니다|한다|해요|있음|없음|할것)[.!?]?',check,re.I):continue
        # Repeated short link labels such as tax names and topic lists are
        # menu entries, even if a label mentions the application deadline.
        menu_list=(len(lines)>=6 and max(map(len,lines))<=28 and
                   sum(len(v)<=15 for v in lines)>=.8*len(lines) and
                   not re.search(r'[:：]|급여|조건|서류|증빙|기준일|필수|금지|마감|한함|이내|이상|이하|초과|미만|까지|에서만|연락',check))
        control=SKIP.match(t) or MENU.fullmatch(t) or (t and not check) or re.search(
            r'사이트맵|주메뉴|통합검색|만족도조사|전체메뉴|탭닫기|열기버튼|공유하기|SNS|회원가입|미세먼지|로그인|상단으로|화면확대|바로가기|목록닫기',check)
        if (menu_list and (nlinks>=2 or control)) or ((control or nlinks==len(lines)) and not SUBSTANCE.search(check) and
            (SKIP.match(t) or (max(map(len,lines))<=36 and not re.search(
                r'증빙|납부|회신|조건|제출|서류|신청서|연락|신분증|지참|담당자|구비|발급|필요|신고|이상|이하|초과|미만|까지|금지|한함|이용시간|[.!?。요]$',check)))):
            excluded[key]=role


def attachment_only(passages,excluded):
    """A web post shell with no article. Never infer a decision from a link."""
    if 'adjacent_posts' not in excluded.values():return False
    seq=[compact(v['text']) for v in passages.values()]
    if any(v.get('unreadable_page') or v.get('incomplete_extraction') for v in passages.values()):return False
    for i,t in enumerate(seq):
        if not SHARE.search(t) or '첨부파일' not in t or '등록일' not in t:continue
        if not re.search(r'조회.{0,20}작성자.{0,12}첨부파일.{0,10}내용',t):continue
        if re.search(r'\d{4}[.-]\d+[.-]\d+.{4,}',t) or SUBSTANCE.search(t.replace('입니다.','')):continue
        for j in range(i+1,min(i+4,len(seq))):
            if not (re.search(r'\.(?:pdf|hwp[x]?)',seq[j],re.I) and re.search(r'(내려받기|다운로드)$',seq[j])):continue
            if all(len(s)<90 and re.search('등록일|조회',s) and not SUBSTANCE.search(s) for s in seq[i+1:j]):
                if not any(SUBSTANCE.search(s) or len(s)>100 for s in seq[:i]+seq[j+1:] if not s.startswith(('대표전화','COPYRIGHT'))):return True
    return False


def separate(passages, protected=(), *, trim=True):
    """Return (body, reason by original id). Ambiguity favors keeping text."""
    pages=defaultdict(list)
    protected=set(protected)
    for key,p in passages.items():
        pages[p['page']].append((key,p))
        if p.get('unreadable_page') or p.get('incomplete_extraction') or p.get('table_context'):
            protected.add(key)
    excluded={}
    printed=set()
    updates={}
    tails={}
    user_protected=set(protected)
    for page,group in pages.items():
        k,p=group[-1]
        if k in protected or p.get('ocr') or p.get('extraction_warnings'):continue
        text=trim_tail(p)
        if text!=p['text'] and not p.get('layout_cells') and not text:
            excluded[k]='paper_spec'
        elif trim and text and text!=p['text'] and all(compact(c['text']) in compact(text) for c in p.get('layout_cells',[])):
            updates[k]=crop_passage(p,text)
        line=p['text'].strip().splitlines()
        if line and (m:=PRINT_URL.fullmatch(line[-1].strip())) and int(m[1])==page and int(m[2])==max(pages):
            tails[page]=line[-1].strip().split()[0]
            if trim and len(line)>1 and not p.get('layout_cells'):
                updates[k]=crop_passage(p,'\n'.join(line[:-1]))
    prefix=min(tails.values(),key=len,default='')
    same_url=bool(prefix) and (len(set(tails.values()))==1 or (len(prefix)>60 and prefix.endswith('…')
        and all(url.endswith('…') and url.startswith(prefix[:-1]) for url in tails.values())))
    if len(tails)>1 and same_url:
        printed.update(tails)
    else:
        for n in tails:updates.pop(pages[n][-1][0],None)
    for page,group in pages.items():
        key,p=group[-1]
        match=PRINT_URL.fullmatch(p['text'].strip())
        if match and int(match[1])==page and int(match[2])==max(pages):
            printed.add(page)
            excluded[key]='print_url'
    front=compact(' '.join(p['text'] for _,p in pages.get(1,[])))
    letter='수신' in front and '제목' in front and ('경유' in front or '붙임' in front)
    headers=[compact(v[0][1]['text']) for page,v in pages.items() if page in printed]
    for page,group in pages.items():
        if letter and page>1 and dispatch_page(group) and not any(k in protected for k,_ in group):
            excluded.update({k:'dispatch' for k,_ in group})
            continue
        for index,(key,p) in enumerate(group):
            text=p['text'].strip()
            short=compact(text)
            if any(compact(cell.get('text','')) not in short for cell in p.get('layout_cells',[])):
                protected.add(key)
            footer=index==len(group)-1 or (all(x.get('ocr') for _,x in group[index+1:]) and
                any(l['bbox'][1]>.9*p.get('page_geometry',{}).get('height',float('inf'))
                    for l in p.get('layout_evidence',[]) if l.get('bbox')))
            if footer and not p.get('layout_cells') and not p.get('extraction_warnings') and (
                    (short==f'-{page}-' and len(pages)>1) or
                    (short==f'-{2*page-1}--{2*page}-' and len(pages)>1 and
                     sum(compact(pg[-1][1]['text'])==f'-{2*n-1}--{2*n}-' for n,pg in pages.items())>=2)):
                excluded[key]='folio'
            elif index==0 and re.fullmatch(r'[【〔\[](?:붙임|별첨|첨부)[】〕\]]',short) and len(group)>1 and not p.get('layout_cells'):
                excluded[key]='attachment_label'
            elif p.get('layout_role')=='page_folio' and index==len(group)-1:
                excluded[key]='folio'
            elif page in printed and index==0 and '\n' not in text and PRINT_DATE.match(text):
                trail=PRINT_DATE.sub('',text)
                if headers.count(short)>=2 and len(trail)<=140 and same_url and not re.search(r'까지|제출하|마감일|연락처|☎|기한은|이내|반드시|제외|불가|의무|[0-9]{1,2}시[0-9]*분|[0-9]{1,2}:[0-9]{2}',compact(trail)):
                    excluded[key]='print_header'
                elif (trail.count('>')>=2 or sum(v[0][1]['text'].strip()==text for v in pages.values())>1) and re.fullmatch(r'[^>]{1,60}(?:>[^>]{1,80}){1,8}',trail) and not re.search(
                    r'신청(?:하세요|해야|방법은)|제출(?:하세요|해야)|접수처|담당자|전담|제외|불가|마감|까지|\d+\s*(?:월|일|만원|원|%)|하시|해요|바랍니다|\d{1,2}[:./-]\d{1,2}',trail):
                    excluded[key]='print_header'
            elif index<3 and BANNER.fullmatch(re.sub('^태극기(?:이미지)?','',short)):
                excluded[key]='site_banner'
            elif (page in printed or index in (0,len(group)-1)) and menu_only(short):
                excluded[key]='site_menu'
            elif (page in printed or any(BANNER.fullmatch(compact(v['text'])) for _,v in group)) and index>=len(group)-2 and institutional_footer(text):
                excluded[key]='site_footer'
    if same_url:
        web_frame(passages,printed,excluded,protected)
    import page_furniture,reader_intent
    reader_intent.metadata(pages,excluded,protected)
    for group in pages.values():page_furniture.paper(group,excluded,updates,user_protected,crop_passage,trim)
    page_furniture.frame(passages,protected,excluded,updates,crop_passage,trim)
    for key in protected:
        excluded.pop(key,None)
    # Do not produce a blank reading, or leave only a blank-page warning.
    if (not excluded and not updates) or not any(k not in excluded and not p.get('unreadable_page')
                               and re.search('[가-힣a-zA-Z]',p['text']) for k,p in passages.items()):
        return passages,{}
    body={k:updates.get(k,p) for k,p in passages.items() if k not in excluded}
    for key in excluded:
        p=passages[key]
        # The PDF parser can attach a page-wide table warning to the first block
        # on a page. Move that warning to a surviving table, never clear it.
        warnings=[w for w in p.get('extraction_warnings',[]) if '표' in w and ('칸' in w or '구조' in w or '행과 열' in w)]
        if not warnings: continue
        choices=[k for k,v in body.items() if v['page']==p['page']]
        if not choices: continue
        target=max(choices,key=lambda k:bool(body[k].get('layout_cells')))
        body[target]={**body[target],'extraction_warnings':list(dict.fromkeys(
            [*body[target].get('extraction_warnings',[]),*warnings]))}
    return body,excluded


def source_info(raw,excluded,body=None):
    info=[{'id':k,'page':raw[k]['page'],'role':role} for k,role in excluded.items()]
    for key,p in (body or {}).items():
        if p['text']!=raw[key]['text']:
            info.append(dict(id=key,page=p['page'],partial=True,
                             role=p.get('trimmed_reason')or ('paper_spec' if trim_tail(raw[key])!=raw[key]['text'] else 'print_url')))
    return info


def project_cached(draft,raw,units,protected=()):
    """Re-use only whole explanations. Keep all evidence of a mixed clause."""
    keep=set(protected)
    refs=[]
    for item in draft['items']:
        for c in item['clauses']:
            keys=set(c['sources'])|set(c.get('direct_sources',[]))
            keys.update(units[f]['source'] for f in c.get('fact_ids',[])+c.get('context_ids',[]) if f in units)
            refs.append(keys)
    refs.extend(set(i['sources']) for i in draft.get('unit_issues',[]) if i.get('sources'))
    body,excluded=separate(raw,keep,trim=False)
    while any(keys & body.keys() and keys & excluded.keys() for keys in refs):
        for keys in refs:
            if keys & body.keys():keep.update(keys)
        body,excluded=separate(raw,keep,trim=False)
    if not excluded:return draft,raw,{}
    clean=copy.deepcopy(draft)
    removed=set(excluded)
    def omit(row):
        return bool(row.get('sources')) and set(row['sources'])<=removed
    for item in clean['items']:
        item['clauses']=[c for c in item['clauses'] if not omit(c)]
    clean['items']=[i for i in clean['items'] if i['clauses']]
    if not clean['items']:return draft,raw,{}
    groups={i['group'] for i in clean['items']}
    clean['sections']=[s for s in clean['sections'] if s['id'] in groups]
    clean['source_review']=[r for r in clean['source_review'] if r['source_id'] not in removed]
    clean['unit_issues']=[r for r in clean.get('unit_issues',[]) if not omit(r)]
    # Do not upgrade an incomplete review unless every unresolved source unit
    # is accounted for, with no failed requests and no unlinked body units.
    missing={f for i in draft['items'] for c in i['clauses'] if c.get('missing_explanation') for f in c.get('fact_ids',[])}
    linked={f for i in clean['items'] for c in i['clauses'] if not c.get('missing_explanation') for f in c.get('fact_ids',[])}
    ids={k for k,u in units.items() if u['source'] in body and u.get('kind')!='section_heading' and not u.get('parent_id')}
    clean['coverage']=dict(unit_count=len(ids),linked_count=len(ids&linked),flagged_count=len(ids-linked),meaning_verified=False)
    review=clean.get('semantic_review',{})
    if (review.get('status')=='incomplete' and missing and len(missing)==review.get('unresolved')
            and all(units.get(k,{}).get('source') in removed for k in missing)
            and ids and ids<=linked and not clean.get('unit_issues')
            and not clean.get('generation_plan',{}).get('failed_parts')):
        review.update(status='filtered_recheck',unresolved=0,human_verified=False)
    return clean,body,excluded
