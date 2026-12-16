"""Source-owned action boundaries. A source excerpt never certifies an AI claim."""
import re
from collections import defaultdict

def plain(text):
    return re.sub(r'\s+', '', text)

STAGES = [
    ('appeal', r'이의(?:제기|신청)|불복|행정심판|구제신청|재심청구|반환청구'),
    ('post', r'(?:선정자|선발자|합격자|수상자|당첨자|선정후|합격후|입주자|입사일|채용후).{0,15}(?:방문|제출|등록|납부|입주|대상|서류|발표|제공)|입사등록|입주일|입사일지정'),
    ('response',r'결과회신|회신예정|처리기간|답변기한|접수일부터.{0,12}이내|회신할|적용일|서식.{0,6}적용'),
    ('assessment',r'평가위원|선정심사|심사기준|평가방법|서류심사|면접일시|합격자발표|결과발표'),
    ('apply',r'신청|접수|지원방법|응모|원서제출|지원기간|모집기간'),
    ('event',r'전시기간|관람|운영시간|행사기간|운행|통제|폐쇄|휴관|교육기간'),
]
def stage(text):
    val=plain(text)
    return next((kind for kind,pattern in STAGES if re.search(pattern,val)),'')

def partitions(units):
    """Use *repeated* named blocks. Never infer program identity from page alone."""
    marks=defaultdict(list)
    for k,u in units.items():
        if u.get('parent_id') or u.get('table_cells') or u.get('source_quality'):continue
        line=u['text'].strip().split('\n')[0]
        for kind,pattern in [
          ('named',r'^[□○■◆\s]*(?:강의명|강좌명|과정명|프로그램명|사업명|행사명|교육명)\s*[:：]\s*(.{2,48}?)\s*$'),
          ('subject',r'^\s*\d+[.)]\s*([가-힣A-Za-z ]{2,28}?)\s*[:：].{3,}'),
          ('agenda',r'^\s*\d+[.)]\s*(.{3,58}?(?:공고|신청|행사|모집|개최|지원|사업|안내|홍보|공모|공사|접수|교육))\s*(?:[☏☎].*)?$')]:
            m=re.match(pattern,line)
            if m:
                name=' '.join(m[1].split())
                if not re.search(r'^(?:신청|지원|접수|제출|모집|사업개요|문의|참가|심사|자격|공모|기간|일시|장소|결과|기타|선발|채용|대상|공고|선정|방법|전형|유의|일정|공통|면접|서류|붙임|입사|전시|운영|교육|내용|인원|비용|구분|개요|일반|공개채용|참여|가점|응시|시상|추진|선정|등록|변경|입주|혜택|이의)',plain(name)):
                    marks[kind].append((k,name))
                break
    for kind in ('named','agenda','subject'):
        anchors=dict(marks[kind])
        if len(set(anchors.values()))<2:continue
        if kind=='agenda' and not (re.search('회의|안건|소식지|사업목록|업무보고|주요소식',plain(' '.join(x['text'] for x in list(units.values())[:5]))) or sum('☏' in units[k]['text'] or '☎' in units[k]['text'] for k in anchors)>=2):continue
        if kind=='subject' and not all(re.search('요금|지원금|수당|보험|급여|사업|서비스|제도|장학금|이용권|자금|프로그램|과정|세금|[가-힣]+세$',plain(n)) for n in anchors.values()):continue
        result={};current=None
        for k,u in units.items():
            if k in anchors:current=k
            elif re.match(r'^[\[【]?(붙임|첨부|별첨|참고자료|별지)\s*\d',u['text'].strip()):current=None
            if current:result[k]=(current,anchors[current])
        return result
    return {}

def hints(units):
    groups=partitions(units)
    return {k:(groups.get(k,('',''))[1],stage(u['text'][:95])) for k,u in units.items()}

