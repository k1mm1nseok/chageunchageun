"""Keep visual form instructions distinct from ordinary blank fields.

A printed legend must contain a real empty, painted sample at the
gap before 란/칸 plus the writer's instruction on its baseline. A painted
bar by itself cannot identify a writer. An ambiguous new field after an
official box is not automatically another official-only box either.
"""
import re,math
from source_bands import safe
from cell_transcript import tight
from ko_particles import particle

_ACTOR=r'담당공무원|담당자|공무원|기관담당자|접수기관|처리기관|접수처|행정기관|업무담당자|과세관청|세무공무원|공공기관|시청|구청|군청'
_USER=r'신고인|신청인|신청자|민원인|청구인|제출인|납세자|접수인|신고자|본인|작성자'
_RULE=re.compile(r'^(?:\d{1,2}[.)]|[※●○＊*])?(?:란|칸)(?:은|는|의내용은)(?P<actor>'+_ACTOR+r')(?:가|이|에서|의)?(?:직접)?(?:작성|기재|적|쓰)(?:하|해)?(?:는|할|해야할|여야할|하는)?(?:사항|곳|부분|란|칸)?(?:이므로|이니|으로|이기에|이므로,|하므로|합니다[.]?)'
    r'[,，]?(?P<user>'+_USER+r')(?:은|는|께서는)(?:직접)?(?:작성|기재|적|쓰)(?:하)?(?:지않습니다|지마세요|지마십시오|지않아도됩니다|지않음)[.]?$')
_OFFICE=re.compile(r'^(?:공용란|공무원용|공무원기재란|담당자(?:용|전용|기재란|작성란)|접수기관작성란|행정기관기재란|기관작성란|사무용란|관용란)?(?:[(（]?(?:for)?officialuseonly[)）]?)$|^(?:공무원용|공무원기재란|담당자(?:전용|기재란|작성란)|접수기관작성란|행정기관기재란)$',re.I)
_FIELDRULE=re.compile(r'^(?:관리번호|접수번호|접수일자|접수일시|등록번호|접수일|접수시간|교부번호|처리기간|처리기한|발급확인|발급번호|분류번호|승인번호|접수담당자|접수인)(?:즉시|\d+일)?$')
_STAMP=re.compile(r'(?:비용|수수료|등록비|사용료|수강료|응시료|요금|이용료)(?:의)?(?:감면|면제)')
_FEE_OWNER=re.compile(r'신청(인|자)(?:이|가|은|는)|본인이|신고인(?:은|이)|작성(?:해야|하세요|하여야)|적어야|표시(?:해야|하세요|하여야)|기재(?:해야|하세요|하여야)')
def grayscale(c):
    if isinstance(c,(list,tuple)):
        if len(c)not in (1,3) or any(not isinstance(v,(int,float))or not math.isfinite(v)for v in c)or max(c)-min(c)>.035:return
        c=sum(c)/len(c)
    if isinstance(c,(float,int))and .12<c<.964:return round(c,4)
def rectangles(page):
    for q in page.rects:
        if not q.get('fill'):continue
        tone=grayscale(q.get('non_stroking_color'))
        if tone is None:continue
        box=[float(q[k])for k in ('x0','top','x1','bottom')]
        if (safe(box)and 0<=box[0]<box[2]<=page.width and 0<=box[1]<box[3]<=page.height
            and box[2]-box[0]>5 and 4<box[3]-box[1]<64):
            yield box,tone
def inside(b,q):
    return all(q[i]>=b[i]-1 and q[i+2]<=b[i+2]+1 for i in (0,1))
def locate_legend(b,words,lines):
    l,y,r,z=b
    if not (7<=r-l<=96 and 4<=z-y<=22 and .8<=(r-l)/(z-y)<=10):return
    same=[p for p in words if p.get('text','').strip() and y-.8<=(p['top']+p['bottom'])/2<=z+.8]
    if any(l+.4<p['x1'] and p['x0']<r-.4 for p in same):return
    after=sorted([p for p in same if p['x0']>=r-.4],key=lambda v:v['x0'])
    if not after or after[0]['x0']-r>10 or not re.match('[란칸]',after[0]['text']):return
    matches=[]
    for line in lines:
        box=line.get('bbox')
        if not safe(box)or not (abs((box[1]+box[3]-y-z)*.5)<=2 and box[0]<=r+10 and box[2]>r+35):continue
        if m:=_RULE.fullmatch(tight(line['text'])):
            matches.append(dict(text=line['text'],actor=m['actor'],applicant=m['user'],line_box=box))
    if len(matches)==1:return matches[0]
