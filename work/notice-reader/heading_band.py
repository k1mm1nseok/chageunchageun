"""Proof of a heading using the space between lines and the actual type size.

The choice is between literal readings of one page. No title is generated
from the filename. Never add a suffix borrowed from a second paragraph.
"""
import re,math
from fee_panels import safe_box
from tariff_grid import tight,clean

LABEL=re.compile(r'[\[【(〈<]?(?:별지|양식|서식)(?:제)?\d+(?:-\d+)?호?(?:의\d+)?(?:서식)?[\]】)>〉]?')
FORM=re.compile(r'[가-힣]{1,27}(?:신고서|신청서|동의서|서약서|확인서|통지서|진술서|등록서|접수서|위임장|요청서|허가서|변경원|청구서|계획서|계약서|증명서|의견서|조사서|증빙서|결의서)')
SERIES=re.compile(r'(?:[(\[【〈《].{3,37}(?:[①-⑳㉑-㉟]|제?\d{1,3}(?:편|화|호|번째|탄|회))[)\]】〉》])')
FINISH=re.compile(r'(?:모집|채용|신청|선발|참여|추가|시험|결과|시행|이용|운영|접수|지원|선정|안전|면접|대상자)?(?:공고문?|모집|공모|예고|계획서?|요강|통지서|안내서?|접수|유의사항|신청서|모집요강|일정표?|신고서|입찰공고|공지사항|안내문|제도|수칙|요령|고시|매뉴얼|결정문|알림|지침|동의서)')
BAD=re.compile(r'목차|법제\d|https?:|www[.]|아래와같이|제출하여|문의전화|문의처|접수기간|처리기간|배포일시|담당자|시행일자|행정기관|공고제\d|[□◦※■○•◆]|:\d|[0-9]{2,3}-\d{3,4}-\d{4}')
RELEASE=re.compile(r'(?:19|20)\d\d(?:[년./-]\s*\d{1,2}(?:월|[.]?)?)?')
UNSAFE=('source_quality','ocr','unreadable_page','unresolved_columns','diagram_context','ambiguous_panel','parent_id','ocr_lines')
def match(a):return tight(a).strip('■○◆□•▢·~()[]〈〉【】《》')
def physical(v,pg):
    paper=pg.get('page_geometry')or{}
    w,h=paper.get('width',0),paper.get('height',0)
    if paper.get('coordinate_system')!='original_pdf_points_top_left' or not w or not h:return []
    ls=[]
    for ln in v.get('layout_evidence',[]):
        b=ln.get('bbox',[])
        if any(ln.get(k)for k in ('origin','reading_order_inferred','parallel_segments')):continue
        if not safe_box(b,w,h):continue
        value=clean(ln['text'])
        if not value or tight(value)not in tight(pg['text']):continue
        l,y,r,d=b
        ls.append((value,l,y,r,d,d-y,(r+l)/2/w,h,w))
    return sorted(ls,key=lambda z:z[2])
def close(a,b):
    return (max(a[5],b[5])<=min(a[5],b[5])*1.09 and -1.5<=b[2]-a[4]<=a[5]*1.08 and
            (abs(a[6]-b[6])<.044 or abs(a[1]-b[1])<a[5]*.66))