# Only use contiguous source rows, with an explicit period/label or an
# enclosed start+end date. Do not zip unrelated dates or columns by position.
DATE=r'(?:\d{4}[./-]\s*)?\d{1,2}[./-]\s*\d{1,2}\.?\s*(?:\([월화수목금토일]\))?(?:\s*\d{1,2}:\d{2})?'
SPAN=re.compile(DATE+r'\s*[~∼～]\s*'+DATE)
LABEL=r'(?:(?:입사|입학|지원|응시|참가|참여|입주|수강|온라인|신규|방문|인터넷|원서|서류|지원서|신청서|응시원서|신청및|공모전)?(?:접수|신청|모집)(?:기간|기한|방법|일시|일정|일자|처)?)'
def fragments(u):
    # Never quote from uncertain OCR, unverified source joins or a changed page.
    if any(u.get(x) for x in ('unresolved_columns','source_quality','parent_id','table_cells')):return
    lines=[' '.join(t.split()) for t in u['text'].splitlines() if t.strip()]
    positions=[l for l in u.get('layout_evidence',[]) if len(l.get('bbox',[]))==4]
    for i,line in enumerate(lines):
        t=plain(line).lstrip('□■•◇○●◦-')
        if len(line)>170:continue
        if re.match(r'^(?:\d+[.)])?'+LABEL+r'[:：]',t) and not stage(t) in ('appeal','post','assessment','response'):
            if SPAN.search(line) or re.search(r'https?://|[\w.-]+@[\w.-]+',line):
                if not u.get('layout_quality') and not re.search(r'별도|단[,，]|예외|경우|제외|신청자에한',t):
                    yield ('apply','접수 안내',line)
        if re.match(r'^'+LABEL+r'(?:$|[-◎•◦])',t) and 0<i<len(lines)-1:
            a,b=lines[i-1],lines[i+1]
            if stage(a+line+b) in ('appeal','post','assessment','response'):continue
            # Native table layout with label at the left, period above and method below.
            if re.match(r'^[◦○●•-]?기간[:：]',plain(a)) and SPAN.search(a) and re.match(r'^[◦○●•-]?방법[:：]',plain(b)):
                if not re.search(r'접수|신청',b):continue
                rows=[next((s['bbox'] for s in positions if plain(s['text'])==plain(v)),None) for v in (a,line,b)]
                if all(rows) and rows[1][0]<rows[0][0]-12 and abs(rows[0][0]-rows[2][0])<8 and 0<rows[1][1]-rows[0][1]<24 and 0<rows[2][1]-rows[1][1]<24:
                    yield ('apply','접수 기간과 방법','\n'.join((a,line,b)))
            if re.fullmatch(DATE,a) and re.fullmatch(r'[~∼～]\s*'+DATE,b) and re.search('신청|접수',line):
                bounds=[next((s['bbox'] for s in positions if plain(s['text'])==plain(v)),None) for v in (a,b)]
                label=next((s['bbox'] for s in positions if re.fullmatch(LABEL,plain(s['text'])) and plain(line).startswith(plain(s['text']))),None)
                if label and all(bounds) and abs(bounds[0][0]-bounds[1][0])<20 and bounds[0][1]<label[1]<bounds[1][1]<bounds[0][1]+30 and label[0]<bounds[0][0]:
                    yield ('apply','접수 기간과 방법','\n'.join((a,line,b)))
    for s in positions:
        line=s['text'].strip()
        if line not in u['text'] or len(line)>125:continue
        if re.search(r'(?:반별|팀별|인원|정원|대상|모집|그룹별).{0,22}\d+\s*[~∼～-]\s*\d+명',line) and re.search(r'단[,，]|제외|예외',line) and line.endswith(')'):
            yield ('capacity','인원과 예외',line)