def observe(page,words,lines):
    if not getattr(page,'rects',None)or not lines or len(page.rects)>380 or len(lines)>550:return []
    if getattr(page,'rotation',0) not in (0,None):return []
    printed=' '.join(tight(v['text'])for v in lines)
    if not re.search(r'번호|접수일|처리기간|담당자|[란칸]은|공용란|공무원|OfficialUseOnly',printed,re.I):return []
    fields=[];bars=[];labels=[]
    w=float(page.width)
    for rect,tone in rectangles(page):
        l,y,r,z=rect
        if (r-l)<.28*w and (mark:=locate_legend(rect,words,lines)):
            fields.append(dict(kind='swatch',box=rect,gray=tone,**mark));continue
        if not 7<=z-y<=40:continue
        hits=[v for v in lines if safe(v.get('bbox')) and inside(rect,v['bbox'])]
        if not hits:continue
        s=' '.join(v['text']for v in hits)
        if r-l>.60*w:
            bars.append(dict(box=rect,gray=tone,text=s))
        elif len(hits)==1 and _FIELDRULE.fullmatch(tight(s)):
            labels.append(dict(box=rect,text=s,gray=tone))
    # A printed row of adjacent receipt labels. Headings like "Instructions"
    # and arbitrary coloured fields are never inferred as government fields.
    labels.sort(key=lambda v:(round(v['box'][1]),v['box'][0]))
    groups=[]
    for v in labels:
        if groups:
            prev=groups[-1][-1];a=prev['box'];b=v['box']
            if abs(a[2]-b[0])<.87 and max(abs(a[i]-b[i])for i in (1,3))<.87 and prev['gray']==v['gray']:
                groups[-1].append(v);continue
        groups.append([v])
    for group in groups:
        if len(group)<2 or group[-1]['box'][2]-group[0]['box'][0]<.48*w:continue
        for field in group:fields.append(dict(kind='filled_label',row=[x['text']for x in group],**field))
    bars.sort(key=lambda v:v['box'][1])
    for i,h in enumerate(bars):
        if not _OFFICE.fullmatch(tight(h['text'])):continue
        fields.append(dict(kind='official_label',**h))
        if i+1==len(bars):continue
        after=bars[i+1];tail=tight(after['text'])
        a,b=h['box'],after['box']
        if not 0<=b[1]-a[3]<=page.height*.18 or any(abs(a[j]-b[j])>.6 for j in (0,2)):continue
        if h['gray']!=after['gray'] or _FEE_OWNER.search(tail)or not _STAMP.search(tail):continue
        if not re.search(r'사유|이유',tail)or not re.search(r'\[\]|□|☐',tail):continue
        fields.append(dict(kind='fee_box_unknown',above=h['text'],**after))
    return fields
def attach(passages,records):
    for rec in records:
        for d in rec.get('form_zones',[]):
            line=tight(d['text'])
            matches=[p for p in passages.values()if p.get('page')==rec.get('page') and not any(p.get(q)for q in ('ocr','unreadable_page','incomplete_extraction','extraction_warnings','ambiguous_panel','column'))
                     and tight(p.get('text','')).count(line)==1]
            if len(matches)>1 and d['kind']=='filled_label':
                matches=[p for p in matches if any(tight(b['text'])==line and safe(b.get('bbox')) and
                         inside(d['box'],b['bbox'])for b in p.get('layout_evidence',[]))]
                if len(matches)>1 and d.get('row'):
                    matches=[p for p in matches if tight(''.join(d['row'])) in tight(p.get('text',''))]
            if len(matches)==1:matches[0].setdefault('form_zones',[]).append(d)
def index(units,passages):
    for k,u in units.items():
        if u.get('kind')!='text'or any(u.get(f)for f in ('parent_id','source_quality','unresolved_columns','ocr','article','column')):continue
        p=passages[u['source']]
        for mark in p.get('form_zones',[]):
            if not tight(mark['text'])in tight(u['text']):continue
            if mark['kind']=='swatch'and not _RULE.fullmatch(tight(mark['text'])):continue
            if mark['kind']=='fee_box_unknown':
                if not any(q.get('page')==u.get('page') and any(z['kind']=='official_label' and z['text']==mark['above']for z in q.get('form_zones',[]))for q in passages.values()):continue
            u.setdefault('form_zones',[]).append(mark)
