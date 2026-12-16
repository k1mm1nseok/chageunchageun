"""Check a missing cover of a folded handout using on-device lettering only.

The display label is isolated from the original text, retrieval, generation,
qualification checks, and the verbatim printed title. The geometry of each
reading is kept for review. Uncertain symbols do not become claims.
"""
from pathlib import Path
import json,re,os,subprocess,tempfile,math,time
from collections import Counter
from unicodedata import normalize

EMPTY={'','공문서 쉬운 안내','공문서 안내','쉬운 설명','공공기관 안내문'}
def norm(t):return re.sub('[^가-힣0-9A-Za-z]','',normalize('NFC',t))
def textof(l):return ' '.join(l['text'].split()).strip('•●▪▶“”"‘’「」 *')
def center(l):return l['box'][0]+l['box'][2]/2
def usable(z):
    dims=z.get('box')
    if not isinstance(dims,list)or len(dims)!=4 or not all(isinstance(i,(int,float))and math.isfinite(i)for i in dims):return False
    x,y,w,h=dims
    return (0<=x<x+w<=1.005 and 0<=y<y+h<=1.005 and h>=.020 and y>.05 and y<.84
        and .04<w<.495 and isinstance(z.get('text'),str) and 1<=len(norm(z['text']))<=42)
def disconnected(result):
    """Detect a supposed title pieced together across white space.

    Never invalidate a byline, multiple titles, a title from another page,
    or a contiguous title. A logo and a slogan separated by a wide blank
    area and smaller footer captions are both poor title evidence.
    """
    title=result.get('printed_title')or{}
    spans=title.get('spans')or[]
    if title.get('multiple') or not 2<=len(spans)<=5 or not claimfree(title.get('text','')):return False
    if len({s.get('ref') for s in spans})!=1 or any(s.get('page')!=1 for s in spans):return False
    p=(result.get('passages')or{}).get(spans[0].get('ref'))or{}
    if p.get('page')!=1 or any(p.get(k)for k in ('ocr','layout_cells','layout_rows','table_context','unresolved_columns')):return False
    geo=p.get('page_geometry')or{};h=geo.get('height',0);w=geo.get('width',0)
    rows=p.get('layout_evidence')or[]
    if not w or not h or not 2<=len(rows)<=12:return False
    boxes=[]
    for s in spans:
        indexes=set()
        for bit in s.get('quote','').splitlines():
            atom=norm(bit)
            if not atom:continue
            pos=[j for j,v in enumerate(rows) if atom in norm(v.get('text','')) and len(v.get('bbox',[]))==4]
            if len(pos)!=1:return False
            indexes.add(pos[0])
        if not indexes:return False
        boxes.extend([rows[i]['bbox']for i in sorted(indexes)])
    if any(not(0<=a<c<=w and 0<=b<d<=h) for a,b,c,d in boxes):return False
    if any(abs(y2-y1)>.13*h for (_,_,_,y1),(_,y2,_,_) in zip(boxes,boxes[1:])):return True
    # Only tiny text on the far side of the lower half. A single line,
    # even a small one, cannot trigger replacement on this signal alone.
    return (min(y for _,y,_,_ in boxes)>.58*h and max(x for _,_,x,_ in boxes)<.49*w and
           max(b-a for _,a,_,b in boxes)<.022*h and len(norm(p.get('text','')))>len(norm(title['text']))+5)

def preferred(result,label):
    if not label or not disconnected(result):return label
    if label.get('origin')not in ('folded_heading','repeated_caption') or label.get('topic_label'):return
    old=norm(result['printed_title']['text'])
    parts=[norm(t['text']) for t in label.get('readings',[])]
    if not any(len(s)>=3 and s in old for s in parts):return
    if max((t['box'][3]for t in label['readings']),default=0)<.042:return
    label=dict(label)
    label['reason']='disjoint_native_captions'
    return label

