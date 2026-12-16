"""Recognize a complete printed page wrapper, never a word in the post.
Do not import a title, action, fee or audience from the previous article.
"""
from collections import Counter
import re,unicodedata
def tight(t):return re.sub(r'\s+','',unicodedata.normalize('NFKC',t)).lower()
def tag(p):return tight(p.get('text',''))
PAPER=re.compile(r'\d{3}mm[×x*]\d{3}mm[\[(]?(?:백상지|재생용지|일반용지|인쇄용지|중질지|신문용지|woodfreepaper)[(]?\d{2,3}(?:[.]\d)?g/(?:m2|m\^2)[)]?(?:또는(?:중질지|백상지|일반용지|재생용지)[(]?\d{2,3}g/m2[)]?)?(?:[(]재활용품[)])?[])]?')
def stock(t):
    return bool(PAPER.fullmatch(tight(t)))
def printed_spec(p):
    lines=p['text'].rstrip().splitlines()
    for count in range(1,min(3,len(lines))+1):
        if stock(''.join(lines[-count:])):return '\n'.join(lines[:-count]).rstrip()
    return p['text']
def safe_page(p):
    return not any(p.get(k)for k in ('unreadable_page','incomplete_extraction','table_context','extraction_warnings','source_quality','ocr','ambiguous_panel','unresolved_columns'))
def separator(t):
    return re.fullmatch(r'[-‐–—]?\s*\d{1,3}\s*(?:[/]\d{1,3})?\s*[-‐–—]?',t.strip())
def paper(group,excluded,updates,protected,crop,trim):
    # Specifications may be immediately above a page number. A mixed
    # layout cell or a printing instruction in prose remains intact.
    for i,(k,p)in enumerate(group):
        if k in protected or k in excluded or k in updates or not safe_page(p):continue
        if len(group)-i>2 or any(not separator(z['text']) for _,z in group[i+1:]):continue
        body=printed_spec(p)
        if body==p['text']:continue
        kept=[]
        for box in p.get('layout_cells',[]):
            text=box.get('text','')
            if stock(text):continue
            if tight(text)not in tight(body):
                # An independent column order may not be contiguous but
                # the cell must contain only original body lines.
                lines=[tight(x)for x in text.splitlines()if x.strip()]
                if not lines or any(len(x)<2 or x not in tight(body) for x in lines):break
            kept.append(box)
        else:
            if not body:excluded[k]='paper_spec'
            elif trim:
                v=crop(p,body)
                if 'layout_cells'in v:
                    if kept:v['layout_cells']=kept
                    else:v.pop('layout_cells')
                updates[k]=dict(v,trimmed_reason='paper_spec')
_END_LABEL=r'(?:이전글|이전글보기|다음글|다음글보기|이전게시물|다음게시물|prev|next)'
END=re.compile(_END_LABEL+r'[:：]?[^\n]{1,135}',re.I)
COPY=re.compile(r'(?:copyright(?:©|ⓒ|\(c\))?|©|ⓒ)[a-z가-힣0-9().,&\-]{1,66}allrights?reserved[.]?',re.I)
URL=re.compile(r'[(]https?://[a-z0-9.-]+(?:/[a-z0-9_-]*){0,4}[)]')
VIEW=re.compile(r'(?m)^[ \t]*(?:조회(?:수|건수)?|열람수)[ \t]*[:：]?[ \t]*(?:\n[ \t]*)?[\d,]{1,11}(?:[ \t]*(?:회|건))?[ \t]*$')
NAME=re.compile(r'(?:등록자|작성자|게시자|게시일|작성일|등록일)')
DATE=re.compile(r'(?:19|20)\d{2}[.\/-]\d{1,2}[.\/-]\d{1,2}')
IMAGE=re.compile(r'(?:(?:첨부)?이미지|사진|파일)?(.{3,90})[(\[]\d{1,3}[)\]]\.(?:png|jpe?g|webp)\([\d,]+hit/[\d.,]+[km]b\)다운로드',re.I)
def _attachment(lines,title,urls):
    # A bare file list, PDF or an independently named instruction must
    # remain. Only remove pure download controls for serial photographs
    # of this very article when followed by a complete nav/footer.
    if len(lines)<3 or lines[0] not in ('첨부파일전체(zip)다운로드','첨부파일전체다운로드','첨부파일'):return False
    rows=0
    for s in lines[1:]:
        m=IMAGE.fullmatch(s)
        if m and m[1]==title:rows+=1;continue
        if s in urls or s=='목록' or (END.fullmatch(s)and s.startswith(('이전글','다음글'))):continue
        return False
    return rows>=2
def frame(passages,protected,excluded,updates,crop,trim):
    keys=list(passages)
    articles=[];nav=[];copyrights=[];repeats=Counter();margins=[]
    for j,k in enumerate(keys):
        p=passages[k];txt=p['text'];lines=[tight(t)for t in txt.splitlines()if t.strip()]
        if not lines:continue
        if VIEW.search(txt)and NAME.search(txt)and DATE.search(' '.join(txt.split())[:195]):
            articles.append((j,lines[0]))
        if (2<=len(lines)<=3 and all(END.fullmatch(l) or l=='목록' for l in lines)
               and any(l.startswith(('이전글','이전게시물'))for l in lines)
               and any(l.startswith(('다음글','다음게시물'))for l in lines)):nav.append(j)
        if COPY.fullmatch(tag(p)):copyrights.append(j)
        if URL.fullmatch(lines[-1]):repeats[lines[-1]]+=1
        if re.fullmatch(r'(?:[a-z가-힣]{2,28})?webcontents',tag(p)):margins.append(j)
    urls={u for u,n in repeats.items()if n>1}
    if len(articles)!=1 or len(nav)!=1 or nav[0]<=articles[0][0]+1:return
    a,title=articles[0];b=nav[0]
    if not any(c>b for c in copyrights) and not urls and len(margins)<2:return
    for j,k in enumerate(keys):
        p=passages[k]
        if k in excluded or k in protected or k in updates or not safe_page(p) or p.get('layout_cells'):continue
        s=tag(p)
        if j in nav or j>b and j in copyrights:excluded[k]='article_navigation'
        elif j in margins and (j<a or j>b):excluded[k]='site_banner'
        elif s in urls and (j>b or (a<j<b and all(
            z.get('bbox',[0,0])[1]>.91*p.get('page_geometry',{}).get('height',float('inf')) for z in p.get('layout_evidence',[])
            )and p.get('layout_evidence') and not re.search('신청|접수|등록|참조|바로가기|제출|가져|문의|주소|로그인|바랍니다|예약|누리집|홈페이지|접속|링크',tag(passages[keys[j-1]])))):
            excluded[k]='print_url'
        elif j<a and a-j<3 and s.count('>')>=2 and not re.search(r'[.?!:：0-9]|제출|신청|마감|절차|선택|클릭|납부|기한|작성|접수|필수|등록|확인|입력|금지|방법|불가|[※☞]',s)and re.fullmatch(r'([가-힣a-z]{3,48})[가-힣a-z]+>[가-힣a-z]+>\1',s):
            excluded[k]='site_path'
        elif b-4<=j<b and _attachment([tight(t)for t in p['text'].splitlines()if t.strip()],title,urls):excluded[k]='image_downloads'
        elif j==a and trim:
            t=VIEW.sub('',p['text'])
            if t!=p['text'] and t.strip():updates[k]=dict(crop(p,t),trimmed_reason='visit_count')