def guide(data,units,numbers,active):
    recorded=[]
    for k in sorted(active):
        if not numbers.get(k):continue
        v=units.get(k,{})
        for d in v.get('form_zones',[]):
            if d['kind']=='swatch':text='란 바로 앞의 회색 네모는 실제 표식이다. 색칠된 칸은 누가 쓰는지 설명한다.'
            elif d['kind']=='filled_label':text='회색 배경의 실제 칸이다. 누가 적는지는 작성 방법에서 따로 확인한다.'
            elif d['kind']=='official_label':text='담당 기관에서 사용하는 부분이다. 같은 근거에 앞서 적힌 신청자 칸은 구분한다.'
            else:text='담당자 구역에 이어지는 별도 비용 칸으로 작성 주체가 표시되지 않았다. 신청인에게 표시나 사유 작성을 지시하지 않는다.'
            recorded.append(dict(근거=numbers[k],해당부분=d['text'],배치=text))
    if recorded:data['서식의표시']=recorded

_FEE_CLAUSE=re.compile(r'^(?P<fee>수수료|이용료|응시료|신청비|사용료|등록비|비용|요금).{0,70}[.]?$')
_DIRECT=re.compile(r'칸|란에|란을|란과|사유')
_COUNTED=re.compile(r'기한|유효|까지|때만|아니[고면]|필요|신분|지원|첨부|봉사|신청서|제외|증명|담당자|정도|역할|대리|등록일|동의|추가|가져|함께|\d|면제받지|감면받지|않아도되(?:지|는것은아)|면제를받으려면|기재하지|적지|내세요|마세요|붙|확인해|인경우에만')
def rewrite(related,t):
    zones=[z for p in related for z in p.get('form_zones',[])]
    if not zones or not t:return t
    # If the exact sample on the printed baseline is what identifies the
    # fields, keep it in the instructions rather than an empty reference.
    if len(related)==1 and len(zones)==1 and zones[0]['kind']=='swatch':
        d=zones[0];actor=d['actor'];user=d['applicant']
        raw=related[0]['text']
        if tight(raw)==tight(d['text'])and _RULE.fullmatch(tight(raw)):
            return '원본에서 회색으로 칠한 칸은 '+actor+particle(actor,'가')+' 적어요. '+user+particle(user,'는')+' 비워 두세요.'
    if len(related)==1 and any(z['kind']=='fee_box_unknown'for z in zones):
        def neutral(part):
            s=tight(part)
            if not (x:=_FEE_CLAUSE.fullmatch(s)) or _COUNTED.search(s)or not _DIRECT.search(s):return part
            if not re.search('적|작성|표시|체크|기재|쓰|써',s) or not re.search('사유|이유',s):return part
            if '칸이있어요'in s and not re.search('하세요|할수있|해야|으세요',s):return part
            if not re.search('면제|감면',s) or '감면'in s and '면제'in s:return part
            what='감면'if '감면'in s else '면제'
            if not any(x['fee']+what in tight(z['text'])for z in zones):return part
            return x['fee']+' '+what+' 여부와 그 이유를 적는 칸이 있어요.'
        parts=re.split(r'(?<=[.!?。])(\s+)',t)
        t=''.join(neutral(w)if i%2==0 else w for i,w in enumerate(parts))
    return t

def issues(related,t):
    zones=[z for p in related for z in p.get('form_zones',[])]
    if not any(z['kind']=='fee_box_unknown'for z in zones):return []
    if any(_FEE_OWNER.search(tight(p.get('text','')))and not p.get('form_zones')for p in related):return []
    for line in re.split(r'(?<=[.!?。])\s+',t):
        s=tight(line)
        if not re.search('면제|감면',s)or not _DIRECT.search(s):continue
        if re.search('작성하세요|작성해야|적어야|써야|적으세요|표시해|체크해|적어요|기재해|표시하|기재하|쓰세요',s):
            return ['이 칸의 작성자가 명시되지 않았어요. 빈칸에 적힌 이름과 용도만 설명해 주세요.']
    return []