def worth_reading(result):
    pages=list(result.get('passages',{}).values())
    first=[p for p in pages if p.get('page')==1]
    if not first or len(first)>80 or max(p.get('page')or 1 for p in pages)>6:return False
    geo=first[0].get('page_geometry')or{}
    w=geo.get('width',0);h=geo.get('height',0)
    if not isinstance(w,(int,float))or not isinstance(h,(int,float))or not w or not h or not .90<w/h<1.86:return False
    if result.get('cover_label')or any(p.get(k)for p in first for k in ('verified_tariff','printed_changes','article','photo_review','unreadable_page')):return False
    title=(result.get('printed_title')or{}).get('text',result.get('title',''))
    if title in EMPTY or disconnected(result):return True
    # A large amount alone can be a callout, not the name. Retain a
    # complete printed title, including a title with its own figure.
    return bool(re.search(r'\d[\d,.]*(?:만|천)?원',title.replace(' ',''))and not re.search('안내|공고|서식|지원금|신청|변경|시행|신고|요강|모집|규정|정책|제도|계획|수칙|보상|입법|개정',title))
def same(l,r):
    return (norm(l['text'])==norm(r['text']) and abs(center(l)-center(r))<.033
            and abs((l['box'][1]+.5*l['box'][3])-(r['box'][1]+.5*r['box'][3]))<.03
            and abs(l['box'][3]-r['box'][3])<max(l['box'][3],r['box'][3])*.39)
def claimfree(t):
    return not re.search(r'제외|초과|금지|조건|미만|이내|불가|신청일|접수일|기한|세대주|소득기준|대상자|이상|이하|자격|[~:/@%]|가능|부터|까지|무료|불가|대상|반드시|[#*]|제한|문의|장소|납부|□|[0-9]',t)
def evidence(ps):
    return {k:v['text'] for k,v in ps.items()if v['page']==1 and not any(v.get(j) for j in ('ocr','photo_review','incomplete_extraction','unreadable_page','source_quality'))}
def digest(lines):
    return [dict(text=v['text'],box=v['box'],confidence=v.get('confidence',0))for v in lines]
def printed_label(lines,ps,refs,kind,label,alias=False):
    if not 5<=len(norm(label))<=62 or not refs:return
    if len(set(refs))!=len(refs):return
    return dict(text=label,origin=kind,page=1,native_refs=refs,readings=digest(lines),topic_label=alias)
def physically_repeated(s,lines,lines2,x):
    return any(center(v)<x-.17 and norm(v['text'])==norm(s) and
               any(same(v,q)for q in lines2) and v['confidence']>=.5 for v in lines)
def native_name(v,ref):
    return [a for a,q in ref.items() if norm(v) in norm(q)]
def year(t):
    return re.fullmatch(r'(?:19|20)\d\d년(?:\s+[가-힣]{2,8})?',t)
def adapt(src,refs):
    # Join two stacked fragments only with an unbroken spelling elsewhere.
    parts=[]
    for x in src:
        if parts and not re.search(r'\d',parts[-1]+x) and any((parts[-1]+x) in v for v in refs.values()):
            parts[-1]+=x
        else:parts.append(x)
    return ' '.join(parts)