def attach(result,units,mode=None):
    if result.get('presentation')!='general_document' or not units:return
    import reading_flow
    result['passages']=dict(result['passages'])
    reading_flow.highlight(result,units)
    passages=result['passages']
    groups=partitions(units)
    clauses=[c for i in result['items'] for c in i['clauses']]
    held={k for c in clauses if c.get('missing_explanation') and not c.get('exception_context') for k in c.get('fact_ids',[])}
    records={};quotes=[];grids=defaultdict(list)
    for k,u in units.items():
        ref=u['source']
        if ref not in passages:continue
        block,label=groups.get(k,('',''))
        records[k]=dict(block=block,label=label,stage=stage(u['text'][:120]),ref=ref)
        if k in held and block and (u.get('source_quality') or passages[ref].get('ocr')) and re.search(r'(?:별도|다시|추가|재)신청(?:이)?(?:필요|해야|불필요|하지)',plain(u['text'])):
            quotes.append(dict(id=k,ref=ref,role='verify',label=label,text='다시 신청해야 하는지는 '+str(passages[ref]['page'])+'쪽 원문에서 확인해 주세요.'))
        if k not in held or u.get('source_quality') or u.get('unresolved_columns') or any(passages[ref].get(x) for x in ['ocr','unreadable_page','extraction_warnings','ambiguous_panel']):continue
        for role,name,excerpt in fragments(u):
            if plain(excerpt) not in plain(passages[ref]['text']):continue
            quotes.append(dict(id=k,ref=ref,role=role,label=name,text=excerpt))
        table=u.get('table_cells')
        if not table:continue
        cols=table.get('columns',[]);cells=table.get('cells',[])
        if (not 2<=len(cols)<=10 or len(cells)!=len(cols) or not all(isinstance(x,str) and x.strip() and len(x)<55 for x in [*cols,*cells])
            or len(set(cols))!=len(cols) or not re.fullmatch(r'\s*\d{1,2}:\d\d\s*[~∼～-]\s*\d{1,2}:\d\d\s*',cells[0])):continue
        grids[ref,tuple(cols)].append([k,cells])
    for (ref,cols),lines in grids.items():
        if len(lines)<2 or len(set(cells[0] for _,cells in lines))!=len(lines):continue
        quotes.append(dict(id=lines[0][0],ref=ref,role='grid',label='시간별 현황',columns=list(cols),cells=[c for _,c in lines],ids=[k for k,_ in lines]))
    result['action_plan']=dict(records=records,quotes=quotes,mode=mode or '')

def isolate_periods(units):
    """Split only geometrically attributable schedule rows, never an exception
    or an ordinary paragraph. Preserve all original lines and the passage."""
    result={}
    for key,u in units.items():
        lines=u['text'].splitlines()
        pieces=[]
        if (len(lines)>=3 and u.get('layout_evidence') and not u.get('coordinate_reading_lines')
            and not u.get('article') and u.get('kind')=='text' and not u.get('source_quality')):
            for role,_,quote in fragments(u):
                if role!='apply' or quote.count('\n')!=2:continue
                loc=[i for i in range(len(lines)-2) if plain('\n'.join(lines[i:i+3]))==plain(quote)]
                if len(loc)!=1:continue
                i=loc[0]
                if i+3<len(lines) and re.match(r'^\s*(?:※|단[,，]|다만|예외|제외|\*|\(단)',lines[i+3]):continue
                pieces.append(i)
        if pieces and any(x.get('parent_id')==key for x in units.values()):pieces=[]
        if not pieces or any(b-a<3 for a,b in zip(pieces,pieces[1:])):
            result[key]=u
            continue
        cuts=sorted(set([0,len(lines)]+pieces+[i+3 for i in pieces]))
        if len(cuts)==2:
            result[key]=u
            continue
        for i,end in zip(cuts,cuts[1:]):
            text='\n'.join(lines[i:end])
            if not text.strip():continue
            child=dict(u,text=text,layout_evidence=[x for x in u['layout_evidence'] if plain(x['text']) in plain(text)])
            child.pop('source_aliases',None)
            result[f'{key}:part{i}']=child
    return result