def heading(a):return a[2]<.3*a[7]and abs(a[6]-.5)<.085
def candidate(orig,ps,keys,us):
    if not keys or orig and orig.get('multiple'):return
    if orig and any(e.get('page')!=1 for e in orig.get('spans',[])):return
    initial=match((orig or{}).get('text',''))
    entries=[]
    for i,key in enumerate(keys[:9]):
        v=us[key];p=ps.get(v.get('source'),{})
        if v.get('page')!=1 or p.get('page')!=1:break
        if any(v.get(s)or p.get(s)for s in UNSAFE)or v.get('kind')not in ('text','section_heading'):continue
        if any(p.get(s)for s in ('strike_pairs','verified_fee_title','verified_columns')):continue
        text=clean(v.get('text',''));src=tight(text)
        if not 2<=len(src)<=128 or tight(p['text']).count(src)!=1:continue
        rows=physical(v,p)
        if not rows:continue
        entries.append((i,key,src,rows))
        # Spaced letterforms sit to the left of a smaller ※ paragraph
        # in forms. Match the form number, raw split and complete face.
        if not initial and i==0 and LABEL.fullmatch(tight(rows[0][0])):
            h=src[len(tight(rows[0][0])):]
            if not FORM.fullmatch(h)or len(h)<4:continue
            if not re.fullmatch(' *'.join(h),v['text'].strip().splitlines()[-1].strip()):continue
            line=next((l for l in physical(p,p)if re.fullmatch(re.escape(h)+r'(?:※.+)?',tight(l[0]))),None)
            if (line and rows[0][4]<=line[2]+1 and line[2]<.23*line[7]and line[5]>rows[0][5]*1.02 and
                line[2]-rows[0][4]<line[5]*1.85 and not re.search('작성예|견본|참고용|예시',tight(p['text'])[:168])):
                return i,[h],'form_name'
        if p.get('extraction_warnings'):continue
        # A facing-page cover can print an edition date to the right of
        # the first title line. Removing it is only safe on its own axis.
        if len(rows)==3 and i==0 and not initial:
            dates=[r for r in rows if RELEASE.fullmatch(tight(r[0]))]
            other=[r for r in rows if r not in dates]
            if len(dates)==1 and len(other)==2:
                a,b=other;stamp=dates[0]
                if (stamp[1]-max(a[3],b[3])>a[5] and abs(a[2]-stamp[2])<a[5]*.6 and close(a,b)and
                    a[5]>=a[7]*.022 and not BAD.search(src) and
                    _end(b[0])and 7<=len(src)<=60 and tight(a[0]+stamp[0]+b[0])==src):
                    return i,[a[0],b[0]],'side_date'
        if not 1<=len(rows)<=3 or tight(''.join(r[0]for r in rows))!=src or BAD.search(src):continue
        if len(src)>93 or not re.search('[가-힣]{2}',src):continue
        first=rows[0]
        if not heading(first)or first[5]<.012*first[7]:continue
        if len(rows)==2 and i<3 and initial==match(src):
            a,b=rows
            if (a[5]>b[5]*1.45 and b[2]-a[4]>=.76*b[5] and b[1]<a[1]-1.5*b[5]and abs(b[6]-.5)>.115
                and _end(a[0])and _end(b[0]) and not re.search(r'(?:19|20)\d{2}|\d+학기|제\d+',tight(b[0]))):
                return i,[a[0]],'body_subheading'
        if not all(close(x,y)for x,y in zip(rows,rows[1:])):continue
        # A qualifier or subject taken on its own cannot turn the remainder
        # of a line in the same type size into an unrelated subtitle.
        if i<3 and initial and len(initial)>=5 and match(src).startswith(initial):
            tail=match(src)[len(initial):].lstrip(')]）】')
            if tail and FINISH.fullmatch(tail)and match(src).endswith(tail) and not _end(initial):
                if (initial in match(first[0]) and match(first[0]).endswith(initial) or len(rows)==1 or
                    initial.startswith(match(first[0]))):
                    return i,[clean(v['text'])],'printed_suffix'
        if not initial or len(entries)<2:continue
        j,addr,series,banner=entries[-2]
        if i-j!=1 or match(series)!=initial or not SERIES.fullmatch(series)or len(banner)!=1:continue
        b=banner[0]
        if not heading(b)or abs(first[6]-b[6])>.06 or first[5]<b[5]*1.45 or not -1<=first[2]-b[4]<first[5]*1.35:continue
        if not 8<=len(src)<=79 or not all(heading(r)or r[2]<r[7]*.37 and abs(r[6]-.5)<.08 for r in rows):continue
        if src.startswith(('-', '△','•')) or re.search('참고자료|보도자료|붙임|문의|관련근거',src):continue
        return i,[clean(v['text'])],'series_name'

def _end(s):
    return re.search(FINISH.pattern+'$',tight(s))
def choose(result,keys,units,core):
    orig=result.get('printed_title')
    if not orig and result.get('title','') not in ('공문서 쉬운 안내','공문서 안내','쉬운 설명',''):return
    q=candidate(orig,result.get('passages',{}),keys,units)
    if not q:return
    i,pieces,why=q
    new=core.title_from([dict(i=i+1,q=t) for t in pieces],keys,units)
    if not new or match(new['text'])!=match(''.join(pieces))or len(pieces)!=len(new.get('spans',[])):return
    if any(s['id']!=keys[i]or tight(s['quote'])!=tight(t)for t,s in zip(pieces,new['spans'])):return
    if match(new['text'])==match((orig or{}).get('text','')):return
    new['shape']=why
    return new