def pick(lines,second,passages):
    lines=[v for v in lines if usable(v)]
    second=[v for v in second if usable(v)]
    ref=evidence(passages)
    if not ref or not second or max(len(lines),len(second))>360:return
    # Find a prominent run on the outer panel. Do not assume all
    # landscape pages consist of panels of a fixed width.
    candidates=[l for l in lines if l['box'][0]>.49 and .67<=center(l)<=.90 and l['box'][3]>.045 and len(norm(l['text']))>=2]
    if len(candidates)<2:return
    peak=max(candidates,key=lambda l:l['box'][3]);x=center(peak);size=peak['box'][3]
    if max(l['box'][3]for l in lines)>1.135*size:return
    run=sorted([l for l in candidates if abs(center(l)-x)<.053 and l['box'][3]>=size*.60],key=lambda v:v['box'][1])
    def tight(a,b):
        gap=b['box'][1]-a['box'][1]-a['box'][3]
        return -.20*min(a['box'][3],b['box'][3])<=gap<max(a['box'][3]*.85,.031)
    # A sponsor or a separate banner can share the alignment. Never
    # bridge it to the heading if there is a physical break.
    group=[];blocks=[group]
    for l in run:
        if group and not tight(group[-1],l):
            group=[];blocks.append(group)
        group.append(l)
    run=next((g for g in blocks if peak in g),[])
    if not 2<=len(run)<=5:return
    if any(not re.fullmatch(r'[가-힣][가-힣 ]+[!！]?',textof(v)) or not claimfree(textof(v)) for v in run):return
    def votes(v):return [q for q in second if same(v,q)]
    prefix=[]
    for l in sorted(lines,key=lambda r:-r['box'][1]):
        if l['box'][1]>=run[0]['box'][1]or abs(center(l)-x)>.038 or not tight(l,(prefix+run)[0]):continue
        s=textof(l)
        if not votes(l)or not native_name(s,ref)or not(year(s)or claimfree(s)and re.fullmatch('[가-힣 ]{2,18}',s)):break
        prefix.insert(0,l)
        if len(prefix)>=2:break
    possible=prefix+run;words=[textof(v)for v in possible]
    term=''.join(textof(v)for v in run);tag=norm(term)
    # A repeated caption at a second, spatially separate point is
    # useful for stylized type that OCR alone considers doubtful.
    if all(votes(v)for v in run):
        main=adapt(words,ref)
        if physically_repeated(term,lines,second,x):
            anchors=[k for p in prefix for k in native_name(textof(p),ref)]
            if anchors and native_name(textof(run[-1]),ref):
                return printed_label(possible,passages,list(dict.fromkeys(anchors)),'repeated_caption',main)
        supported=[v for v in run if len(norm(v['text']))>=3 and native_name(textof(v),ref)]
        end=bool(re.search(r'사업|안내서?|안내문|제도|신청하세요[!！]?|제도소개|서비스|신청방법|이용법|모집|공모|수칙|등록|절차|개정|설명서|지원신청|신청요령|행사|축제|프로그램|자료집|신청서$',term))
        if (supported and end and all(v.get('confidence',0)>=.7 and votes(v) and max(y.get('confidence',0)for y in votes(v))>=.5 for v in run) and
             all(native_name(textof(v),ref) or (v is run[-1] and re.fullmatch(r'(?:신청|확인|참여)하세요[!！]?',textof(v))) for v in run)):
            anchors=list(dict.fromkeys(k for v in possible for k in native_name(textof(v),ref)))
            return printed_label(possible,passages,anchors,'folded_heading',main)
    # The logo could not be read. A topic label can still be constructed
    # from a separately repeated, exact native name and a printed subtitle.
    tail=textof(run[-1])
    if not votes(run[-1])or not re.fullmatch(r'[가-힣]{3,12}',tail)or not prefix:return
    names=Counter()
    for s in ref.values():
        names.update(re.findall(r'(?<![가-힣A-Za-z0-9])([가-힣]{1,13}'+re.escape(tail)+r')(?=[ \t\n(/·,]|$)',s))
    if len(names)!=1 or max(names.values())<2:return
    name=next(iter(names))
    if not claimfree(name)or not 1<=len(name)-len(tail)<=8:return
    if not all(v.get('confidence',0)<.5 or not votes(v)for v in run[:-1]):return
    if name[0] not in textof(run[0]) or not any(re.search(r'(?:^|\n)\s*'+re.escape(name)+r'\s*(?:\n|$)',q)for q in ref.values()):return
    tags=[l for l in lines if abs(center(l)-x)<.05 and l['box'][1]>run[-1]['box'][1]+run[-1]['box'][3]-.02 and votes(l)
           and re.fullmatch(r'[가-힣 ]{2,22}(?:안내서?|안내문|설명서|사용법|매뉴얼|지침)',textof(l))and native_name(textof(l),ref)and claimfree(textof(l))]
    if len(tags)!=1 or not all(year(textof(v))for v in prefix):return
    labels=[textof(v)for v in prefix]+[name,textof(tags[0])]
    anchors=list(dict.fromkeys(k for part in labels for k in native_name(part,ref)))
    return printed_label(prefix+[run[-1]]+tags,passages,anchors,'repeated_subject',' '.join(labels),True)
def attach(result,pdf):
    if not worth_reading(result):return
    binary=Path(os.getenv('NOTICE_OCR_BIN',str(Path(__file__).resolve().parents[2]/'.local/bin/notice-ocr')))
    if not binary.is_file():return
    deadline=time.monotonic()+6
    try:
        # Pixels are rendered in a private, temporary directory locally.
        with tempfile.TemporaryDirectory() as parent:
            temp=Path(parent)/'sheet'
            def read(size):
                subprocess.run(['pdftoppm','-f','1','-l','1','-scale-to',str(size),'-singlefile','-png','-',str(temp)],
                    input=pdf,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=max(.05,deadline-time.monotonic()))
                r=subprocess.run([str(binary),str(temp)+'.png'],capture_output=True,check=True,timeout=max(.05,deadline-time.monotonic()))
                return json.loads(r.stdout)['lines']
            label=choose(read(2200),read(1600),result['passages'])
            label=preferred(result,label)
            if label:result['cover_label']=label
    except (subprocess.SubprocessError,ValueError,TypeError,AttributeError,OSError,IndexError,KeyError,ArithmeticError):return

def facing(lines,second,passages):
    """A landscape scan of facing pages can begin on the left.
    Require exact native support and a closed, centered heading block.
    This is separate from uncertain lettering on an illustrated cover.
    """
    ref=evidence(passages)
    if not ref:return
    a=[l for l in lines if usable(l)]
    b=[l for l in second if usable(l)]
    side=[l for l in a if .17<center(l)<.33 and .06<l['box'][1]<.29 and l['box'][3]>.029 and
           l['box'][0]+l['box'][2]<.497 and native_name(l['text'],ref)and any(same(l,q)for q in b)]
    side.sort(key=lambda p:p['box'][1])
    if len(side)==2:
        c,d=side
        if (abs(center(c)-center(d))<.032 and -.01<d['box'][1]-c['box'][1]-c['box'][3]<.03
          and re.fullmatch(r'[가-힣 ]{4,43}(?:관|교|센터|청|공사|회|원|점|구|시|군|대학|재단|공단|조합|단체|병원)',textof(c)) and
          re.fullmatch(r'[가-힣 ]{2,39}(?:공고문?|안내문?|고시|공지|통지서)',textof(d)) and claimfree(textof(d))):
            keys=list(dict.fromkeys(q for v in side for q in native_name(v['text'],ref)))
            return printed_label(side,passages,keys,'facing_pages',textof(c)+' '+textof(d))
    if len(side)==1:
        line=side[0];s=' '.join(line['text'].split())
        if (line['box'][2]>.23 and line.get('confidence',0)>=.8 and 8<=len(s)<=52 and
            not re.search(r'전화|주소|문의|기한|부터|까지|아래와|http|[：:]|계좌|연락',s)and
            any(re.match(r'^(?:보도(?:참고)?자료|언론보도|뉴스레터|보도용)',norm(q))for q in list(ref.values())[:2])and
            any(' '.join(t.split())==s for q in ref.values()for t in q.splitlines())):
            return printed_label(side,passages,native_name(s,ref),'facing_press',s)

def topic(lines,second,passages):
    # Two different readings of decorative letters are insufficient.
    # Accept a native Q&A name only if the same whole text is also in
    # a separate, agreed caption on the outer panel and recurs in prose.
    ref=evidence(passages)
    if not ref:return
    keys=list(ref)
    m=re.fullmatch(r'\s*([가-힣]{5,18})\s*(?:Q\s*&\s*A|FAQ|자주\s*(?:하는|묻는)\s*질문)\s*',re.split(r'\s{4,}',ref[keys[0]].strip().split('\n')[0])[0],re.I)
    if not m or not claimfree(m[1]):return
    term=m[1]
    if not any(norm(term)in norm(ref[q])for q in keys[1:]):return
    a=[l for l in lines if usable(l)and center(l)>.67 and
       norm(term) in norm(l['text']) and l.get('confidence',0)>=.8 and
       any(same(l,q)for q in second if usable(q))]
    if len(a)!=1:return
    run=[l for l in lines if usable(l)and abs(center(l)-center(a[0]))<.075 and l['box'][3]>.073]
    if len(run)<2 or not any(norm(v['text'])in term and len(norm(v['text']))>=3 for v in run):return
    return printed_label(a,passages,native_name(term,ref),'repeated_topic',term,True)

def choose(lines,second,passages):
    if not lines or not second:return
    return (pick(lines,second,passages) or facing(lines,second,passages)
            or topic(lines,second,passages))
